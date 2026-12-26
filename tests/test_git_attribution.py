from __future__ import annotations

import os
import subprocess
from pathlib import Path

from koru.git_attribution import (
    KORU_AGENT_COAUTHOR_TRAILER,
    KORU_COMMIT_OPTIONS,
    install_koru_agent_coauthor_hook,
)


def _git(project: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(project), *args],
        check=True,
        capture_output=True,
        text=True,
    )


def test_only_commits_made_by_koru_get_the_coauthor(tmp_path: Path) -> None:
    _git(tmp_path, "init")
    _git(tmp_path, "config", "user.name", "Human User")
    _git(tmp_path, "config", "user.email", "human@example.com")
    (tmp_path / "README.md").write_text("hello\n", encoding="utf-8")
    _git(tmp_path, "add", "README.md")

    result = install_koru_agent_coauthor_hook(tmp_path)

    assert result.status == "installed"
    assert result.hook_path is not None
    assert os.access(result.hook_path, os.X_OK)

    _git(tmp_path, *KORU_COMMIT_OPTIONS, "commit", "-m", "chore: by koru")
    message = _git(tmp_path, "log", "-1", "--format=%B").stdout
    assert "chore: by koru" in message
    assert message.count(KORU_AGENT_COAUTHOR_TRAILER) == 1

    _git(tmp_path, "commit", "--allow-empty", "-m", "chore: by a person")
    assert _git(tmp_path, "log", "-1", "--format=%B").stdout.strip() == "chore: by a person"


def test_reinstall_replaces_the_hook_that_credited_every_commit(tmp_path: Path) -> None:
    _git(tmp_path, "init")
    hook = tmp_path / ".git" / "hooks" / "prepare-commit-msg"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(
        "#!/bin/sh\necho mine >/dev/null\n\n# >>> koru-agent-coauthor >>>\n"
        f"printf '{KORU_AGENT_COAUTHOR_TRAILER}' >> \"$1\"\n# <<< koru-agent-coauthor <<<\n",
        encoding="utf-8",
    )

    install_koru_agent_coauthor_hook(tmp_path)

    text = hook.read_text(encoding="utf-8")
    assert "echo mine" in text
    assert text.count("# >>> koru-agent-coauthor >>>") == 1
    assert "\n# koru-coauthor-installer: v2\n" in text
    assert "koru.agentCommit" in text


def test_install_hook_is_idempotent(tmp_path: Path) -> None:
    _git(tmp_path, "init")

    install_koru_agent_coauthor_hook(tmp_path)
    install_koru_agent_coauthor_hook(tmp_path)

    hook = tmp_path / ".git" / "hooks" / "prepare-commit-msg"
    text = hook.read_text(encoding="utf-8")
    assert text.count(KORU_AGENT_COAUTHOR_TRAILER) == 2


def test_install_hook_can_be_disabled(tmp_path: Path, monkeypatch) -> None:
    _git(tmp_path, "init")
    monkeypatch.setenv("KORU_AGENT_COAUTHOR", "0")

    result = install_koru_agent_coauthor_hook(tmp_path)

    assert result.status == "disabled"
    assert not (tmp_path / ".git" / "hooks" / "prepare-commit-msg").exists()
