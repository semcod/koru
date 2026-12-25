"""A patch may not promote files outside ticket.files (semcod/koru#726)."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from koru.queue.transaction.preflight import (
    PATCH_TARGETS_OUTSIDE_DECLARED_FILES,
    screen_promotion_preconditions,
    undeclared_targets,
)


def _plan(ticket: dict, targets: tuple[str, ...]):
    return SimpleNamespace(
        project=Path("/nonexistent"), ticket=ticket, targets=targets, mode="branch"
    )


def test_strict_files_refuses_undeclared_target() -> None:
    plan = _plan(
        {"files": ["test/a.mjs"], "inputs": {"strict_files": True}},
        ("test/a.mjs", "tests/a.mjs"),
    )
    assert undeclared_targets(plan) == ("tests/a.mjs",)
    refusal = screen_promotion_preconditions(plan)
    assert refusal is not None
    assert refusal.code == PATCH_TARGETS_OUTSIDE_DECLARED_FILES
    assert "tests/a.mjs" in refusal.message


def test_strict_files_accepts_declared_targets_and_dot_prefix() -> None:
    plan = _plan({"files": ["./src/x.py"], "inputs": {"strict_files": True}}, ("src/x.py",))
    assert undeclared_targets(plan) == ()
    assert screen_promotion_preconditions(plan) is None


def test_declared_files_restrict_the_patch_without_opting_in() -> None:
    plan = _plan({"files": ["src/x.py"], "inputs": {}}, ("src/x.py", "src/y.py"))
    assert undeclared_targets(plan) == ("src/y.py",)
    refusal = screen_promotion_preconditions(plan)
    assert refusal is not None
    assert refusal.code == PATCH_TARGETS_OUTSIDE_DECLARED_FILES
    assert refusal.retryable


def test_opting_out_makes_the_list_a_hint() -> None:
    plan = _plan({"files": ["src/x.py"], "inputs": {"strict_files": False}}, ("src/y.py",))
    assert undeclared_targets(plan) == ()


@pytest.mark.parametrize(
    "files",
    [
        [],
        ["project/analysis.toon.yaml"],
        [".wup/tracks/1_quick.json"],
        ["/nonexistent/.wup/tracks/1_quick.json"],
        ["/elsewhere/report.json"],
    ],
)
def test_a_list_of_evidence_only_restricts_nothing(files: list[str]) -> None:
    assert undeclared_targets(_plan({"files": files}, ("src/y.py",))) == ()


def test_evidence_beside_a_source_file_does_not_widen_the_scope() -> None:
    plan = _plan({"files": ["project/analysis.toon.yaml", "src/x.py"]}, ("src/x.py", "src/y.py"))
    assert undeclared_targets(plan) == ("src/y.py",)


@pytest.mark.parametrize("entry", ["src/", "src/**", "src/pkg/x.py:12", "/nonexistent/src/", "."])
def test_directories_patterns_lines_and_absolute_paths_are_understood(entry: str) -> None:
    assert undeclared_targets(_plan({"files": [entry]}, ("src/pkg/x.py",))) == ()


def test_an_existing_directory_needs_no_trailing_slash(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    plan = SimpleNamespace(
        project=tmp_path, ticket={"files": ["src"]}, targets=("src/a.py", "srcfoo/a.py"), mode="branch"
    )
    assert undeclared_targets(plan) == ("srcfoo/a.py",)
