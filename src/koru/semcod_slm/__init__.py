"""Registry of read-only Semcod commands and the source scopes they accept."""

from __future__ import annotations

from pathlib import Path

DIRECT = (
    "regix",
    "code2llm",
    "code2logic",
    "redup",
    "testless",
    "testql",
    "docval",
    "vallm",
    "pyqual",
    "testwins",
    "sumd",
    "mdflow",
    "planfile",
)


def _document(tool: str, scope: Path) -> Path | None:
    """Resolve the default input or an explicitly selected document."""
    default = {"testwins": "configs/audit.yaml", "sumd": "SUMD.md", "mdflow": "README.md"}[tool]
    path = scope / default if scope.is_dir() else scope
    suffixes = (".yaml", ".yml") if tool == "testwins" else (".md",)
    return path if path.suffix.lower() in suffixes and path.is_file() else None


def _store(scope: Path) -> Path | None:
    """Only existing stores with local configuration qualify for inspection."""
    store = scope / ".planfile"
    config = store / "config.yaml"
    return scope if config.is_file() and not store.is_symlink() and not config.is_symlink() else None


def _config_file(scope: Path) -> Path | None:
    """Locate a Pyqual configuration in the selected directory."""
    config = scope / "pyqual.yaml"
    return config if config.is_file() else None


def target(tool: str, scope: Path) -> Path | None:
    """Select the input each analyzer can handle."""
    if tool in {"testwins", "sumd", "mdflow"}:
        return _document(tool, scope)
    if tool == "planfile":
        return _store(scope)
    if tool == "vallm":
        return scope if scope.is_file() else None
    if not scope.is_dir():
        return None
    if tool == "pyqual":
        return _config_file(scope)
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
        "testwins": (["validate", "--config", src], "stdout"),
        "sumd": (["validate", src], "stdout"),
        "mdflow": (["analyze", src, "--format", "md", "--output", "markdown"], "stdout"),
        "planfile": (["executable-queue", "--project", src, "--sprint", "all", "--format", "json"], "stdout"),
        "pyqual": (["validate", "--config", src], "stdout"),
    }[tool]
