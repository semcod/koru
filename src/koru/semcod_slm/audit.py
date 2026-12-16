"""Combine measurements and imported diagnostics before optional prioritization."""

from __future__ import annotations

import json
import re
from collections import Counter
from http.client import HTTPException
from pathlib import Path

from koru.semcod_tools import detect_semcod_tools

from . import DIRECT, collect, local


def recommendations(tool: str, values: dict) -> list[dict]:
    """Map observed counters to a fixed vocabulary of review actions."""
    numbers = {key: value for key, value in values.items() if type(value) is int}
    result = []

    def add(category: str, title: str) -> None:
        """Reuse only integer metrics in the model-facing summary."""
        result.append({"tool": tool, "category": category, "title": title, "counters": numbers})

    if values.get("errors") or values.get("warnings"):
        add("quality_gates", "Address failed documentation and maintainability thresholds before warnings")
    if values.get("max_cc", 0) > 10:
        add("complexity", "Cover the highest-complexity branches before extracting smaller functions")
    if values.get("duplicates"):
        add("duplicates", "Compare duplicate fragments and their ownership before consolidating")
    if values.get("test_candidates"):
        add("coverage", "Check candidate test gaps against existing tests and contracts")
    if any(n for key, n in numbers.items() if key.startswith("chunks_")):
        add("documentation", "Review empty, invalid or obsolete documentation sections")
    if values.get("syntax_error") or values.get("issues"):
        add("validation", "Investigate the reported validation failures")
    if values.get("artifact_findings"):
        add("report", "Review existing Koru quality signals for this tool")
    return result


def import_evidence(report: Path) -> dict:
    """Common counter format for additional Semcod tools, including non-CLI tools."""
    data = json.loads(collect.read(report))
    if not isinstance(data, dict) or data.get("schema") != "koru.semcod-evidence/v1":
        raise ValueError("Expected koru.semcod-evidence/v1")
    rows = data.get("results")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 128:
        raise ValueError("Expected 1 to 128 tool results")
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


def _observations(
    project: Path,
    scope: Path,
    catalog: dict,
    tools: list[str],
    artifacts: bool,
    evidence: Path | None,
    include_checks: bool,
) -> list[dict]:
    """Collect requested sources independently and preserve their provenance."""
    observations = []

    def observe(tool: str, source: str, record: dict) -> None:
        """Retain the source even if the same tool has multiple reports."""
        observations.append({"tool": tool, "source": source, **record})

    if evidence:
        for tool, values in import_evidence(evidence).items():
            observe(tool, "import", {"status": "observed", "metrics": values})
    if artifacts:
        from koru.scan_artifacts import scan_semcod_quality_artifacts

        signals = scan_semcod_quality_artifacts(scope)
        for tool, n in Counter(item.signal.split("_")[0] for item in signals).items():
            observe(tool, "artifact", {"status": "observed", "metrics": {"artifact_findings": n}})

    defaults = DIRECT if include_checks or not evidence else ()
    for tool in dict.fromkeys(tools or defaults):
        if tool not in DIRECT:
            raise ValueError("Unknown analyzer")
        result = collect.collect(tool, catalog[tool].command, scope, project)
        if tools and result["status"] == "not_applicable":
            raise ValueError(f"{tool} cannot analyze the selected path")
        observe(tool, "cli", result)

    return observations


def _advise(model: str | None, candidates: list[dict]) -> dict:
    """Keep the original observations available on model failure."""
    advisor = {"status": "off"}
    if model:
        advisor = {"model": model, "status": "no_candidates", "considered": len(candidates)}
        try:
            advisor["parameters"] = local.inspect_model(model)
            if candidates:
                choice = local.prioritize(model, candidates)
                advisor.update(status="selected", first=choice)
        except (ValueError, KeyError, TypeError, OSError, AttributeError, HTTPException, RecursionError) as exc:
            advisor.update(status="unavailable", error=type(exc).__name__)
            if type(exc) is ValueError:
                advisor["reason"] = str(exc)
    return advisor


def _verdict(observations: list[dict], advisor: dict) -> tuple[str, str]:
    """Fail on observed errors even when the remaining checks are incomplete."""
    observed = [row["metrics"] for row in observations if row["status"] == "observed"]
    states = {row["status"] for row in observations}
    partial = bool(states - {"observed", "not_applicable"}) or advisor["status"] == "unavailable"
    status = "partial" if partial else "complete"
    if not observed:
        status = "unavailable"
    blocked = any(row.get(key) for row in observed for key in ("errors", "syntax_error", "issues"))
    if blocked:
        return status, "failed"
    return status, "no_failures_observed" if status == "complete" else "unknown"


def audit(
    project: Path,
    scope: Path,
    tools: list[str],
    artifacts: bool,
    evidence: Path | None,
    model: str | None,
    *,
    include_checks: bool = False,
) -> dict:
    """Measure the requested scope and keep quality verdicts independent of model ranking."""
    project, scope = project.resolve(strict=True), scope.resolve(strict=True)
    if not project.is_dir() or not scope.is_relative_to(project):
        raise ValueError("Scope must be inside the project")
    if scope.is_file() and artifacts:
        raise ValueError("Artifact discovery requires a directory")
    catalog = {item.id: item for item in detect_semcod_tools(project)}
    observations = _observations(project, scope, catalog, tools, artifacts, evidence, include_checks)
    suggestions = [
        suggestion
        for row in observations
        if row["status"] == "observed"
        for suggestion in recommendations(row["tool"], row["metrics"])
    ]
    suggestions.sort(key=lambda row: row["category"] not in ("quality_gates", "validation"))
    advisor = _advise(model, suggestions)
    status, gate = _verdict(observations, advisor)
    return {
        "schema": "koru.semcod-scan/v1",
        "status": status,
        "gate": gate,
        "scope": str(scope.relative_to(project)),
        "inventory": {key: item.via for key, item in catalog.items()},
        "observations": observations,
        "suggestions": suggestions,
        "advisor": advisor,
    }
