"""Constrained Semcod calls with evidence and DSL results on every transport."""

from __future__ import annotations

import os
import time
import unicodedata
from pathlib import Path
from uuid import uuid4

from koru.semcod_slm import DIRECT
from koru.semcod_slm.audit import _advise, audit, recommendations
from koru.semcod_slm.collect import number
from koru.semcod_tools import detect_semcod_tools

from .semcod_protocol import ROLES, ROUTES, definition, phrases


def _normalized(text: str) -> str:
    """Match complete requests in either language without accent sensitivity."""
    if not isinstance(text, str) or not 1 <= len(text) <= 256:
        raise ValueError("Expected a bounded query")
    plain = unicodedata.normalize("NFD", text.casefold().replace("ł", "l"))
    return " ".join("".join(c for c in plain if not unicodedata.combining(c)).split()).rstrip(".?")


_INTENTS = {
    _normalized(text): (name, action)
    for name in ROLES
    for action, langs in phrases(name).items()
    for words in langs.values()
    for text in words
}


def resolve(body: dict) -> tuple[str, dict, str]:
    """Accept an exact bilingual query, canonical command or known process URI."""
    if not isinstance(body, dict):
        raise ValueError("Expected an object")
    if set(body) == {"query"}:
        match = _INTENTS.get(_normalized(body["query"]))
        if match:
            name, action = match
            return name, {"action": action}, "nl_fast_path"
        raise ValueError("Unknown request. Use 'describe TOOL' or 'check TOOL'.")
    if "uri" in body and set(body) <= {"uri", "payload"}:
        name = ROUTES.get(body["uri"])
        args = body.get("payload", {})
    elif body.get("operation") == "query" and set(body) <= {"entity", "operation", "arguments"}:
        name = body.get("entity")
        args = body.get("arguments", {})
    else:
        raise ValueError("Expected one Semcod request")
    if name not in ROLES or not isinstance(args, dict):
        raise ValueError("Unknown Semcod tool or invalid arguments")
    return name, args, "direct_dsl"


def _model(args: dict) -> str | None:
    """Only the host can select a local model. Model access requires explicit opt-in."""
    enabled = args.get("prioritize", False)
    if type(enabled) is not bool:
        raise ValueError("Expected boolean prioritize")
    if not enabled:
        return None
    model = os.environ.get("KORU_SEMCOD_SLM")
    if not model:
        raise ValueError("No host model configured")
    return model


def _import(name: str, values: dict, model: str | None) -> dict:
    """Summarize declared counts without implying a fresh run."""
    if not isinstance(values, dict) or set(values) != {"checks", "issues"}:
        raise ValueError("Expected checks and issues")
    metrics = {key: number(v) for key, v in values.items()}
    if not metrics["checks"]:
        raise ValueError("Empty evidence")
    ideas = recommendations(name, metrics)
    return {
        "source": "reported",
        "executed": False,
        "metrics": metrics,
        "suggestions": ideas,
        "advisor": _advise(model, ideas),
        "gate": "failed" if metrics["issues"] else "no_failures_observed",
    }


def _check(project: Path, name: str, args: dict) -> dict:
    """Use a project-relative scope. Tools, arguments and binaries remain host-owned."""
    raw = args.get("path", ".")
    if not isinstance(raw, str) or not 1 <= len(raw) <= 512 or Path(raw).is_absolute() or ".." in Path(raw).parts:
        raise ValueError("Expected a project-relative path")
    scope = (project / raw).resolve(strict=True)
    if not scope.is_relative_to(project):
        raise ValueError("Scope is outside the project")
    report = audit(project, scope, [name], False, None, _model(args))
    observed = report["observations"][0]
    return {
        "source": "cli",
        "executed": observed["status"] == "observed",
        "observation": observed,
        "suggestions": report["suggestions"],
        "advisor": report["advisor"],
        "gate": report["gate"],
    }


def measure(project: Path, name: str, args: dict) -> dict:
    """Reject extra fields and requests for unsupported tools before dispatch."""
    action = args.get("action", "describe")
    if action == "describe" and set(args) <= {"action"}:
        item = next(tool for tool in detect_semcod_tools(project) if tool.id == name)
        return {"source": "inventory", "executed": False, "via": item.via, "tool": definition(name)}
    if action == "evidence" and set(args) <= {"action", "evidence", "prioritize"}:
        return _import(name, args.get("evidence"), _model(args))
    if action == "check" and name in DIRECT and set(args) <= {"action", "path", "prioritize"}:
        return _check(project, name, args)
    raise ValueError("Unsupported operation or unexpected fields")


def dispatch(project: Path, body: dict) -> dict:
    """Create the same DSL result for a direct, MCP, REST or CLI call."""
    start = time.monotonic()
    trace = uuid4().hex
    meta = {"traceId": trace, "sourceLayer": "direct_dsl"}
    try:
        name, args, meta["sourceLayer"] = resolve(body)
        uri = f"proc://semcod/{name}"
        meta["canonicalDsl"] = uri
        result = measure(project.resolve(strict=True), name, args)
        failed = result.get("gate") in ("failed", "unknown") or result.get("advisor", {}).get("status") == "unavailable"
        status = "EXECUTION_ERROR" if failed else "OK"
        errors = [{"code": "CHECK_FAILED", "message": "Review the returned gate and coverage"}] if failed else []
        gateway = {
            "schema": "wellmanifest.mcp-process-gateway/v1",
            "mcp_method": "tools/call",
            "tool_name": definition(name)["name"],
            "process_uri": uri,
            "arguments": args,
            "receipt": {
                "urn": f"urn:koru:semcod:{trace}",
                "status": "failed" if failed else "succeeded",
                "summary": result["source"],
            },
        }
        data = {"tool": name, "result": result, "gateway": gateway}
    except (ValueError, TypeError, KeyError, OSError, RuntimeError, StopIteration):
        status, data = "VALIDATION_ERROR", None
        errors = [{"code": "INVALID_REQUEST", "message": "Check the registered tool, action, scope and host settings"}]
    meta["executionTimeMs"] = round(1000 * (time.monotonic() - start), 3)
    return {"success": status == "OK", "status": status, "errors": errors, "data": data, "meta": meta}
