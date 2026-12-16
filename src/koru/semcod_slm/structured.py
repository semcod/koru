"""Decode only established validator signatures and aggregate inventory results."""

from __future__ import annotations

import json
import re
from pathlib import Path

MAX_BYTES = 16 * 1024 * 1024


def read(path: Path) -> str:
    """Read a bounded UTF-8 report from a regular file."""
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("invalid or oversized report")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("oversized report")
    return raw.decode("utf-8")


def number(value: object) -> int:
    """Accept only non-negative integer counters within a fixed budget."""
    if type(value) is not int or not 0 <= value <= 1_000_000_000:
        raise ValueError("invalid metric")
    return value


def location(base: Path, raw: str, project: Path) -> str:
    """Keep reported source locations within the selected scope."""
    # Reports may use absolute paths. Resolve links before comparing either boundary.
    result = (base / raw).resolve().relative_to(project)
    if not (project / result).is_file() or not result.is_relative_to(base.relative_to(project)):
        raise ValueError("unknown source")
    return str(result)


def queue_totals(raw: str, root: Path) -> dict:
    """Bind the Planfile report to this project, discarding ticket-level data."""
    data = json.loads(raw)
    if (data["schema"], data["project_dir"], data["sprint"], data["queue"]) != (
        "planfile.executable-queue/v1",
        str(root),
        "all",
        None,
    ):
        raise ValueError("Unexpected queue scope")
    keys = ("open", "in_progress", "blocked", "done", "canceled", "failed", "review")
    counts = {key: number(data["counts"][key]) for key in (*keys, "executable", "excluded", "total_scanned")}
    total = counts["total_scanned"]
    if not isinstance(data["candidates"], list) or len(data["candidates"]) != counts["executable"]:
        raise ValueError("Inconsistent candidate count")
    if sum(counts[k] for k in keys) != total or counts["executable"] + counts["excluded"] != total:
        raise ValueError("Inconsistent Planfile queue")
    return counts


def markdown_totals(raw: str) -> dict:
    """Accept a single Mdflow summary, without storing headings, links or source text."""
    fields = {"headings": "Headings", "code_blocks": "Code blocks", "links": "Links"}
    counts = {}
    for key, label in fields.items():
        matches = re.findall(rf"^ *{label}: +(\d+)(?: \(\d+ internal, \d+ external\))? *$", raw, re.M)
        if len(matches) != 1:
            raise ValueError("Ambiguous Markdown report")
        counts[key] = number(int(matches[0]))
    return counts


def configuration(tool: str, raw: str, path: Path) -> dict:
    """Require a positive validator response rather than just exit zero."""
    if tool == "testwins":
        data = json.loads(raw)
        if data["valid"] is True and data["config"] == str(path):
            return {"config_valid": 1}
    if tool == "sumd" and raw.strip() == "✅ SUMD document is valid":
        return {"issues": 0}
    if tool == "pyqual" and re.search(r"^Validating pyqual\.yaml .*\d+ stages?, \d+ gates?", raw, re.M):
        return {"config_valid": 1}
    raise ValueError("Unrecognized validation result")


def sumd_issues(raw: str) -> dict:
    """Accept only known section diagnostics, never a parser crash."""
    lines = raw.strip().splitlines()
    if not 2 <= len(lines) <= 5 or lines[0] != "❌ Validation failed:":
        raise ValueError("No SUMD diagnostics")
    for item in lines[1:]:
        if not re.fullmatch(
            r"  - Missing (?:required section: (?:Intent|Architecture|Interfaces)|project name in header)", item
        ):
            raise ValueError("Unknown SUMD issue")
    return {"issues": len(lines) - 1}


def test_summary(tool: str, raw: str) -> dict:
    """Recognize the two supported console summaries."""
    if tool == "testless" and "No missing tests" in raw:
        return {"test_candidates": 0}
    pattern, key = (
        (r"Missing tests \((\d+)\)", "test_candidates")
        if tool == "testless"
        else (r"Test Patterns Found:\s*(\d+)", "test_patterns")
    )
    match = re.search(pattern, raw)
    if not match:
        raise ValueError("unrecognized report")
    return {key: number(int(match[1]))}
