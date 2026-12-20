"""Select local GitEv planning only. The controller owns admission and the bundle path."""

from __future__ import annotations

import ast
import re
from hashlib import sha256
from pathlib import Path
from typing import Any

_FILE = r"(?:[\w][\w-]*/)*[\w][\w-]*\.py"
_REQUEST = re.compile(
    r"(?:(?:please|proszę) )?"
    r"(?P<action>refactor|simplify|z?refaktoryzuj|refaktoryzacja|uprość|uprosc|uprościć|"
    r"zmniejsz złożoność|extract helper from|wydziel funkcję z)"
    r"(?: (?:the function |funkcję |funkcji |kod funkcji )?(?P<symbol>[a-z_]\w*) (?:w(?: pliku)?|in))?"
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


def health_target(ticket: dict[str, Any]) -> str:
    """Validate the Willman template without importing GitEv or touching the project."""
    title = ticket.get("title")
    match = _HEALTH.fullmatch(title) if isinstance(title, str) else None
    execution = ticket.get("execution")
    if (
        not match
        or ticket.get("name", title) != title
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
    path = Path(match["file"])
    if {"test", "tests"} & set(path.parts) or path.name.startswith("test_") or path.name.endswith("_test.py"):
        raise ValueError("Health tickets must target implementation code")
    return match["file"]


def plan_health_ticket(
    ticket: dict[str, Any],
    root: Path,
    bundle: Path,
    *,
    tests: tuple[str, ...] = (),
    symbol: str | None = None,
    behavior_retry: bool = False,
) -> dict[str, Any]:
    """Plan a validated task. Only the controller may narrow the target or request retry guidance."""
    target = health_target(ticket)
    if symbol is not None and (not isinstance(symbol, str) or not symbol.isidentifier()):
        raise ValueError("Expected one top-level function name")
    goal = ticket["description"]
    if behavior_retry:
        # Keep raw lessons, test values and diagnostic text out of the verified prompt.
        goal += " Check exact boolean types, boundary values, exceptions and side effects."
    return _plan(root, bundle, target, goal, tests, symbol=symbol)
