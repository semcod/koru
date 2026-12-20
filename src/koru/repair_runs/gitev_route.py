"""Select local GitEv planning only. The controller owns admission and the bundle path."""

from __future__ import annotations

import ast
import re
from hashlib import sha256
from pathlib import Path
from typing import Any

_FILE = r"(?:[\w][\w-]*/)*[\w][\w-]*\.py"
_REQUEST = re.compile(
    rf"(?P<action>refactor|simplify|z?refaktoryzuj|uprość|uprosc|extract helper from|wydziel funkcję z)"
    r"(?: (?P<symbol>[a-z_]\w*) (?:w|in))?"
    rf" (?P<file>{_FILE})(?: without changing behavior| preserving behavior| bez zmiany zachowania)?[.]?",
    re.IGNORECASE,
)
_HEALTH = re.compile(
    rf"Refactor (?P<file>{_FILE}) to resolve (?P<reason>high cyclomatic complexity "
    r"\(CC=\d+\)|god-module hotspot|code duplication hotspot)"
)


def select_file(prompt: str) -> str | None:
    match = _REQUEST.fullmatch(prompt.strip())
    if match and match["file"].endswith(".py"):
        return match["file"]
    return None


def plan_refactor(prompt: str, root: Path, bundle: Path, *, tests: tuple[str, ...] = ()) -> dict[str, Any]:
    """Produce a private plan. No model invocation, checkout edit or completion claim."""
    target = select_file(prompt)
    if not target:
        raise ValueError("Expected one explicit Python refactoring request")
    match = _REQUEST.fullmatch(prompt.strip())
    assert match is not None
    extract = match["action"].lower() in {"extract helper from", "wydziel funkcję z"}
    return _plan(root, bundle, target, prompt.strip(), tests, extract, match["symbol"])


def _plan(
    root: Path,
    bundle: Path,
    target: str,
    goal: str,
    tests: tuple[str, ...],
    extract: bool = False,
    symbol: str | None = None,
) -> dict[str, Any]:
    try:
        from gitev.slm import plan
        from gitev.slm.plan import read
        from gitev.slm.slices import address, first_line, functions
    except ImportError as exc:
        raise RuntimeError("GitEv with slice planning is required") from exc
    if symbol:
        data = read(root, target)
        matches = [node for name, node in functions(ast.parse(data)) if name == symbol]
        if len(matches) != 1:
            raise ValueError("Expected one matching Python function")
        node = matches[0]
        target = address(target, sha256(data).hexdigest(), first_line(node), node.end_lineno)
    goal = goal.rstrip(".") + ". Preserve behavior, return types and public signatures."
    receipt = plan(root, bundle, [(target, goal)], tests=tests, extract=extract)
    if not receipt["jobs"]:
        raise ValueError("No eligible GitEv slices")
    return {**receipt, "tool": "gitev", "stage": "planned", "full_suite_required": True}


def plan_health_ticket(
    ticket: dict[str, Any], root: Path, bundle: Path, *, tests: tuple[str, ...] = ()
) -> dict[str, Any]:
    """Accept only the Willman health template after controller admission."""
    title = ticket.get("title")
    match = _HEALTH.fullmatch(title) if isinstance(title, str) else None
    execution = ticket.get("execution")
    if (
        not match
        or ticket.get("origin") != "health"
        or ticket.get("status") != "open"
        or ticket.get("files") != [match["file"]]
        or ticket.get("blocked_by")
        or ticket.get("executor") != {"kind": "llm", "mode": "automatic"}
        or not isinstance(execution, dict)
        or execution.get("state") != "ready"
    ):
        raise ValueError("Expected a ready Willman Python health ticket")
    expected = (
        f"Refactor `{match['file']}` to address {match['reason']} while preserving all "
        "public symbols, signatures, and existing unit tests."
    )
    if ticket.get("description") != expected:
        raise ValueError("Health task scope differs from the Willman template")
    return _plan(root, bundle, match["file"], expected, tests)
