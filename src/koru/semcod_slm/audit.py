"""Combine measurements and imported diagnostics before optional prioritization."""

from __future__ import annotations

from collections import Counter
from http.client import HTTPException
from pathlib import Path

from koru.semcod_tools import detect_semcod_tools

from . import DIRECT, collect, local
from .evidence import import_evidence as import_evidence
from .evidence import recommendations as recommendations


def _artifact_counts(scope: Path) -> Counter:
    """Keep the original source for pre-existing report findings."""
    from koru.scan_artifacts import scan_semcod_quality_artifacts

    return Counter(item.signal.split("_")[0] for item in scan_semcod_quality_artifacts(scope))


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
        for tool, n in _artifact_counts(scope).items():
            observe(tool, "artifact", {"status": "observed", "metrics": {"artifact_findings": n}})

    defaults = DIRECT if include_checks or not evidence else ()
    for tool in dict.fromkeys(tools or defaults):
        observe(tool, "cli", _direct(tool, catalog, scope, project, explicit=bool(tools)))
    return observations


def _direct(tool: str, catalog: dict, scope: Path, project: Path, *, explicit: bool) -> dict:
    """Return one report and flag unsupported scopes on explicit requests."""
    if tool not in DIRECT:
        raise ValueError("Unknown analyzer")
    result = collect.collect(tool, catalog[tool].command, scope, project)
    if explicit and result["status"] == "not_applicable":
        raise ValueError(f"{tool} cannot analyze the selected path")
    return result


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


def _failed(row: dict) -> bool:
    """A warning or queue backlog alone is not a failed gate."""
    return any(row.get(key) for key in ("errors", "syntax_error", "issues"))


def _verdict(observations: list[dict], advisor: dict) -> tuple[str, str]:
    """Fail on observed errors even when the remaining checks are incomplete."""
    observed = [row["metrics"] for row in observations if row["status"] == "observed"]
    states = {row["status"] for row in observations}
    partial = bool(states - {"observed", "not_applicable"}) or advisor["status"] == "unavailable"
    status = "partial" if partial else "complete"
    if not observed:
        status = "unavailable"
    if any(_failed(row) for row in observed):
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
