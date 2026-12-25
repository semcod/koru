"""Each phase of the patch transaction, exercised on its own.

The end-to-end paths are covered in ``test_planfile_queue``. These tests exist
so a phase can be changed — or replaced, as the verify fallback chain is meant
to be — with the contract it owes its neighbours pinned down here rather than
inferred from a full run.
"""

from __future__ import annotations

import contextlib
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from koru.queue.journal import (
    PHASE_COMPLETED,
    PHASE_FROZEN,
    PHASE_REFUSED,
    PHASE_RESOLVED,
    PHASE_ROLLED_BACK,
    read_events,
)
from koru.queue.patch_mode import (
    NO_PATCH_EMITTED,
    PATCH_INTRODUCES_SYMLINK,
    PROMOTION_APPLY,
    PROMOTION_ARTIFACT,
    PROMOTION_COMMIT,
    PROMOTION_CONFLICT,
    PROMOTION_FAILED,
    PROMOTION_REFUSED_DIRTY_REPO,
    UNSAFE_DIRTY_WORKSPACE,
    VERIFY_FAILED_ROLLBACK_FAILED,
    VERIFY_FAILED_ROLLED_BACK,
)
from koru.queue.transaction import (
    ManifestFreeze,
    build_patch_plan,
    commit_if_requested,
    execute_patch_transaction,
    extract_patch,
    guard_promotion,
    resolve_verify_command,
    roll_back_failed_verify,
    screen_diff_contents,
    screen_direct_apply,
    screen_promotion_preconditions,
    skip_verify_baseline,
    stage_patch,
    verify_output,
)
from koru.queue.transaction.preflight import (
    PATCH_NEW_FILE_INVALID_SYNTAX,
    new_file_additions,
    screen_new_file_syntax,
)
from tests import _repolab

_DIFF = (
    "diff --git a/a.txt b/a.txt\n"
    "--- a/a.txt\n"
    "+++ b/a.txt\n"
    "@@ -1 +1 @@\n"
    "-old\n"
    "+new\n"
)


_INVALID_PY_NEW = (
    "diff --git a/src/broken.py b/src/broken.py\n"
    "new file mode 100644\n"
    "--- /dev/null\n"
    "+++ b/src/broken.py\n"
    "@@ -0,0 +1,2 @@\n"
    "+def broken(:\n"
    "+    return 1\n"
)

_INVALID_JS_NEW = (
    "diff --git a/src/broken.mjs b/src/broken.mjs\n"
    "new file mode 100644\n"
    "--- /dev/null\n"
    "+++ b/src/broken.mjs\n"
    "@@ -0,0 +1 @@\n"
    "+const value = ;\n"
)


def _reply(stdout: str = "", stderr: str = "", returncode: int = 0):
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


class _RepoCase(unittest.TestCase):
    """A throwaway git repo with one committed file."""

    def _git_repo(self, tmp: str) -> Path:
        # This fixture owns retained staging as well as the primary checkout.
        project = Path(tmp) / "repo"
        project.mkdir()
        return _repolab.git_repo(project)

    def _commit_file(self, project: Path, rel: str, body: str) -> None:
        _repolab.commit_file(project, rel, body)

    def _plan(self, project: Path, ticket: dict | None = None):
        return build_patch_plan(project, ticket if ticket is not None else {"id": "T-1"}, _DIFF)


class TestExtractPatch(unittest.TestCase):
    def test_returns_the_diff_and_no_refusal(self) -> None:
        diff, _proposal, refusal = extract_patch(_reply(stdout=_DIFF))

        self.assertIsNone(refusal)
        self.assertIsNotNone(diff)
        self.assertIn("+new", diff or "")

    def test_a_reply_without_a_diff_is_retryable_and_quotes_what_came_instead(self) -> None:
        """The agent gets re-asked, so its first line must survive into the refusal."""
        diff, _proposal, refusal = extract_patch(_reply(stdout="I cannot do that, Dave.\nmore prose"))

        self.assertIsNone(diff)
        self.assertIsNotNone(refusal)
        assert refusal is not None
        self.assertEqual(refusal.code, NO_PATCH_EMITTED)
        self.assertTrue(refusal.retryable)
        self.assertIn("I cannot do that, Dave.", refusal.message)

    def test_an_empty_reply_is_named_rather_than_quoted_blank(self) -> None:
        _diff, _proposal, refusal = extract_patch(_reply(stdout="   \n"))

        assert refusal is not None
        self.assertIn("(empty reply)", refusal.message)


class TestScreenDiffContents(unittest.TestCase):
    _SYMLINK_DIFF = (
        "diff --git a/link b/link\n"
        "new file mode 120000\n"
        "--- /dev/null\n"
        "+++ b/link\n"
        "@@ -0,0 +1 @@\n"
        "+/etc/passwd\n"
        "\\ No newline at end of file\n"
    )

    def test_an_ordinary_diff_passes(self) -> None:
        self.assertIsNone(screen_diff_contents(_DIFF))

    def test_a_symlink_is_refused_because_it_can_point_outside_the_workspace(self) -> None:
        refusal = screen_diff_contents(self._SYMLINK_DIFF)

        assert refusal is not None
        self.assertEqual(refusal.code, PATCH_INTRODUCES_SYMLINK)

    def test_symlinks_can_be_opted_into(self) -> None:
        with mock.patch.dict("os.environ", {"KORU_QUEUE_ALLOW_SYMLINKS": "1"}):
            self.assertIsNone(screen_diff_contents(self._SYMLINK_DIFF))


class TestResolveVerifyCommand(_RepoCase):
    def test_the_ticket_input_wins_over_everything_else(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            (project / "koru.yaml").write_text(
                "when:\n  before_complete_ticket:\n    commands:\n      - pytest -q\n",
                encoding="utf-8",
            )
            ticket = {
                "inputs": {"verify_command": "node --check a.js"},
                "acceptance_criteria": ["npm test"],
            }

            with mock.patch.dict(
                "os.environ", {"KORU_QUEUE_VERIFY_COMMAND": "bash gate.sh"},
            ):
                self.assertEqual(resolve_verify_command(project, ticket), "node --check a.js")

    def test_an_acceptance_criterion_that_is_a_command_is_used_next(self) -> None:
        """Planfile drops unknown ``inputs`` keys, so criteria are a real fallback."""
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            ticket = {"acceptance_criteria": ["the tests pass", "pytest -q tests/"]}

            self.assertEqual(resolve_verify_command(project, ticket), "pytest -q tests/")

    def test_prose_criteria_are_not_mistaken_for_commands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            ticket = {"acceptance_criteria": ["the module no longer imports yaml"]}

            self.assertEqual(resolve_verify_command(project, ticket), "")

    def test_the_project_gate_is_the_last_resort(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            (project / "koru.yaml").write_text(
                "when:\n  before_complete_ticket:\n    commands:\n      - pytest -q\n",
                encoding="utf-8",
            )

            self.assertEqual(resolve_verify_command(project, {}), "pytest -q")

    def test_a_project_without_a_declared_gate_resolves_to_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)

            self.assertEqual(resolve_verify_command(project, {}), "")

    def test_a_missing_pyyaml_resolves_to_nothing_instead_of_crashing(self) -> None:
        """The gate is unknowable without yaml, but that must not take the run down.

        Naming ``yaml.YAMLError`` in the handler that also caught ``ImportError``
        used to raise ``UnboundLocalError`` out of the whole transaction.
        """
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            (project / "koru.yaml").write_text(
                "when:\n  before_complete_ticket:\n    commands:\n      - pytest -q\n",
                encoding="utf-8",
            )

            with mock.patch.dict("sys.modules", {"yaml": None}):
                self.assertEqual(resolve_verify_command(project, {}), "")


class TestSkipVerifyBaseline(unittest.TestCase):
    def test_a_repair_ticket_skips_the_baseline_it_is_meant_to_be_failing(self) -> None:
        self.assertTrue(skip_verify_baseline({"labels": ["type:development-defect"]}))

    def test_an_ordinary_ticket_does_not(self) -> None:
        self.assertFalse(skip_verify_baseline({"labels": ["type:chore"]}))
        self.assertFalse(skip_verify_baseline(None))

    def test_it_can_be_declared_on_the_inputs(self) -> None:
        self.assertTrue(skip_verify_baseline({"inputs": {"expect_broken_baseline": True}}))


class TestVerifyOutput(unittest.TestCase):
    def test_stderr_is_preferred_over_stdout(self) -> None:
        self.assertEqual(verify_output(_reply(stdout="noise", stderr="the failure")), "the failure")

    def test_it_falls_back_to_stdout_and_keeps_the_tail(self) -> None:
        self.assertEqual(verify_output(_reply(stdout="abcdef"), limit=3), "def")


class TestBuildPatchPlan(_RepoCase):
    def test_isolation_requires_both_a_gate_and_worktrees(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")  # a worktree is cut from HEAD

            with mock.patch.dict("os.environ", {"KORU_QUEUE_WORKTREE": "1"}):
                gated = self._plan(project, {"inputs": {"verify_command": "true"}})
                ungated = self._plan(project, {})

            self.assertTrue(gated.isolated)
            self.assertFalse(ungated.isolated, "nothing to verify means nothing to isolate")

    def test_it_adopts_the_run_id_of_a_manifest_pinned_by_an_earlier_attempt(self) -> None:
        """A retry must stay the same run, or its evidence would split in two."""
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)

            plan = build_patch_plan(project, {}, _DIFF, {"run_id": "deadbeef"})

            self.assertEqual(plan.run_id, "deadbeef")

    def test_the_targets_come_from_the_diff_itself(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")

            self.assertEqual(self._plan(project).targets, ("a.txt",))


class TestScreenPreconditions(_RepoCase):
    def test_commit_mode_refuses_a_dirty_repository(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            (project / "unrelated.txt").write_text("someone else's work\n", encoding="utf-8")
            plan = self._plan(project, {"inputs": {"promotion_mode": PROMOTION_COMMIT}})

            refusal = screen_promotion_preconditions(plan)

            assert refusal is not None
            self.assertEqual(refusal.code, PROMOTION_REFUSED_DIRTY_REPO)

    def test_apply_mode_does_not_care_about_unrelated_dirt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            (project / "unrelated.txt").write_text("someone else's work\n", encoding="utf-8")

            self.assertIsNone(screen_promotion_preconditions(self._plan(project)))

    def test_direct_apply_refuses_when_a_target_carries_uncommitted_work(self) -> None:
        """`git checkout --` would restore from the index and discard those edits."""
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            (project / "a.txt").write_text("someone was editing this\n", encoding="utf-8")

            refusal = screen_direct_apply(self._plan(project))

            assert refusal is not None
            self.assertEqual(refusal.code, UNSAFE_DIRTY_WORKSPACE)
            self.assertIn("a.txt", refusal.message)

    def test_direct_apply_passes_on_a_clean_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")

            self.assertIsNone(screen_direct_apply(self._plan(project)))


class TestVerifyDiscrimination(_RepoCase):
    """A gate that already passed is reported, but does not refuse the patch."""

    def _stage(self, project: Path, codes: list[int], **ticket):
        self._commit_file(project, "a.txt", "old\n")
        inputs = {"verify_command": "node --test", "promotion_mode": PROMOTION_APPLY}
        plan = build_patch_plan(project, {"id": "VD-1", "inputs": inputs, **ticket}, _DIFF)
        replies = iter(codes)
        return stage_patch(plan, lambda cmd, cwd: _reply(stdout="ran\n", returncode=next(replies)))

    def test_each_baseline_is_told_apart(self) -> None:
        cases = [
            ([0, 0], {}, False),
            ([1, 0], {}, True),
            ([0], {"labels": ["type:development-defect"]}, None),
        ]
        for codes, ticket, expected in cases:
            with self.subTest(codes=codes), tempfile.TemporaryDirectory() as tmp:
                staged = self._stage(self._git_repo(tmp), codes, **ticket)
                self.assertIsNone(staged.outcome, staged.outcome)
                self.assertIs(staged.discriminating, expected)

    def test_a_vacuous_pass_is_logged_and_kept_in_the_evidence(self) -> None:
        from koru.queue.patch_retry import _build_verify_record

        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            ticket = {
                "id": "VD-2",
                "inputs": {"verify_command": "node --test", "promotion_mode": PROMOTION_APPLY},
            }
            with self.assertLogs("koru.queue.transaction.service", "WARNING") as logs:
                transaction = execute_patch_transaction(
                    project, _reply(stdout=_DIFF), ticket, lambda cmd, cwd: _reply(stdout="ok\n"),
                )

            self.assertIsNone(transaction.outcome, transaction.outcome)
            self.assertIn("verify_not_discriminating", logs.output[0])
            record = _build_verify_record(project, transaction.plan, ticket, None)
            self.assertEqual(record["status"], "passed")
            self.assertIs(record["discriminating"], False)


class TestNewFileSyntax(_RepoCase):
    """A truncated new file must be refused before a vacuous gate can bless it."""

    def test_a_new_python_file_that_does_not_parse_is_refused(self) -> None:
        refusal = screen_new_file_syntax(_INVALID_PY_NEW)

        assert refusal is not None
        self.assertEqual(refusal.code, PATCH_NEW_FILE_INVALID_SYNTAX)
        self.assertTrue(refusal.retryable)
        self.assertIn("src/broken.py", refusal.message)

    def test_a_valid_new_python_file_passes(self) -> None:
        valid = (
            "diff --git a/src/ok.py b/src/ok.py\n"
            "new file mode 100644\n"
            "--- /dev/null\n"
            "+++ b/src/ok.py\n"
            "@@ -0,0 +1 @@\n"
            "+value = 1\n"
        )

        self.assertIsNone(screen_new_file_syntax(valid))

    @unittest.skipUnless(shutil.which("node"), "node is required to parse JavaScript")
    def test_a_new_mjs_file_that_does_not_parse_is_refused(self) -> None:
        refusal = screen_new_file_syntax(_INVALID_JS_NEW)

        assert refusal is not None
        self.assertEqual(refusal.code, PATCH_NEW_FILE_INVALID_SYNTAX)
        self.assertIn("src/broken.mjs", refusal.message)

    @unittest.skipUnless(shutil.which("node"), "node is required to parse JavaScript")
    def test_a_new_js_file_that_does_not_parse_is_refused(self) -> None:
        broken = _INVALID_JS_NEW.replace(".mjs", ".js")

        refusal = screen_new_file_syntax(broken)

        assert refusal is not None
        self.assertEqual(refusal.code, PATCH_NEW_FILE_INVALID_SYNTAX)
        self.assertIn("src/broken.js", refusal.message)

    @unittest.skipUnless(shutil.which("node"), "node is required to parse JavaScript")
    def test_a_valid_esm_js_file_is_not_rejected_as_commonjs(self) -> None:
        valid = (
            "diff --git a/src/ok.js b/src/ok.js\n"
            "new file mode 100644\n"
            "--- /dev/null\n"
            "+++ b/src/ok.js\n"
            "@@ -0,0 +1 @@\n"
            "+export const value = 1;\n"
        )

        self.assertIsNone(screen_new_file_syntax(valid))

    def test_the_syntax_screen_runs_before_any_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            ticket = {"id": "SYN-1", "files": ["a.txt"]}

            def unused_gate(command: str, cwd: Path):
                raise AssertionError("an unparsable new file must not reach the gate")

            transaction = execute_patch_transaction(
                project, _reply(stdout=_INVALID_PY_NEW), ticket, unused_gate,
            )

            assert transaction.outcome is not None
            self.assertEqual(transaction.outcome.code, PATCH_NEW_FILE_INVALID_SYNTAX)
            self.assertFalse((project / "src" / "broken.py").exists())

    def test_files_without_git_headers_are_kept_apart(self) -> None:
        diff = (
            "--- /dev/null\n+++ b/a.py\n@@ -0,0 +1 @@\n+a = 1\n"
            "--- /dev/null\n+++ b/b.py\n@@ -0,0 +1,2 @@\n+b = 2\n+\n"
            "--- a/c.py\n+++ b/c.py\n@@ -1 +1 @@\n-c = (\n+c = [\n"
        )

        self.assertEqual(new_file_additions(diff), {"a.py": "a = 1\n", "b.py": "b = 2\n\n"})
        self.assertIsNone(screen_new_file_syntax(diff))


class TestManifestFreeze(_RepoCase):
    def test_it_pins_once_so_a_later_freeze_cannot_adopt_a_patched_workspace(self) -> None:
        """Re-pinning would destroy exactly the drift detection this exists for."""
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            freeze = ManifestFreeze(self._plan(project))

            first = freeze.freeze()
            (project / "a.txt").write_text("patched\n", encoding="utf-8")
            second = freeze.freeze()

            self.assertEqual(first["manifest_hash"], second["manifest_hash"])

    def test_it_persists_on_every_freeze(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            plan = self._plan(project)

            ManifestFreeze(plan).freeze()

            self.assertTrue(list((project / ".koru" / "runs").glob("*/manifest.json")))

    def test_a_manifest_handed_in_is_adopted_rather_than_rebuilt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            pinned = ManifestFreeze(self._plan(project)).freeze()

            adopted = ManifestFreeze(self._plan(project), pinned).freeze()

            self.assertEqual(adopted["manifest_hash"], pinned["manifest_hash"])


class TestGuardPromotion(_RepoCase):
    def test_an_unmoved_workspace_may_promote(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            manifest = ManifestFreeze(self._plan(project)).freeze()

            self.assertIsNone(guard_promotion(self._plan(project), manifest))

    def test_a_workspace_edited_during_verification_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            plan = self._plan(project)
            manifest = ManifestFreeze(plan).freeze()

            (project / "a.txt").write_text("another session got here first\n", encoding="utf-8")
            refusal = guard_promotion(plan, manifest)

            assert refusal is not None
            self.assertEqual(refusal.code, PROMOTION_CONFLICT)


class TestPromotionDecisions(_RepoCase):
    def test_apply_mode_commits_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            plan = self._plan(project, {"inputs": {"promotion_mode": PROMOTION_APPLY}})

            self.assertIsNone(commit_if_requested(plan, ("a.txt",)))
            self.assertEqual(_head_subject(project), "baseline")

    def test_commit_mode_commits_the_changed_files_on_the_current_branch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            (project / "a.txt").write_text("new\n", encoding="utf-8")
            plan = self._plan(
                project, {"id": "T-7", "inputs": {"promotion_mode": PROMOTION_COMMIT}},
            )

            self.assertIsNone(commit_if_requested(plan, ("a.txt",)))
            self.assertIn("koru(T-7)", _head_subject(project))

    def test_artifact_mode_is_not_a_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            plan = self._plan(project, {"inputs": {"promotion_mode": PROMOTION_ARTIFACT}})

            self.assertIsNone(commit_if_requested(plan, ("a.txt",)))
            self.assertEqual(_head_subject(project), "baseline")


class TestRollback(_RepoCase):
    def test_it_restores_the_file_and_reports_the_gate_that_failed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            (project / "a.txt").write_text("new\n", encoding="utf-8")
            plan = self._plan(project, {"inputs": {"verify_command": "pytest -q"}})

            outcome = roll_back_failed_verify(
                plan, ("a.txt",), _reply(returncode=2, stderr="1 failed"),
            )

            self.assertEqual(outcome.code, VERIFY_FAILED_ROLLED_BACK)
            self.assertTrue(outcome.workspace_left_untouched)
            self.assertIn("pytest -q", outcome.message)
            self.assertIn("1 failed", outcome.message)
            self.assertEqual((project / "a.txt").read_text(encoding="utf-8"), "old\n")


    _ADDITION = (
        "diff --git a/new.txt b/new.txt\n"
        "new file mode 100644\n"
        "--- /dev/null\n"
        "+++ b/new.txt\n"
        "@@ -0,0 +1 @@\n"
        "+added\n"
    )
    _DELETION = (
        "diff --git a/deleted.txt b/deleted.txt\n"
        "deleted file mode 100644\n"
        "--- a/deleted.txt\n"
        "+++ /dev/null\n"
        "@@ -1 +0,0 @@\n"
        "-original\n"
    )

    def _direct_transaction(self, project, diff, verifier):
        ticket = {"id": "T-rollback", "inputs": {
            "verify_command": "pytest -q", "promotion_mode": "apply",
        }}
        with mock.patch.dict("os.environ", {"KORU_QUEUE_WORKTREE": "0"}):
            return execute_patch_transaction(project, _reply(stdout=diff), ticket, verifier)

    def test_mixed_patch_restores_deleted_files_removes_additions_and_preserves_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            self._commit_file(project, "deleted.txt", "original\n")
            self._commit_file(project, "unrelated.txt", "baseline\n")
            (project / "unrelated.txt").write_text("staged\n")
            subprocess.run(["git", "add", "unrelated.txt"], cwd=project, check=True)
            (project / "unrelated.txt").write_text("unstaged\n")
            (project / "untracked.txt").write_bytes(b"unique bytes\x00")
            index_before = (project / ".git/index").read_bytes()

            def fail(cmd, cwd):
                self.assertEqual((cwd / "a.txt").read_text(), "new\n")
                self.assertEqual((cwd / "new.txt").read_text(), "added\n")
                self.assertFalse((cwd / "deleted.txt").exists())
                return _reply(returncode=1)

            result = self._direct_transaction(project, _DIFF + self._ADDITION + self._DELETION, fail)

            self.assertEqual(result.outcome.code, VERIFY_FAILED_ROLLED_BACK)
            self.assertEqual((project / "a.txt").read_text(), "old\n")
            self.assertEqual((project / "deleted.txt").read_text(), "original\n")
            self.assertFalse((project / "new.txt").exists())
            self.assertEqual((project / "unrelated.txt").read_text(), "unstaged\n")
            self.assertEqual((project / "untracked.txt").read_bytes(), b"unique bytes\x00")
            self.assertEqual((project / ".git/index").read_bytes(), index_before)
            self.assertEqual(read_events(project, result.plan.run_id)[-1]["phase"], PHASE_ROLLED_BACK)

    def test_conflicting_later_edit_survives_and_journal_does_not_claim_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")

            def conflicting_verifier(cmd, cwd):
                (cwd / "a.txt").write_text("later writer's content\n")
                return _reply(returncode=1)

            result = self._direct_transaction(project, _DIFF + self._ADDITION, conflicting_verifier)

            from koru.queue import VERIFY_FAILED_ROLLBACK_FAILED as public_code

            self.assertEqual(result.outcome.code, public_code)
            self.assertFalse(result.outcome.workspace_left_untouched)
            self.assertFalse(result.outcome.retryable)
            self.assertEqual((project / "a.txt").read_text(), "later writer's content\n")
            self.assertEqual((project / "new.txt").read_text(), "added\n")
            events = read_events(project, result.plan.run_id)
            self.assertEqual(events[-1]["phase"], PHASE_REFUSED)
            self.assertEqual(events[-1]["data"]["code"], VERIFY_FAILED_ROLLBACK_FAILED)
            self.assertNotIn(PHASE_ROLLED_BACK, [e["phase"] for e in events])

    def test_verifier_exception_also_restores_the_patch(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            result = self._direct_transaction(
                project, _DIFF + self._ADDITION, mock.Mock(side_effect=TimeoutError("gate timed out")),
            )
            self.assertEqual(result.outcome.code, VERIFY_FAILED_ROLLED_BACK)
            self.assertIn("TimeoutError: gate timed out", result.outcome.message)
            self.assertEqual((project / "a.txt").read_text(), "old\n")
            self.assertFalse((project / "new.txt").exists())

    def test_git_failure_never_claims_successful_recovery(self):
        failures = (
            OSError("git unavailable"),
            [_reply(returncode=1, stderr="check failed")],
            [_reply(), _reply(returncode=1, stderr="apply failed")],
        )
        for failure in failures:
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as tmp:
                project = self._git_repo(tmp)
                self._commit_file(project, "a.txt", "old\n")
                (project / "a.txt").write_text("new\n")
                plan = self._plan(project)
                with mock.patch("koru.queue.workspace._git", side_effect=failure):
                    outcome = roll_back_failed_verify(plan, ("a.txt",), _reply(returncode=1))
                self.assertEqual(outcome.code, VERIFY_FAILED_ROLLBACK_FAILED)
                self.assertFalse(outcome.workspace_left_untouched)
                self.assertFalse(outcome.retryable)
                self.assertEqual((project / "a.txt").read_text(), "new\n")


class TestWorktreeUnavailable(_RepoCase):
    """A checkout that cannot host a worktree must not silently lose the guards.

    ``staging_worktree`` yields ``None`` on a read-only checkout — koru's own
    noVNC image mounts the repo that way. That used to be indistinguishable from
    "verified, promote", so the patch either vanished or landed ungated.
    """

    _REPLY = (
        "```diff\n"
        "diff --git a/a.txt b/a.txt\n"
        "--- a/a.txt\n"
        "+++ b/a.txt\n"
        "@@ -1 +1 @@\n"
        "-old\n"
        "+new\n"
        "```\n"
    )

    @contextlib.contextmanager
    def _no_worktree(self):
        @contextlib.contextmanager
        def _unavailable(project: Path, targets: tuple[str, ...]):
            yield None

        with mock.patch(
            "koru.queue.transaction.staging.staging_worktree", _unavailable,
        ):
            yield

    def _apply(self, project: Path, ticket: dict, gate):
        from koru.queue.patch_transaction import apply_proposed_patch

        with self._no_worktree():
            return apply_proposed_patch(
                project, _reply(stdout=self._REPLY), ticket, gate,
            )[1]

    def test_branch_mode_refuses_rather_than_reporting_a_patch_it_never_made(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            ticket = {"inputs": {"verify_command": "true", "promotion_mode": "branch"}}

            outcome = self._apply(project, ticket, lambda cmd, cwd: _reply())

            assert outcome is not None
            self.assertEqual(outcome.code, PROMOTION_FAILED)
            self.assertEqual((project / "a.txt").read_text(encoding="utf-8"), "old\n")
            branches = subprocess.run(
                ["git", "branch", "--list", "koru/run-*"],
                cwd=project, capture_output=True, text=True, check=True,
            ).stdout
            self.assertEqual(branches.strip(), "", "no ref may claim an unmade patch")

    def test_apply_mode_still_refuses_to_clobber_uncommitted_work(self) -> None:
        """The dirty guard lives on the direct path, so the fallback must go there."""
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            (project / "a.txt").write_text("someone was editing this\n", encoding="utf-8")
            ticket = {"inputs": {"verify_command": "true", "promotion_mode": "apply"}}

            outcome = self._apply(project, ticket, lambda cmd, cwd: _reply())

            assert outcome is not None
            self.assertEqual(outcome.code, UNSAFE_DIRTY_WORKSPACE)
            self.assertEqual(
                (project / "a.txt").read_text(encoding="utf-8"),
                "someone was editing this\n",
            )

    def test_apply_mode_still_runs_the_gate_and_rolls_back_when_it_fails(self) -> None:
        """Losing isolation must not mean losing verification."""
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            ran: list[Path] = []

            def failing_gate(command: str, cwd: Path):
                ran.append(cwd)
                return _reply(returncode=1, stderr="boom")

            outcome = self._apply(
                project,
                {"inputs": {"verify_command": "pytest -q", "promotion_mode": "apply"}},
                failing_gate,
            )

            assert outcome is not None
            self.assertEqual(outcome.code, VERIFY_FAILED_ROLLED_BACK)
            self.assertEqual(ran, [project], "the gate must run, in the workspace itself")
            self.assertEqual((project / "a.txt").read_text(encoding="utf-8"), "old\n")


class TestBranchFirstDefault(_RepoCase):
    """E7: with nothing said anywhere, the result lands on its own ref."""

    _REPLY = (
        "```diff\n"
        "diff --git a/a.txt b/a.txt\n"
        "--- a/a.txt\n"
        "+++ b/a.txt\n"
        "@@ -1 +1 @@\n"
        "-old\n"
        "+new\n"
        "```\n"
    )

    def test_a_default_run_lands_on_a_branch_and_leaves_the_tree_alone(self) -> None:
        from koru.queue.patch_transaction import apply_proposed_patch

        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")
            ticket = {"id": "BF-1", "inputs": {"verify_command": "true"}}

            with mock.patch.dict("os.environ", {}, clear=True):
                _result, outcome = apply_proposed_patch(
                    project,
                    _reply(stdout=self._REPLY),
                    ticket,
                    lambda cmd, cwd: _reply(),
                )

            self.assertIsNone(outcome, outcome)
            self.assertEqual((project / "a.txt").read_text(encoding="utf-8"), "old\n")
            branches = subprocess.run(
                ["git", "branch", "--list", "koru/run-*"],
                cwd=project, capture_output=True, text=True, check=True,
            ).stdout
            self.assertIn("koru/run-", branches)

    def test_a_default_run_without_a_gate_refuses_rather_than_applying_unverified(self) -> None:
        """Branch promises a verified commit; no gate means no verification, and
        silently downgrading to a workspace write is exactly what the default
        exists to rule out."""
        from koru.queue.patch_transaction import apply_proposed_patch

        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")

            with mock.patch.dict("os.environ", {}, clear=True):
                _result, outcome = apply_proposed_patch(
                    project,
                    _reply(stdout=self._REPLY),
                    {"id": "BF-2", "inputs": {}},
                    lambda cmd, cwd: _reply(),
                )

            assert outcome is not None
            self.assertEqual(outcome.code, PROMOTION_FAILED)
            self.assertIn("verify", outcome.message)
            self.assertEqual((project / "a.txt").read_text(encoding="utf-8"), "old\n")


class TestOrchestratorJournal(_RepoCase):
    """The orchestrator's journal is its contract, so its order is pinned.

    ``execute_patch_transaction`` delegates its phases to helpers; these tests
    hold the helpers to the same event sequence the inline code produced, one
    decision path per journaled refusal style.
    """

    _REPLY = (
        "```diff\n"
        "diff --git a/a.txt b/a.txt\n"
        "--- a/a.txt\n"
        "+++ b/a.txt\n"
        "@@ -1 +1 @@\n"
        "-old\n"
        "+new\n"
        "```\n"
    )

    def _phases(self, project: Path, run_id: str) -> list[str]:
        return [event["phase"] for event in read_events(project, run_id)]

    def _run(self, project: Path, ticket: dict):
        return execute_patch_transaction(
            project, _reply(stdout=self._REPLY), ticket, lambda cmd, cwd: _reply(),
        )

    def test_an_artifact_run_journals_resolved_frozen_completed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")

            transaction = self._run(
                project, {"id": "OJ-1", "inputs": {"promotion_mode": "artifact"}},
            )

            self.assertIsNone(transaction.outcome, transaction.outcome)
            assert transaction.plan is not None
            self.assertEqual(
                self._phases(project, transaction.plan.run_id),
                [PHASE_RESOLVED, PHASE_FROZEN, PHASE_COMPLETED],
            )

    def test_a_refused_branch_run_journals_only_resolved_and_refused(self) -> None:
        """The default branch mode with no gate refuses after one decision."""
        with tempfile.TemporaryDirectory() as tmp:
            project = self._git_repo(tmp)
            self._commit_file(project, "a.txt", "old\n")

            transaction = self._run(project, {"id": "OJ-2", "inputs": {}})

            assert transaction.outcome is not None
            self.assertEqual(transaction.outcome.code, PROMOTION_FAILED)
            assert transaction.plan is not None
            self.assertEqual(
                self._phases(project, transaction.plan.run_id),
                [PHASE_RESOLVED, PHASE_REFUSED],
            )


def _head_subject(project: Path) -> str:
    return subprocess.run(
        ["git", "log", "-1", "--pretty=%s"],
        cwd=project, capture_output=True, text=True, check=True,
    ).stdout.strip()


if __name__ == "__main__":
    unittest.main()
