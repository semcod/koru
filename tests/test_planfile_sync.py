from __future__ import annotations

import json
import shutil
import subprocess
import tomllib
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import yaml

from koru.queue.planfile_sync import (
    PlanfileSyncConfig,
    configured_remote_integrations,
    defer_sync_on_create,
    load_planfile_sync_config,
    resolve_sync_integrations,
    stamp_ticket_integrations,
    sync_after_ticket_create,
    sync_planfile_integrations,
)


class _FakeGitHubBackend:
    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []
        self.updated: list[tuple[str, dict[str, Any]]] = []

    def create_ticket(self, payload: dict[str, Any]) -> SimpleNamespace:
        self.created.append(payload)
        issue_id = str(100 + len(self.created))
        return SimpleNamespace(id=issue_id, url=f"https://github.com/semcod/koru/issues/{issue_id}")

    def update_ticket(self, external_id: str, **kwargs: Any) -> SimpleNamespace:
        self.updated.append((str(external_id), kwargs))
        return SimpleNamespace(id=str(external_id), url=f"https://github.com/semcod/koru/issues/{external_id}")


def _write_github_binding(project: Path, repo: str = "semcod/koru") -> Path:
    binding_path = project / ".planfile" / "integrations.oql.planfile.yaml"
    binding_path.parent.mkdir(parents=True, exist_ok=True)
    binding_path.write_text(
        yaml.safe_dump(
            {
                "integrations": {
                    "github": {
                        "repo": repo,
                        "sync": {"enqueue_on_done": True},
                    }
                }
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    return binding_path


def _snapshot_tree(root: Path) -> dict[Path, bytes]:
    return {path.relative_to(root): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def _restore_tree(root: Path, snapshot: dict[Path, bytes]) -> None:
    for path in sorted(root.rglob("*"), reverse=True):
        rel = path.relative_to(root)
        if path.is_file() and rel not in snapshot:
            path.unlink()
        elif path.is_dir() and not any(path.iterdir()):
            shutil.rmtree(path)
    for rel, content in snapshot.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)


def test_stamp_ticket_integrations_merges_without_duplicates() -> None:
    ticket = {"integration": ["github"]}
    changed = stamp_ticket_integrations(ticket, ["github", "gitlab"])
    assert changed is True
    assert ticket["integration"] == ["github", "gitlab"]


def test_load_planfile_sync_config_reads_policy_section(tmp_path: Path) -> None:
    policy_dir = tmp_path / ".planfile" / ".koru"
    policy_dir.mkdir(parents=True)
    (policy_dir / "policy.yaml").write_text(
        yaml.safe_dump(
            {
                "planfile_sync": {
                    "enabled": True,
                    "integrations": ["github"],
                    "on_create": True,
                    "on_update": False,
                }
            }
        ),
        encoding="utf-8",
    )
    config = load_planfile_sync_config(tmp_path)
    assert config == PlanfileSyncConfig(
        enabled=True,
        integrations=("github",),
        direction="to",
        on_create=True,
        on_update=False,
    )


def test_sync_after_ticket_create_stamps_and_syncs(tmp_path: Path, monkeypatch) -> None:
    policy_dir = tmp_path / ".planfile" / ".koru"
    policy_dir.mkdir(parents=True)
    (policy_dir / "policy.yaml").write_text("planfile_sync:\n  integrations: [github]\n", encoding="utf-8")

    sync_calls: list[str] = []

    def _fake_sync_integration(integration: str, project: Path, *, direction: str, dry_run: bool) -> str | None:
        sync_calls.append(integration)
        return None

    monkeypatch.setattr("koru.queue.planfile_sync._sync_integration", _fake_sync_integration)
    result = sync_after_ticket_create(tmp_path, "REFACTOR-001")
    assert result.ok is True
    assert sync_calls == ["github"]


def test_defer_sync_on_create_suppresses_per_ticket_sync(tmp_path: Path, monkeypatch) -> None:
    policy_dir = tmp_path / ".planfile" / ".koru"
    policy_dir.mkdir(parents=True)
    (policy_dir / "policy.yaml").write_text("planfile_sync:\n  integrations: [github]\n", encoding="utf-8")

    sync_calls: list[str] = []
    monkeypatch.setattr(
        "koru.queue.planfile_sync._sync_integration",
        lambda integration, project, *, direction, dry_run: sync_calls.append(integration),
    )

    with defer_sync_on_create():
        with defer_sync_on_create():
            sync_after_ticket_create(tmp_path, "REFACTOR-001")
        sync_after_ticket_create(tmp_path, "REFACTOR-002")
    assert sync_calls == []

    sync_after_ticket_create(tmp_path, "REFACTOR-003")
    assert sync_calls == ["github"]


def test_sync_planfile_integrations_noops_when_disabled(tmp_path: Path, monkeypatch) -> None:
    policy_dir = tmp_path / ".planfile" / ".koru"
    policy_dir.mkdir(parents=True)
    (policy_dir / "policy.yaml").write_text("planfile_sync:\n  enabled: false\n", encoding="utf-8")

    with patch("planfile.cli.groups.sync.core.sync_integration") as mocked:
        result = sync_planfile_integrations(tmp_path)
    assert result.ok is True
    assert result.integrations == ()
    mocked.assert_not_called()


def test_linked_checkout_does_not_inherit_gitignored_planfile_binding(tmp_path: Path) -> None:
    from planfile.integrations.config import IntegrationConfig

    primary = tmp_path / "primary"
    linked = tmp_path / "linked"
    primary.mkdir()

    subprocess.run(["git", "-C", str(primary), "init", "-b", "main"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(primary), "config", "user.name", "Test User"], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(primary), "config", "user.email", "test@example.com"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(primary), "remote", "add", "origin", "https://github.com/semcod/koru.git"],
        check=True,
        capture_output=True,
    )
    (primary / ".gitignore").write_text(".planfile/\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(primary), "add", ".gitignore"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(primary), "commit", "-m", "init"], check=True, capture_output=True)

    primary_planfile = primary / ".planfile"
    primary_planfile.mkdir()
    (primary_planfile / "config.yaml").write_text("next_id: 1\nprefix: PLF\nproject: koru\n", encoding="utf-8")
    _write_github_binding(primary, "semcod/koru")

    subprocess.run(
        ["git", "-C", str(primary), "worktree", "add", "-b", "ticket/test-sync-binding", str(linked), "main"],
        check=True,
        capture_output=True,
    )

    assert configured_remote_integrations(primary) == ("github",)
    primary_cfg = IntegrationConfig(str(primary))
    primary_cfg.load_configs()
    assert primary_cfg.get_integration_config("github")["repo"] == "semcod/koru"

    assert configured_remote_integrations(linked) == ()
    assert resolve_sync_integrations(linked) == ()

    linked_planfile = linked / ".planfile"
    linked_planfile.mkdir()
    (linked_planfile / "config.yaml").write_text("next_id: 1\nprefix: PLF\nproject: koru\n", encoding="utf-8")
    assert configured_remote_integrations(linked) == ()
    assert resolve_sync_integrations(linked) == ()
    assert configured_remote_integrations(primary) == ("github",)


def test_repository_identity_and_planfile_config_ownership_boundary() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    pyproject = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["urls"]["Repository"].endswith("/semcod/koru")

    ignore_lines = [
        line.strip()
        for line in (repo_root / ".gitignore").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert ".planfile/" in ignore_lines

    manifest = json.loads((repo_root / ".governance" / "manifest.json").read_text(encoding="utf-8"))
    workstreams = manifest["coordination"]["workstreams"]
    assert ".gitignore" in workstreams["governance"]["ownedPaths"]
    assert ".gitignore" not in workstreams["application"]["ownedPaths"]
    assert not any(".planfile" in pattern for pattern in workstreams["application"]["ownedPaths"])


def test_dry_run_and_no_sync_preserve_private_tickets_without_remote_writes(tmp_path: Path, monkeypatch) -> None:
    from planfile.core.store import PlanfileStore

    store = PlanfileStore(tmp_path)
    store.init()
    _write_github_binding(tmp_path, "semcod/koru")

    sprint = store.load_sprint("current") or {"sprint": {"tickets": {}}, "tickets": {}}
    tickets = sprint.setdefault("tickets", {})
    tickets["PLF-1"] = {
        "id": "PLF-1",
        "name": "Public ticket",
        "description": "Allowed for GitHub export",
        "status": "open",
        "priority": "normal",
        "integration": ["github"],
    }
    tickets["PLF-2"] = {
        "id": "PLF-2",
        "name": "Local-only ticket",
        "description": "PRIVATE-INTERNAL-HISTORY-DO-NOT-EXPORT",
        "status": "open",
        "priority": "normal",
        "integration": [],
    }
    store.save_sprint("current", sprint)

    backend = _FakeGitHubBackend()
    monkeypatch.setattr("planfile.cli.groups.sync.core._initialize_backend", lambda *args, **kwargs: backend)

    monkeypatch.setenv("KORU_PLANFILE_SYNC", "0")
    assert load_planfile_sync_config(tmp_path).enabled is False
    disabled_result = sync_planfile_integrations(tmp_path)
    assert disabled_result.ok is True
    assert disabled_result.integrations == ()
    assert backend.created == []
    assert backend.updated == []

    monkeypatch.delenv("KORU_PLANFILE_SYNC")
    dry_result = sync_planfile_integrations(tmp_path, dry_run=True)
    assert dry_result.ok is True
    assert dry_result.integrations == ("github",)
    assert backend.created == []
    assert backend.updated == []
    assert not (tmp_path / ".planfile" / "sync" / "github.state.yaml").exists()

    live_result = sync_planfile_integrations(tmp_path, dry_run=False)
    assert live_result.ok is True
    assert len(backend.created) == 1
    assert backend.created[0]["metadata"]["planfile_id"] == "PLF-1"
    assert "PRIVATE-INTERNAL-HISTORY-DO-NOT-EXPORT" not in repr(backend.created)
    assert "PRIVATE-INTERNAL-HISTORY-DO-NOT-EXPORT" not in repr(backend.updated)


def test_fixture_sync_is_idempotent_avoids_duplicates_and_supports_rollback(tmp_path: Path, monkeypatch) -> None:
    from planfile.core.store import PlanfileStore
    from planfile.sync.state import SyncState

    store = PlanfileStore(tmp_path)
    store.init()
    sprint = store.load_sprint("current") or {"sprint": {"tickets": {}}, "tickets": {}}
    sprint.setdefault("tickets", {})["PLF-10"] = {
        "id": "PLF-10",
        "name": "Idempotent ticket",
        "description": "Synced twice without duplicate issues",
        "status": "open",
        "priority": "high",
        "integration": ["github"],
    }
    store.save_sprint("current", sprint)

    planfile_dir = tmp_path / ".planfile"
    pre_binding_snapshot = _snapshot_tree(planfile_dir)
    _write_github_binding(tmp_path, "semcod/koru")

    backend = _FakeGitHubBackend()
    monkeypatch.setattr("planfile.cli.groups.sync.core._initialize_backend", lambda *args, **kwargs: backend)

    first = sync_planfile_integrations(tmp_path, dry_run=False)
    assert first.ok is True
    assert len(backend.created) == 1
    assert len(backend.updated) == 0
    assert SyncState(planfile_dir, "github").get_remote_id("PLF-10") == "101"

    second = sync_planfile_integrations(tmp_path, dry_run=False)
    assert second.ok is True
    assert len(backend.created) == 1
    assert len(backend.updated) == 1
    assert backend.updated[0][0] == "101"
    assert SyncState(planfile_dir, "github").get_remote_id("PLF-10") == "101"

    _restore_tree(planfile_dir, pre_binding_snapshot)
    assert configured_remote_integrations(tmp_path) == ()
    assert resolve_sync_integrations(tmp_path) == ()
    assert _snapshot_tree(planfile_dir) == pre_binding_snapshot
