"""Build bounded Planfile proposals exclusively from fresh local measurements."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import replace
from pathlib import Path

from koru.scan_types import ScanResult, Suggestion

from . import DIRECT
from .audit import recommendations


def _safe_file(project: Path, scope: Path, name: str) -> str | None:
    """Restrict patch targets to regular, observed project files within the scan."""
    if not re.fullmatch(r"[\w./ -]{1,256}", name) or name.startswith(("-", "/")):
        return None
    path = project / name
    if not path.is_relative_to(scope) or not path.is_file() or path.resolve() != path:
        return None
    if any(part.startswith(".") or part == ".." for part in Path(name).parts):
        return None
    return name


def _files(project: Path, scope: Path, metrics: dict) -> tuple[str, ...]:
    """Keep up to three distinct, verified examples per ticket."""
    names = (
        [str(scope.relative_to(project))] if scope.is_file() else [row["file"] for row in metrics.get("locations", [])]
    )
    return tuple(dict.fromkeys(n for n in names if _safe_file(project, scope, n)))[:3]


def proposals(project: Path, report: dict) -> list[Suggestion]:
    """Keep priority, scope and identity separate from changing values and model text."""
    scope = (project / report["scope"]).resolve(strict=True)
    if not scope.is_relative_to(project):
        raise ValueError("Invalid ticket scope")
    index = report["advisor"].get("first")
    selected = report["suggestions"][index] if index is not None else None
    planned = []
    for row in report["observations"]:
        if (row["source"], row["status"]) != ("cli", "observed") or row["tool"] not in DIRECT:
            continue
        tool = row["tool"]
        metrics = row["metrics"]
        files = _files(project, scope, metrics)
        for idea in recommendations(tool, metrics):
            category = idea["category"]
            identity = (tool, category, report["scope"])
            key = hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:16]
            priority = "high" if any(metrics.get(k) for k in ("errors", "issues", "syntax_error")) else "normal"
            label = f"{tool} {category} [{report['scope']}]"
            context = {"tool": tool, "category": category, "scope": report["scope"], "counters": idea["counters"]}
            task = Suggestion(
                signal=f"semcod_{key}",
                title=label,
                description=f"{idea['title']}. Scope: {report['scope']}. "
                f"Measured by {tool}: {json.dumps(idea['counters'], sort_keys=True)}. "
                "Confirm the finding, add a focused regression test and repeat the same check.",
                labels=("semcod", tool, category, "scan"),
                priority=priority,
                files=files,
                source_context={"semcod": context},
            )
            planned.append((priority != "high", idea != selected, task))
    return [task for _, _, task in sorted(planned, key=lambda item: item[:2])]


def _validate_write(project: Path, scope: str) -> None:
    """Do not redirect Planfile edits through checkout symlinks."""
    store = project / ".planfile"
    for path in (store, store / "config.yaml", store / "sprints", store / "sprints/current.yaml", store / ".koru"):
        if path.is_symlink():
            raise ValueError("Planfile write paths must be local to the project")
    if any(not c.isprintable() for c in scope):
        raise ValueError("Expected a printable scope")


def plan(project: Path, report: dict, apply: bool, limit: int | None) -> ScanResult:
    """Honor the normal fleet admission, creation and duplicate handling in Koru."""
    from koru.scan import _apply_scan_suggestions, scan_admission

    items = proposals(project, report)[:limit]
    if not apply or not items:
        return ScanResult(suggestions=items)
    if report["status"] != "complete":
        return ScanResult(suggestions=items, skipped=[item.title for item in items])
    admission = scan_admission(project)
    if admission is not None and not admission["admit_new"]:
        return ScanResult(suggestions=items, skipped=[item.title for item in items], fleet_admission=admission)
    _validate_write(project, report["scope"])
    chosen = items[:1] if admission is not None else items
    result = _apply_scan_suggestions(project, chosen, source="koru-scan", runner=None)
    return replace(
        result,
        suggestions=items,
        fleet_admission=admission,
        skipped=[*result.skipped, *(task.title for task in items[len(chosen) :])],
    )
