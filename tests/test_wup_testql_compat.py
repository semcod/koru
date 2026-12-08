"""Tests for `koru-wup-testql` compatibility launcher."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from koru.wup_testql_compat import _normalize_args, _package_version, main

SRC_ROOT = Path(__file__).resolve().parent.parent / "src"


def test_normalize_timeout_arguments() -> None:
    """Normalize `--timeout` seconds/milliseconds forms into bare ms strings."""
    assert _normalize_args(["--timeout", "1.5s", "--timeout=250ms"]) == [
        "--timeout",
        "1500",
        "--timeout=250",
    ]


@pytest.mark.parametrize("flag", ["--version", "-V"])
def test_version_flag_exits_without_exec(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, flag: str
) -> None:
    """`koru-wup-testql --version` / `-V` prints version and avoids os.execvp."""

    def _unexpected_exec(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("os.execvp must not run for --version/-V")

    monkeypatch.setattr(os, "execvp", _unexpected_exec)
    rc = main([flag])
    assert rc == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == f"koru-wup-testql {_package_version()}"


def test_version_subprocess() -> None:
    """Running `python -m koru.wup_testql_compat --version` exits 0 and prints version."""
    env = {
        **os.environ,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": str(SRC_ROOT),
    }
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "koru.wup_testql_compat", "--version"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert proc.returncode == 0
    assert proc.stdout.strip() == f"koru-wup-testql {_package_version()}"
