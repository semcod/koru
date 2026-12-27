"""TODO tickets are only useful for files that a commit can change."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from koru.scan_todo import scan_todo_markers

MARKERS = "# TODO: a\n# TODO: b\n# TODO: c\n"


def write(root: Path, rel: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(MARKERS, encoding="utf-8")


def scanned(root: Path) -> set[str]:
    return {str(rel) for item in scan_todo_markers(root) for rel in item.files}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    for rel in ("src/app.py", "src/new.py", ".tool/backups/run/lib/pip.py", "żółć kopia/x.py"):
        write(tmp_path, rel)
    (tmp_path / ".gitignore").write_text(".tool/\n*kopia/\n", encoding="utf-8")
    return tmp_path


def test_git_ignored_files_get_no_ticket(project: Path) -> None:
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    subprocess.run(["git", "-C", str(project), "add", "src/app.py"], check=True)
    assert scanned(project) == {"src/app.py", "src/new.py"}


def test_a_project_without_git_is_scanned_as_before(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(project.parent))
    assert len(scanned(project)) == 4
