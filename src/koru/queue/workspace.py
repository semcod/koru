"""Git and filesystem operations behind a patch transaction.

Everything that touches disk lives here: applying and reverting a diff,
fingerprinting files so concurrent edits can be detected, and retaining
worktree evidence from patch verification. Kept separate from policy so the
rules about *whether* a patch may land stay readable on their own.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from koru.git_attribution import KORU_COMMIT_OPTIONS
from koru.repository_admission import AdmissionClient, AdmissionUnavailable


def _git(project: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=project,
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
    )


@dataclass(frozen=True)
class PatchApplyResult:
    """Outcome of applying an agent-proposed diff."""

    ok: bool
    detail: str
    changed_files: tuple[str, ...] = ()


def apply_unified_diff(project: Path, diff: str) -> PatchApplyResult:
    """Apply a diff to the workspace, refusing anything that does not apply cleanly.

    ``git apply --check`` runs first so a malformed or stale patch changes
    nothing at all, rather than leaving the tree half-edited.
    """
    if not (project / ".git").exists():
        return PatchApplyResult(
            ok=False,
            detail=f"{project} is not a git repository — patch mode needs one to apply and roll back",
        )

    check = _git(project, "apply", "--check", "-", stdin=diff)
    if check.returncode != 0:
        return PatchApplyResult(
            ok=False,
            detail=f"patch does not apply cleanly: {(check.stderr or '').strip()[:400]}",
        )

    listed = _git(project, "apply", "--numstat", "-", stdin=diff)
    changed = tuple(line.split("\t")[-1].strip() for line in (listed.stdout or "").splitlines() if line.strip())

    applied = _git(project, "apply", "-", stdin=diff)
    if applied.returncode != 0:
        return PatchApplyResult(
            ok=False,
            detail=f"git apply failed: {(applied.stderr or '').strip()[:400]}",
        )
    return PatchApplyResult(ok=True, detail="patch applied", changed_files=changed)


def revert_files(project: Path, files: tuple[str, ...]) -> None:
    """Restore tracked files to HEAD — the rollback path for a failed verify."""
    if not files:
        return
    _git(project, "checkout", "--", *files)


def reverse_unified_diff(project: Path, diff: str) -> PatchApplyResult:
    """Undo only this diff, including added/deleted files, without touching the index.

    Refuse changed context instead of restoring HEAD over concurrent edits.
    Git applies all hunks atomically unless --reject is requested; never use it.
    """
    try:
        checked = _git(project, "apply", "--reverse", "--check", "-", stdin=diff)
        if checked.returncode != 0:
            return PatchApplyResult(False, f"reverse patch does not apply: {checked.stderr.strip()[:400]}")
        applied = _git(project, "apply", "--reverse", "-", stdin=diff)
    except OSError as exc:
        return PatchApplyResult(False, f"reverse patch could not run: {exc}")
    if applied.returncode != 0:
        return PatchApplyResult(False, f"reverse patch failed: {applied.stderr.strip()[:400]}")
    return PatchApplyResult(True, "patch reversed")


def diff_target_files(project: Path, diff: str) -> tuple[str, ...]:
    """List the paths a diff touches, without applying it."""
    listed = _git(project, "apply", "--numstat", "-", stdin=diff)
    return tuple(
        dict.fromkeys(
            line.split("\t")[-1].strip()
            for line in (listed.stdout or "").splitlines()
            if line.strip()
        )
    )


@dataclass(frozen=True)
class FileFingerprint:
    """Enough of a file's identity to detect that someone else changed it."""

    exists: bool
    sha256: str | None
    mode: int | None
    symlink_target: str | None


def fingerprint_files(project: Path, paths: tuple[str, ...]) -> dict[str, FileFingerprint]:
    """Capture the current state of the files a patch will touch."""
    prints: dict[str, FileFingerprint] = {}
    for rel in paths:
        target = project / rel
        if target.is_symlink():
            prints[rel] = FileFingerprint(True, None, None, os.readlink(target))
            continue
        if not target.is_file():
            prints[rel] = FileFingerprint(False, None, None, None)
            continue
        stat = target.stat()
        prints[rel] = FileFingerprint(
            exists=True,
            sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
            mode=stat.st_mode & 0o777,
            symlink_target=None,
        )
    return prints


def changed_since(project: Path, baseline: dict[str, FileFingerprint]) -> tuple[str, ...]:
    """Paths whose on-disk state no longer matches the captured baseline."""
    current = fingerprint_files(project, tuple(baseline))
    return tuple(sorted(rel for rel, before in baseline.items() if current.get(rel) != before))


def dirty_paths(project: Path, paths: tuple[str, ...]) -> tuple[str, ...]:
    """Which of *paths* carry uncommitted work.

    ``git checkout --`` restores from the index, so reverting a file that
    already held the user's unstaged edits destroys them. Direct-apply mode
    must therefore refuse to touch a dirty file rather than promise a rollback
    it cannot honour.
    """
    if not paths:
        return ()
    status = _git(project, "status", "--porcelain", "--", *paths)
    if status.returncode != 0:
        return paths  # cannot tell — assume the worst rather than risk the edits
    return tuple(
        sorted(
            {
                line[3:].strip().strip('"').split(" -> ")[-1]
                for line in (status.stdout or "").splitlines()
                if line.strip()
            },
        ),
    )


def current_head(project: Path) -> str:
    """The commit a run is based on, or "" outside a git repository."""
    head = _git(project, "rev-parse", "HEAD")
    return (head.stdout or "").strip() if head.returncode == 0 else ""


def branch_head(project: Path, branch: str) -> str:
    """The commit a branch points at, or "" when it does not exist.

    Evidence wants the actual SHA a promotion produced, not just the ref name —
    a ref can be moved later, the recorded SHA cannot.
    """
    head = _git(project, "rev-parse", "--verify", f"refs/heads/{branch}")
    return (head.stdout or "").strip() if head.returncode == 0 else ""


def repository_is_clean(project: Path) -> bool:
    """Whether the working tree has no uncommitted changes at all.

    koru's own run bookkeeping (``.koru/`` journals, manifests, evidence) does
    not count: it is written by the very run asking the question, and treating
    it as dirt would make every journaled run refuse its own commit.
    """
    status = _git(project, "status", "--porcelain")
    if status.returncode != 0:
        return False
    lines = [line for line in (status.stdout or "").splitlines() if line.strip() and not line[3:].startswith(".koru/")]
    return not lines


def commit_on_main(
    project: Path,
    message: str,
    paths: tuple[str, ...] = (),
) -> tuple[bool, str]:
    """Commit only the patch's files on the current branch."""
    if paths:
        staged = _git(project, "add", "-f", "--", *paths)
    else:
        staged = _git(project, "add", "-A")
    if staged.returncode != 0:
        return False, (staged.stderr or staged.stdout or "").strip()[:300]
    committed = _git(project, *KORU_COMMIT_OPTIONS, "commit", "--quiet", "-m", message)
    if committed.returncode != 0:
        return False, (committed.stderr or committed.stdout or "").strip()[:300]
    head = _git(project, "rev-parse", "HEAD")
    return True, (head.stdout or "").strip()


def commit_worktree(
    worktree: Path,
    branch: str,
    message: str,
    paths: tuple[str, ...] = (),
) -> tuple[bool, str]:
    """Commit the patch's files in *worktree* onto a fresh *branch*.

    Only *paths* are staged. ``git add -A`` would sweep in whatever else the run
    left behind — koru's own event log, tool caches, test output — and the point
    of this commit is that it contains the reviewed patch and nothing else.
    The repository's normal commit hooks always run: writer admission never
    grants a ``--no-verify`` bypass.
    """
    switched = _git(worktree, "switch", "--quiet", "-c", branch)
    if switched.returncode != 0:
        return False, (switched.stderr or "").strip()[:300]
    if paths:
        staged = _git(worktree, "add", "-f", "--", *paths)
    else:
        staged = _git(worktree, "add", "-A")
    if staged.returncode != 0:
        return False, (staged.stderr or staged.stdout or "").strip()[:300]
    committed = _git(worktree, *KORU_COMMIT_OPTIONS, "commit", "--quiet", "-m", message)
    if committed.returncode != 0:
        return False, (committed.stderr or committed.stdout or "").strip()[:300]
    head = _git(worktree, "rev-parse", "HEAD")
    return True, (head.stdout or "").strip()



def worktree_enabled(project: Path) -> bool:
    """Whether to stage a patch in a throwaway worktree before promoting it.

    Requires a git repository with at least one commit, since the worktree is
    created from HEAD. ``KORU_QUEUE_WORKTREE=0`` opts out.
    """
    if (os.environ.get("KORU_QUEUE_WORKTREE") or "").strip().lower() in {"0", "false", "no", "off"}:
        return False
    if not (project / ".git").exists():
        return False
    return _git(project, "rev-parse", "--verify", "HEAD").returncode == 0


def _worktree_location(project: Path, run_id: str) -> Path:
    """Where to put the staging worktree.

    Adopts Wellmanifest Worktrees v5: delivery and staging worktrees are placed under
    `<primary>/.worktrees/ticket-<run_id>`.
    """
    override = (os.environ.get("KORU_QUEUE_WORKTREE_DIR") or "").strip()
    safe_token = str(run_id or "").strip() or "run"
    slug = safe_token if safe_token.startswith("ticket-") else f"ticket-{safe_token}"

    if override:
        return Path(override).expanduser() / slug

    return project / ".worktrees" / slug


def prune_stale_worktrees(project: Path) -> None:
    """Compatibility entry point; unknown worktrees require owner reconciliation.

    A matching directory name or missing registration does not establish that
    its contents are disposable. Queue execution never prunes registrations or
    removes orphan directories, including those from interrupted runs.
    """


class StagingAdmissionRequired(RuntimeError):
    """Legacy staging cannot satisfy this workspace's execution contract."""

    def __init__(self, message: str, *, reason: str = "admission_denied") -> None:
        super().__init__(message)
        self.reason = reason


def _git_overrides() -> bool:
    return any(
        os.environ.get(key)
        for key in (
            "GIT_DIR",
            "GIT_WORK_TREE",
            "GIT_COMMON_DIR",
            "GIT_INDEX_FILE",
            "GIT_OBJECT_DIRECTORY",
            "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        )
    )


WRITER_ADMISSION_PROFILE_ENV = "KORU_WRITER_ADMISSION_PROFILE"
WRITER_ADMISSION_PROFILE_SHA256_ENV = "KORU_WRITER_ADMISSION_PROFILE_SHA256"
_WRITER_ADMISSION_SCHEMA = "koru.writer-admission-profile/v1"
_WRITER_ADMISSION_LIMIT = 65_536
_SHA256 = re.compile(r"[a-f0-9]{64}\Z")
_TICKET_ID = re.compile(r"ticket-[0-9]{3,}\Z")
_REPOSITORY_REF = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
_BASE_SHA = re.compile(r"[a-f0-9]{40}\Z")


def _admission_denied(reason: str, detail: str) -> StagingAdmissionRequired:
    return StagingAdmissionRequired(
        f"Governed patch execution requires protected controller admission; {reason}: {detail}",
        reason=reason,
    )


def _external_admission_file(value: object, primary: Path, *, reason: str) -> Path:
    if not isinstance(value, str) or not value or value != value.strip():
        raise _admission_denied(reason, "an absolute external path is required")
    path = Path(value)
    if (
        not path.is_absolute()
        or str(path) != value
        or ".." in path.parts
        or path.is_relative_to(primary)
        or any(component.is_symlink() for component in (path, *path.parents))
    ):
        raise _admission_denied(reason, "the path must be canonical, external and symlink-free")
    return path


def _unique_document_fields(pairs: list[tuple[str, object]]) -> dict:
    value: dict = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate document field")
        value[key] = item
    return value


def _read_admission_document(path: Path, *, reason: str) -> tuple[bytes, object]:
    try:
        with path.open("rb") as stream:
            raw = stream.read(_WRITER_ADMISSION_LIMIT + 1)
    except OSError as exc:
        raise _admission_denied(reason, "the document is unavailable") from exc
    if len(raw) > _WRITER_ADMISSION_LIMIT:
        raise _admission_denied(reason, "the document exceeds its size limit")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_document_fields)
    except (UnicodeError, ValueError) as exc:
        raise _admission_denied(reason, "the document is not valid JSON") from exc
    if not isinstance(value, dict):
        raise _admission_denied(reason, "the document must be a JSON object")
    return raw, value


def _load_writer_admission_profile(primary: Path) -> dict | None:
    """Load the operator-pinned profile that locates the canonical controller.

    The profile is not admission evidence by itself; it only points at the
    controller, the accepted request and its matching receipt. Every effect
    still depends on the controller's live authenticated answer.
    """
    location = (os.environ.get(WRITER_ADMISSION_PROFILE_ENV) or "").strip()
    pin = (os.environ.get(WRITER_ADMISSION_PROFILE_SHA256_ENV) or "").strip()
    if not location and not pin:
        return None
    if not location or not _SHA256.fullmatch(pin):
        raise _admission_denied(
            "admission_profile_incomplete",
            "both the profile path and its SHA-256 pin are required",
        )
    path = _external_admission_file(location, primary, reason="admission_profile_invalid")
    raw, profile = _read_admission_document(path, reason="admission_profile_invalid")
    if hashlib.sha256(raw).hexdigest() != pin:
        raise _admission_denied("admission_profile_pin_mismatch", "the profile bytes changed")
    if set(profile) != {"schema", "client", "client_sha256", "request", "receipt"} or (
        profile.get("schema") != _WRITER_ADMISSION_SCHEMA
    ):
        raise _admission_denied("admission_profile_invalid", "the profile shape is unsupported")
    return profile


def _primary_checkout(project: Path) -> Path:
    common = _git(project, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if common.returncode != 0 or not common.stdout.strip():
        raise _admission_denied(
            "admission_primary_unavailable", "the primary checkout cannot be established"
        )
    return Path(common.stdout.strip()).parent


def _ticket_worktree_id(project: Path) -> str:
    name = Path(os.path.abspath(project)).name
    return name.split("--", 1)[0] if name.startswith("ticket-") else ""


def _local_ticket_intent(project: Path, ticket: str) -> dict | None:
    if not _TICKET_ID.fullmatch(ticket):
        return None
    path = project / "project" / ticket / "intent.json"
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict) or payload.get("ticket") != ticket:
        return None
    allowed = payload.get("allowedPaths")
    if not isinstance(allowed, list) or not allowed or any(
        not isinstance(item, str) or not item for item in allowed
    ):
        return None
    return payload


def _authenticated_writer_admission(project: Path, primary: Path) -> dict | None:
    """Return the controller's authenticated admission, or ``None`` when absent.

    This is the only writer-admission boundary. It binds the live controller
    answer to the exact repository, ticket, worktree, branch, owner session,
    scope and CAS/fencing cursor. An unavailable, malformed or mismatched
    result fails closed; no environment flag, intent file or local lease file
    can stand in for it.
    """
    profile = _load_writer_admission_profile(primary)
    if profile is None:
        return None
    request = profile["request"]
    receipt = profile["receipt"]
    if not isinstance(request, dict) or not isinstance(receipt, dict):
        raise _admission_denied("admission_profile_invalid", "request and receipt must be objects")
    if set(request) != {
        "schema", "requestId", "repositoryRef", "ticketId", "branchRef",
        "worktreeId", "ownerSession", "planHash", "scopeHash", "baseSha",
    } or request.get("schema") != "subactor.repository-admission-request/v1":
        raise _admission_denied("admission_binding_mismatch", "the admission request shape is unsupported")

    worktree = Path(os.path.abspath(project))
    ticket = _ticket_worktree_id(worktree)
    branch_ref = _git(worktree, "symbolic-ref", "--quiet", "HEAD").stdout.strip()
    intent = _local_ticket_intent(worktree, ticket)
    bindings = {
        "repositoryRef": request.get("repositoryRef"),
        "ticketId": ticket,
        "branchRef": branch_ref,
        "worktreeId": worktree.name,
        "ownerSession": request.get("ownerSession"),
        "planHash": request.get("planHash"),
        "scopeHash": request.get("scopeHash"),
        "baseSha": request.get("baseSha"),
    }
    if (
        intent is None
        or not _REPOSITORY_REF.fullmatch(str(request.get("repositoryRef") or ""))
        or request.get("ticketId") != ticket
        or request.get("worktreeId") != worktree.name
        or request.get("branchRef") != branch_ref
        or not branch_ref.startswith("refs/heads/")
        or branch_ref == "refs/heads/main"
        or not isinstance(request.get("ownerSession"), str)
        or not request["ownerSession"].strip()
        or not _SHA256.fullmatch(str(request.get("planHash") or ""))
        or not _SHA256.fullmatch(str(request.get("scopeHash") or ""))
        or not _BASE_SHA.fullmatch(str(request.get("baseSha") or ""))
    ):
        raise _admission_denied(
            "admission_binding_mismatch",
            "the request does not bind this repository, ticket, worktree, branch, owner and intent",
        )

    try:
        client = AdmissionClient(
            _external_admission_file(profile["client"], primary, reason="admission_profile_invalid"),
            str(profile.get("client_sha256") or ""),
            primary,
        )
        result = client.check(request, receipt)
    except AdmissionUnavailable as exc:
        raise _admission_denied("admission_controller_unavailable", str(exc)) from exc
    except OSError as exc:
        raise _admission_denied(
            "admission_controller_unavailable", "the controller trust material is unavailable"
        ) from exc
    except (TypeError, KeyError, ValueError, AttributeError) as exc:
        raise _admission_denied(
            "admission_controller_invalid", "the controller returned an unusable answer"
        ) from exc

    if not isinstance(result, dict):
        raise _admission_denied("admission_controller_invalid", "the controller returned no admission")
    actual = result.get("bindings")
    lease = result.get("lease")
    receipt_lease = receipt.get("lease") if isinstance(receipt, dict) else None
    if (
        result.get("authorizationGranted") is not True
        or not isinstance(actual, dict)
        or any(actual.get(key) != value for key, value in bindings.items())
        or not isinstance(lease, dict)
        or lease.get("phase") != "editing"
        or lease.get("ticketId") != ticket
        or lease.get("worktreeId") != worktree.name
        or lease.get("branchRef") != branch_ref
        or lease.get("ownerSession") != request["ownerSession"]
        or lease.get("scopeHash") != request["scopeHash"]
        or not isinstance(lease.get("leaseId"), str)
        or not lease["leaseId"]
        or type(lease.get("leaseRevision")) is not int
        or lease["leaseRevision"] < 1
        or type(lease.get("fencingToken")) is not int
        or lease["fencingToken"] < 1
        or not isinstance(receipt_lease, dict)
        or any(lease.get(key) != receipt_lease.get(key) for key in (
            "leaseId", "leaseRevision", "fencingToken"
        ))
    ):
        raise _admission_denied(
            "admission_binding_mismatch",
            "the controller result does not match this worktree's current writer cursor",
        )
    return result


def _is_admitted_ticket_worktree(project: Path) -> bool:
    """Return True only for an authenticated governed ticket worktree."""
    try:
        resolved = Path(os.path.abspath(project))
        return _authenticated_writer_admission(resolved, _primary_checkout(resolved)) is not None
    except (StagingAdmissionRequired, OSError, ValueError):
        return False


def _has_governance_marker(root: Path) -> bool:
    gov = root / ".governance"
    if not gov.is_dir():
        return False
    manifest = gov / "manifest.json"
    if manifest.exists():
        if (root / "project" / "new-ticket.sh").is_file():
            return True
        try:
            payload = json.loads(manifest.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            return True
        if isinstance(payload, dict):
            schema = str(payload.get("schema") or "").strip()
            std = payload.get("standard")
            std_id = str(std.get("id") or "").strip() if isinstance(std, dict) else ""
            if schema == "wellmanifest.manifest/v1" or std_id.startswith("profile:"):
                return False
        return True
    try:
        return not any(gov.iterdir())
    except OSError:
        return True


def require_unmanaged_patch_workspace(project: Path) -> None:
    """Refuse legacy patch writes where protected repository admission is required."""
    if _git_overrides():
        raise StagingAdmissionRequired("Git environment overrides are not allowed for patch execution")
    absolute = Path(os.path.abspath(project))
    if any(path.is_symlink() for path in (absolute, *absolute.parents)):
        raise StagingAdmissionRequired("Patch execution through symlink paths is forbidden")
    primary = _primary_checkout(project)
    if _has_governance_marker(project) or _has_governance_marker(primary):
        admission = _authenticated_writer_admission(absolute, primary)
        if admission is not None:
            return
        raise _admission_denied(
            "admission_required",
            "an authenticated canonical controller result for this exact repository, ticket, "
            "worktree, owner, scope and fencing revision is required",
        )


def _remove_unchanged_staging(
    project: Path, path: Path, head: str, git_dir: str, seeds: dict[str, FileFingerprint],
) -> None:
    """Remove only this invocation's unchanged, detached and empty staging tree.

    A seeded file that Git ignores is this invocation's own copy. While it still
    has its seeded content it is not a result and does not keep the tree.
    """
    if not head or not git_dir or not path.is_dir() or _git_overrides() or path.resolve() != path.absolute():
        return
    current_dir = _git(path, "rev-parse", "--absolute-git-dir")
    current_head = _git(path, "rev-parse", "HEAD")
    branch = _git(path, "symbolic-ref", "--quiet", "HEAD")
    status = _git(path, "status", "--porcelain=v1", "--untracked-files=all", "--ignored")
    current_seeds = fingerprint_files(path, tuple(seeds))
    own_copies = {f"!! {rel}" for rel, seeded in seeds.items() if current_seeds.get(rel) == seeded}
    non_koru_lines = [
        ln for ln in (status.stdout or "").splitlines()
        if ln.strip() and not ln[3:].startswith(".koru/") and ln not in own_copies
    ]
    if (
        current_dir.returncode != 0
        or current_dir.stdout.strip() != git_dir
        or current_head.returncode != 0
        or current_head.stdout.strip() != head
        or branch.returncode != 1
        or status.returncode != 0
        or non_koru_lines
    ):
        logging.getLogger(__name__).warning("Preserved staging worktree for reconciliation: %s", path)
        return
    if (path / ".koru").exists():
        shutil.rmtree(path / ".koru", ignore_errors=True)
    # Git performs its own dirty/locked check. Never retry with --force.
    removed = _git(project, "worktree", "remove", str(path))
    if removed.returncode != 0:
        logging.getLogger(__name__).warning("Staging removal refused; preserved for reconciliation: %s", path)


@contextmanager
def staging_worktree(project: Path, seed_files: tuple[str, ...]) -> Iterator[Path | None]:
    """Yield unmanaged staging, retaining every changed or interrupted result.

    The agent read the *working tree*, so its diff is written against whatever
    is on disk — including uncommitted edits. A worktree checked out at HEAD
    would therefore reject the patch, so the files the patch touches are copied
    across before it is applied. Yields None when the worktree cannot be
    created, leaving the caller to fall back to in-place execution.
    """
    require_unmanaged_patch_workspace(project)
    try:
        path = _worktree_location(project, uuid4().hex[:12])
        if any(component.is_symlink() for component in (path, *path.parents)):
            raise StagingAdmissionRequired("Staging location contains a symlink")
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        # Read-only checkouts are normal in containers and CI — koru's own
        # noVNC image mounts the repo at /opt/koru:ro. Degrade to in-place
        # execution, which refuses to touch dirty files, rather than crashing
        # the queue over a directory that cannot be created.
        yield None
        return
    created = _git(project, "worktree", "add", "--detach", "--quiet", str(path), "HEAD")
    if created.returncode != 0:
        yield None
        return
    head = _git(path, "rev-parse", "HEAD").stdout.strip()
    git_dir = _git(path, "rev-parse", "--absolute-git-dir").stdout.strip()
    completed = False
    seeded: list[str] = []
    try:
        for rel in seed_files:
            source = project / rel
            if not source.is_file():
                continue
            destination = path / rel
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
            seeded.append(rel)
        seeds = fingerprint_files(path, tuple(seeded))
        yield path
        completed = True
    finally:
        if completed:
            try:
                _remove_unchanged_staging(project, path, head, git_dir, seeds)
            except OSError:
                # Another owner can remove or move the tree during observation.
                # Cleanup must not turn verified execution into an exception.
                logging.getLogger(__name__).warning("Staging cleanup unavailable; reconcile exact path: %s", path)
        else:
            logging.getLogger(__name__).warning("Preserved interrupted staging worktree: %s", path)
