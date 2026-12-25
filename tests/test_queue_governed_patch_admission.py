"""Real Git regression checks for protected admission on every patch write path."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from koru.queue import workspace
from koru.queue.patch_mode import PROMOTION_FAILED
from koru.queue.transaction import execute_patch_transaction
from koru.queue.transaction.result import StagingResult
from koru.repository_admission import AdmissionUnavailable
from tests import _repolab

DIFF = "diff --git a/a.txt b/a.txt\n--- a/a.txt\n+++ b/a.txt\n@@ -1 +1 @@\n-old\n+new\n"


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for key in (
        "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "KORU_QUEUE_WORKTREE", "KORU_QUEUE_PROMOTION_MODE",
        "KORU_GOVERNED_WORKTREE_OK", "KORU_WRITER_ADMISSION_PROFILE",
        "KORU_WRITER_ADMISSION_PROFILE_SHA256",
    ):
        monkeypatch.delenv(key, raising=False)
    root = tmp_path / "repo"
    root.mkdir()
    _repolab.git_repo(root)
    _repolab.commit_file(root, "a.txt", "old\n")
    return root


def governed_root(repo: Path, linked: bool) -> Path:
    (repo / ".governance").mkdir()
    (repo / ".governance/manifest.json").write_text("{}")
    if not linked:
        return repo
    # Only the registered primary has the marker: linked lookup must find it.
    root = repo / ".worktrees/ticket-001--fixture"
    git(repo, "worktree", "add", "--relative-paths", "-b", "ticket/001-fixture", str(root), "HEAD")
    return root


def assert_refused(result, root: Path, runner: Mock) -> None:
    assert result.outcome is not None
    assert result.outcome.code == PROMOTION_FAILED
    assert "protected controller" in result.outcome.message
    assert not result.outcome.retryable
    assert result.outcome.workspace_left_untouched
    assert (root / "a.txt").read_text() == "old\n"
    runner.assert_not_called()


@pytest.mark.parametrize("linked", [False, True])
@pytest.mark.parametrize("mode", ["apply", "commit"])
@pytest.mark.parametrize("verify", [False, True])
@pytest.mark.parametrize("isolation", [False, True])
@pytest.mark.parametrize("callback", [False, True])
def test_governed_mutation_requires_independent_admission(
    repo: Path, monkeypatch: pytest.MonkeyPatch, linked: bool,
    mode: str, verify: bool, isolation: bool, callback: bool,
) -> None:
    root = governed_root(repo, linked)
    lease = root / ".subactor/leases/ticket-001--fixture.json"
    lease.parent.mkdir(parents=True)
    lease.write_text('{"phase":"editing","fencingToken":999,"capability":"workspace_write"}')
    head = git(root, "rev-parse", "HEAD")
    registrations = git(repo, "worktree", "list", "--porcelain")
    monkeypatch.setenv("KORU_QUEUE_WORKTREE", "1" if isolation else "0")
    runner = Mock(return_value=_repolab.reply())
    authorizer = Mock(return_value=None)
    inputs = {"promotion_mode": mode, "worktree": isolation}
    if verify:
        inputs["verify_command"] = "fixture-verify"
    result = execute_patch_transaction(
        root, _repolab.reply(stdout=DIFF), {"id": "T-1", "inputs": inputs}, runner,
        authorize=authorizer if callback else None,
    )
    assert_refused(result, root, runner)
    authorizer.assert_not_called()
    assert git(root, "rev-parse", "HEAD") == head
    assert git(repo, "worktree", "list", "--porcelain") == registrations


@pytest.mark.parametrize("linked", [False, True])
def test_governed_artifact_remains_available(repo: Path, linked: bool) -> None:
    root = governed_root(repo, linked)
    head = git(root, "rev-parse", "HEAD")
    runner = Mock()
    result = execute_patch_transaction(
        root, _repolab.reply(stdout=DIFF),
        {"id": "T-1", "inputs": {"promotion_mode": "artifact"}}, runner,
    )
    assert result.outcome is None
    assert result.plan is not None and result.plan.mode == "artifact"
    assert (root / "a.txt").read_text() == "old\n"
    assert git(root, "rev-parse", "HEAD") == head
    runner.assert_not_called()


@pytest.mark.parametrize("verify", [False, True])
def test_unmanaged_direct_apply_keeps_legacy_behavior(
    repo: Path, monkeypatch: pytest.MonkeyPatch, verify: bool,
) -> None:
    monkeypatch.setenv("KORU_QUEUE_WORKTREE", "0")
    monkeypatch.setattr("koru.queue.transaction.service.run_verification",
                        lambda command, cwd, runner: runner(command, cwd))
    runner = Mock(return_value=_repolab.reply())
    inputs = {"promotion_mode": "apply"}
    if verify:
        inputs["verify_command"] = "fixture-verify"
    result = execute_patch_transaction(
        repo, _repolab.reply(stdout=DIFF), {"id": "T-1", "inputs": inputs}, runner,
    )
    assert result.outcome is None
    assert (repo / "a.txt").read_text() == "new\n"
    assert runner.call_count == int(verify)


def test_recheck_after_local_authorizer(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("KORU_QUEUE_WORKTREE", "0")
    runner = Mock(return_value=_repolab.reply())

    def local_callback(plan, frozen):
        (repo / ".governance").mkdir()
        (repo / ".governance/manifest.json").write_text("{}")
        return None

    result = execute_patch_transaction(
        repo, _repolab.reply(stdout=DIFF),
        {"id": "T-1", "inputs": {"promotion_mode": "apply", "verify_command": "fixture-verify"}},
        runner, authorize=local_callback,
    )
    assert_refused(result, repo, runner)


@pytest.mark.parametrize("staged", [False, True])
def test_recheck_after_staging_before_fallback_or_promotion(repo: Path, staged: bool) -> None:
    runner = Mock(return_value=_repolab.reply())

    def stage_then_change_authority(plan, shell_runner):
        (repo / ".governance").mkdir()
        (repo / ".governance/manifest.json").write_text("{}")
        return StagingResult.verified() if staged else StagingResult.unavailable()

    with patch("koru.queue.transaction.service.stage_patch", side_effect=stage_then_change_authority):
        result = execute_patch_transaction(
            repo, _repolab.reply(stdout=DIFF),
            {"id": "T-1", "inputs": {"promotion_mode": "apply", "verify_command": "fixture-verify"}},
            runner,
        )
    assert_refused(result, repo, runner)


def test_symlink_workspace_is_refused(repo: Path) -> None:
    alias = repo.parent / "alias"
    alias.symlink_to(repo, target_is_directory=True)
    runner = Mock(return_value=_repolab.reply())
    result = execute_patch_transaction(
        alias, _repolab.reply(stdout=DIFF),
        {"id": "T-1", "inputs": {"promotion_mode": "apply"}}, runner,
    )
    assert result.outcome is not None and result.outcome.code == PROMOTION_FAILED
    assert "symlink" in result.outcome.message
    assert (repo / "a.txt").read_text() == "old\n"
    runner.assert_not_called()


@pytest.mark.parametrize("key", [
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
])
def test_git_redirection_is_refused_before_git_reads_or_effects(
    repo: Path, monkeypatch: pytest.MonkeyPatch, key: str,
) -> None:
    monkeypatch.setenv(key, str(repo.parent / "redirected"))
    runner = Mock(return_value=_repolab.reply())
    with patch("koru.queue.workspace._git", side_effect=AssertionError("no redirected Git reads")):
        result = execute_patch_transaction(
            repo, _repolab.reply(stdout=DIFF),
            {"id": "T-1", "inputs": {"promotion_mode": "apply"}}, runner,
        )
    assert result.outcome is not None and result.outcome.code == PROMOTION_FAILED
    assert "overrides" in result.outcome.message
    assert (repo / "a.txt").read_text() == "old\n"
    runner.assert_not_called()


def test_branch_promotion_does_not_leak_governed_worktree_override(
    repo: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("KORU_GOVERNED_WORKTREE_OK", raising=False)
    monkeypatch.setattr(
        "koru.queue.transaction.service.run_verification",
        lambda command, cwd, runner: runner(command, cwd),
    )
    runner = Mock(return_value=_repolab.reply())
    result = execute_patch_transaction(
        repo,
        _repolab.reply(stdout=DIFF),
        {"id": "ticket-496", "inputs": {"promotion_mode": "branch", "verify_command": "fixture-verify"}},
        runner,
    )
    assert result.outcome is None
    assert "KORU_GOVERNED_WORKTREE_OK" not in os.environ


def _admission_result(request: dict) -> dict:
    keys = (
        "repositoryRef", "ticketId", "branchRef", "worktreeId",
        "ownerSession", "planHash", "scopeHash", "baseSha",
    )
    bindings = {key: request[key] for key in keys}
    lease = {
        "schema": "wellmanifest.change-lease/v1",
        "phase": "editing",
        "leaseId": "lease-fixture",
        "ownerActor": "agent:fixture",
        "targetBranch": "main",
        "leaseRevision": 7,
        "fencingToken": 3,
        "expiresAt": "2099-01-01T00:00:00Z",
        "ticketId": request["ticketId"],
        "worktreeId": request["worktreeId"],
        "branchRef": request["branchRef"],
        "ownerSession": request["ownerSession"],
        "scopeHash": request["scopeHash"],
    }
    return {
        "schema": "subactor.repository-admission/v1",
        "requestId": request["requestId"],
        "authorizationGranted": True,
        "capabilities": ["workspace_write"],
        "policySha256": "a" * 64,
        "authorityRef": "policy:fixture",
        "admissionExpiresAt": "2099-01-01T00:00:00Z",
        "bindings": bindings,
        "lease": lease,
    }


def _write_admission_profile(
    tmp_path: Path,
    root: Path,
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    write_intent: bool = True,
    mutator=None,
) -> tuple[dict, dict]:
    ticket = root.name.split("--", 1)[0]
    branch = git(root, "symbolic-ref", "HEAD")
    if write_intent:
        intent = root / "project" / ticket / "intent.json"
        intent.parent.mkdir(parents=True, exist_ok=True)
        intent.write_text(
            json.dumps({"ticket": ticket, "allowedPaths": ["a.txt"]}), encoding="utf-8"
        )
    request = {
        "schema": "subactor.repository-admission-request/v1",
        "requestId": "request-fixture",
        "repositoryRef": "semcod/koru",
        "ticketId": ticket,
        "branchRef": branch,
        "worktreeId": root.name,
        "ownerSession": "session-fixture",
        "planHash": "1" * 64,
        "scopeHash": "2" * 64,
        "baseSha": git(repo, "rev-parse", "HEAD"),
    }
    result = _admission_result(request)
    if mutator is not None:
        mutator(result)
    receipt = json.loads(json.dumps(result))
    client = tmp_path / "writer-client.json"
    client.write_text("{}", encoding="utf-8")
    receipt_path = tmp_path / "writer-receipt.json"
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    profile = {
        "schema": "koru.writer-admission-profile/v1",
        "client": str(client),
        "client_sha256": "b" * 64,
        "request": request,
        "receipt": receipt,
    }
    profile_path = tmp_path / "writer-profile.json"
    profile_path.write_text(json.dumps(profile), encoding="utf-8")
    monkeypatch.setenv(workspace.WRITER_ADMISSION_PROFILE_ENV, str(profile_path))
    monkeypatch.setenv(
        workspace.WRITER_ADMISSION_PROFILE_SHA256_ENV,
        hashlib.sha256(profile_path.read_bytes()).hexdigest(),
    )
    return request, result


def _install_admission_client(
    monkeypatch: pytest.MonkeyPatch,
    *,
    result: dict | None = None,
    error: Exception | None = None,
) -> list[dict]:
    calls: list[dict] = []

    class Client:
        def __init__(self, config, sha256, primary):
            calls.append({"config": config, "sha256": sha256, "primary": primary})

        def check(self, request, receipt):
            if error is not None:
                raise error
            return result

    monkeypatch.setattr(workspace, "AdmissionClient", Client)
    return calls


def test_genuine_controller_admission_allows_patch(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = governed_root(repo, True)
    _, result = _write_admission_profile(tmp_path, root, repo, monkeypatch)
    calls = _install_admission_client(monkeypatch, result=result)
    monkeypatch.setenv("KORU_QUEUE_WORKTREE", "0")
    runner = Mock(return_value=_repolab.reply())

    outcome = execute_patch_transaction(
        root, _repolab.reply(stdout=DIFF),
        {"id": "T-1", "inputs": {"promotion_mode": "apply"}}, runner,
    )

    assert outcome.outcome is None
    assert (root / "a.txt").read_text() == "new\n"
    assert calls and calls[0]["primary"] == repo
    runner.assert_not_called()


@pytest.mark.parametrize("lease_body", [
    '{"phase":"editing","fencingToken":999,"capability":"workspace_write"}',
    '{"schema":"wellmanifest.change-lease/v1","ticketId":"ticket-001","phase":"released"}',
    "{not-valid-json",
])
def test_environment_flag_and_local_lease_are_not_admission(
    repo: Path, monkeypatch: pytest.MonkeyPatch, lease_body: str,
) -> None:
    root = governed_root(repo, True)
    lease = root / ".subactor/leases" / f"{root.name}.json"
    lease.parent.mkdir(parents=True)
    lease.write_text(lease_body)
    monkeypatch.setenv("KORU_GOVERNED_WORKTREE_OK", "1")
    monkeypatch.setenv("KORU_QUEUE_WORKTREE", "0")
    runner = Mock(return_value=_repolab.reply())

    result = execute_patch_transaction(
        root, _repolab.reply(stdout=DIFF),
        {"id": "T-1", "inputs": {"promotion_mode": "apply"}}, runner,
    )

    assert_refused(result, root, runner)


def test_copied_unrelated_ticket_intent_cannot_authorize(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = governed_root(repo, True)
    _write_admission_profile(tmp_path, root, repo, monkeypatch, write_intent=False)
    unrelated = root / "project" / "ticket-999" / "intent.json"
    unrelated.parent.mkdir(parents=True)
    unrelated.write_text(
        json.dumps({"ticket": "ticket-999", "allowedPaths": ["a.txt"]}), encoding="utf-8"
    )
    calls = _install_admission_client(monkeypatch, result={})
    monkeypatch.setenv("KORU_QUEUE_WORKTREE", "0")
    runner = Mock(return_value=_repolab.reply())

    result = execute_patch_transaction(
        root, _repolab.reply(stdout=DIFF),
        {"id": "T-1", "inputs": {"promotion_mode": "apply"}}, runner,
    )

    assert_refused(result, root, runner)
    assert not calls


def test_unavailable_controller_fails_closed_with_structured_reason(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = governed_root(repo, True)
    _write_admission_profile(tmp_path, root, repo, monkeypatch)
    _install_admission_client(
        monkeypatch, error=AdmissionUnavailable("controller offline"),
    )
    monkeypatch.setenv("KORU_QUEUE_WORKTREE", "0")
    runner = Mock(return_value=_repolab.reply())

    result = execute_patch_transaction(
        root, _repolab.reply(stdout=DIFF),
        {"id": "T-1", "inputs": {"promotion_mode": "apply"}}, runner,
    )

    assert_refused(result, root, runner)
    assert "admission_controller_unavailable" in result.outcome.message
    assert "https" not in result.outcome.message


def test_foreign_controller_binding_cannot_authorize(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = governed_root(repo, True)
    _, foreign = _write_admission_profile(
        tmp_path, root, repo, monkeypatch,
        mutator=lambda result: result["bindings"].update(worktreeId="ticket-999--foreign"),
    )
    _install_admission_client(monkeypatch, result=foreign)
    monkeypatch.setenv("KORU_QUEUE_WORKTREE", "0")
    runner = Mock(return_value=_repolab.reply())

    result = execute_patch_transaction(
        root, _repolab.reply(stdout=DIFF),
        {"id": "T-1", "inputs": {"promotion_mode": "apply"}}, runner,
    )

    assert_refused(result, root, runner)
    assert "admission_binding_mismatch" in result.outcome.message
