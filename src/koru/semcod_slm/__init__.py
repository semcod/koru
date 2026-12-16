"""Registry of read-only Semcod commands and the source scopes they accept."""

from __future__ import annotations

from pathlib import Path

DIRECT = ("regix", "code2llm", "code2logic", "redup", "testless", "testql", "docval", "vallm", "pyqual")


def target(tool: str, scope: Path) -> Path | None:
    """Select the input each analyzer can handle."""
    if tool == "vallm":
        return scope if scope.is_file() else None
    if not scope.is_dir():
        return None
    if tool == "pyqual":
        path = scope / "pyqual.yaml"
        return path if path.is_file() else None
    if tool == "docval":
        path = scope if scope.name == "docs" else scope / "docs"
        return path if path.is_dir() else None
    return scope


def command(tool: str, path: Path) -> tuple[list[str], str]:
    """Return fixed CLI arguments and the output path within the scratch directory."""
    src = str(path)
    return {
        "regix": (["gates", "--ref", "local", "--workdir", src, "--no-cache", "-f", "json"], "stdout"),
        "code2llm": ([src, "--no-cache", "--no-png", "-f", "json", "-o", "code"], "code/analysis.json"),
        "code2logic": ([src, "-f", "json", "-o", "logic.json"], "logic.json"),
        "redup": (["scan", src, "--format", "json", "-o", "duplicates.json"], "duplicates.json"),
        "testless": (["missing", "-s", src], "stdout"),
        "testql": (["analyze", src], "stdout"),
        "docval": (["scan", src, "--project", str(path.parent), "--no-llm", "-o", "docs.json"], "docs.json"),
        "vallm": (["check", "--file", src, "-o", "json"], "stdout"),
        "pyqual": (["validate", "--config", src], "stdout"),
    }[tool]
