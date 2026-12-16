"""Normalize imported counters and derive review categories from observations."""

from __future__ import annotations

import json
import re
from pathlib import Path

from . import collect


def recommendations(tool: str, values: dict) -> list[dict]:
    """Map observed counters to a fixed vocabulary of review actions."""
    numbers = {key: value for key, value in values.items() if type(value) is int}
    result = []

    def add(category: str, title: str) -> None:
        """Reuse only integer metrics in the model-facing summary."""
        result.append({"tool": tool, "category": category, "title": title, "counters": numbers})

    if any((values.get("errors"), values.get("warnings"))):
        add("quality_gates", "Address failed documentation and maintainability thresholds before warnings")
    if values.get("max_cc", 0) > 10:
        add("complexity", "Cover the highest-complexity branches before extracting smaller functions")
    if values.get("duplicates"):
        add("duplicates", "Compare duplicate fragments and their ownership before consolidating")
    if values.get("test_candidates"):
        add("coverage", "Check candidate test gaps against existing tests and contracts")
    if _documentation_findings(numbers):
        add("documentation", "Review empty, invalid or obsolete documentation sections")
    if any((values.get("syntax_error"), values.get("issues"))):
        add("validation", "Investigate the reported validation failures")
    if values.get("artifact_findings"):
        add("report", "Review existing Koru quality signals for this tool")
    return result


def _documentation_findings(numbers: dict) -> bool:
    """Treat nonzero chunk diagnostics as review candidates."""
    return any(n for key, n in numbers.items() if key.startswith("chunks_"))


def import_evidence(report: Path) -> dict:
    """Common counter format for additional Semcod tools, including non-CLI tools."""
    data = json.loads(collect.read(report))
    if not isinstance(data, dict) or data.get("schema") != "koru.semcod-evidence/v1":
        raise ValueError("Expected koru.semcod-evidence/v1")
    rows = data.get("results")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 128:
        raise ValueError("Expected 1 to 128 tool results")
    return _validate_rows(rows)


def _validate_rows(rows: list) -> dict:
    """Require a single bounded observation per tool in an imported report."""
    results = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"tool", "checks", "issues"}:
            raise ValueError("Each result requires tool, checks and issues")
        tool = row["tool"]
        if not isinstance(tool, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", tool) or tool in results:
            raise ValueError("Expected unique Semcod tool identifiers")
        metrics = {key: collect.number(row[key]) for key in ("checks", "issues")}
        if not metrics["checks"]:
            raise ValueError("Evidence requires at least one check")
        results[tool] = metrics
    return results
