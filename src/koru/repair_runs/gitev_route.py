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


_IMPACT_RADAR_SUFFIX = re.compile(
    r"\n\n\*\*Ticket impact radar \(advisory\)\*\*\n\n"
    r"- Complexity: `(?:XS|S|M|L|XL)`\n"
    r"- Score: `\d{1,3}/100`\n"
    r"- Estimated effort: `\d+ min`\n"
    r"- Split recommended: `(?:yes|no)`\n\n"
    r"This estimate does not grant execution, review or merge authority\.\Z"
)


def health_target(ticket: dict[str, Any]) -> str:
    """Validate the Willman template without importing GitEv or touching the project."""
    title = ticket.get("title")
    match = _HEALTH.fullmatch(title) if isinstance(title, str) else None
    execution = ticket.get("execution")
    executor = ticket.get("executor")
    executor_ok = (
        isinstance(executor, dict)
        and executor.get("kind") == "llm"
        and executor.get("mode") == "automatic"
        and set(executor) <= {"kind", "mode", "handler"}
        and executor.get("handler") is None
    )
    if (
        not match
        or ticket.get("name", title) != title
        or ticket.get("origin") != "health"
        or ticket.get("status") != "open"
        or ticket.get("files") != [match["file"]]
        or ticket.get("blocked_by")
        or not executor_ok
        or not isinstance(execution, dict)
        or execution.get("state") != "ready"
    ):
        raise ValueError("Expected a ready Willman Python health ticket")
    expected = (
        f"Refactor `{match['file']}` to address {match['reason']} while preserving all "
        "public symbols, signatures, and existing unit tests."
    )
    raw_desc = ticket.get("description")
    if not isinstance(raw_desc, str) or not raw_desc.startswith(expected):
        raise ValueError("Health task scope differs from the Willman template")
    suffix = raw_desc[len(expected):]
    if suffix and _IMPACT_RADAR_SUFFIX.fullmatch(suffix) is None:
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
    goal = ticket["description"].split("\n\n**Ticket impact radar (advisory)**", 1)[0]
    if behavior_retry:
        # Keep raw lessons, test values and diagnostic text out of the verified prompt.
        goal += " Check exact boolean types, boundary values, exceptions and side effects."
    return _plan(root, bundle, target, goal, tests, symbol=symbol)

GITEV_HEALTH_CONTRACT_SCHEMA = "planfile.health-refactor-contract/v1"
_NON_REFACTOR_KEYWORDS = frozenset({
    "deploy", "deployment", "release", "docs", "documentation",
    "bug", "bugfix", "fix", "incident", "feature", "hotfix", "migration",
})


def _is_safe_relative_path(value: object) -> str | None:
    """Return stripped relative path if safe inside repository root, else None."""
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    if not cleaned or cleaned.startswith("/") or "\\" in cleaned:
        return None
    path = Path(cleaned)
    if ".." in path.parts:
        return None
    return cleaned


def _normalize_sha256(value: object) -> str | None:
    """Normalize optional sha256: prefix and validate 64 lower-hex chars."""
    if not isinstance(value, str):
        return None
    raw = value.strip().lower()
    if raw.startswith("sha256:"):
        raw = raw[7:]
    if len(raw) == 64 and all(ch in "0123456789abcdef" for ch in raw):
        return raw
    return None


def _has_non_refactor_intent(ticket: dict[str, Any]) -> bool:
    """Detect explicit non-refactor ticket intents (deploy, fix, docs, feature)."""
    kind = str(ticket.get("kind") or "").strip().lower()
    if kind and kind in _NON_REFACTOR_KEYWORDS:
        return True
    labels = {str(label).strip().lower() for label in (ticket.get("labels") or []) if label}
    if labels & _NON_REFACTOR_KEYWORDS:
        return True
    if ticket.get("origin") != "health":
        title = str(ticket.get("title") or ticket.get("name") or "").lower()
        words = set(re.findall(r"[a-z]+", title))
        if words & _NON_REFACTOR_KEYWORDS:
            return True
    return False


def is_gitev_queue_request(ticket: dict[str, Any]) -> bool:
    """Return True when the Planfile ticket explicitly sets provider=gitev."""
    inputs = ticket.get("inputs")
    if not isinstance(inputs, dict):
        return False
    return str(inputs.get("provider") or "").strip().lower() == "gitev"


def admit_gitev_queue_ticket(
    ticket: dict[str, Any],
    project: Path | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    """Fail-closed admission gate for dedicated GitEv health-refactoring queue tickets."""
    if not is_gitev_queue_request(ticket):
        return False, "gitev_provider_not_requested", None
    inputs = ticket.get("inputs")
    if not isinstance(inputs, dict):
        return False, "gitev_contract_incomplete", None
    origin = ticket.get("origin")
    if _has_non_refactor_intent(ticket) or (origin is not None and origin != "health"):
        return False, "gitev_non_refactor_task_refused", None
    raw_contract = inputs.get("health_refactor")
    if origin != "health" or not isinstance(raw_contract, dict):
        return False, "gitev_legacy_sdk_incompatible", None

    if raw_contract.get("schema", GITEV_HEALTH_CONTRACT_SCHEMA) != GITEV_HEALTH_CONTRACT_SCHEMA:
        return False, "gitev_contract_schema_invalid", None
    if raw_contract.get("origin") != "health":
        return False, "gitev_non_refactor_task_refused", None

    target_file = _is_safe_relative_path(raw_contract.get("target_file"))
    if not target_file or not target_file.endswith(".py"):
        return False, "gitev_unsafe_target_path", None
    t_path = Path(target_file)
    if {"test", "tests"} & set(t_path.parts) or t_path.name.startswith("test_") or t_path.name.endswith("_test.py"):
        return False, "gitev_non_refactor_task_refused", None
    if ticket.get("files") != [target_file]:
        return False, "gitev_target_scope_mismatch", None

    snapshot_sha256 = _normalize_sha256(raw_contract.get("snapshot_sha256"))
    if snapshot_sha256 is None:
        return False, "gitev_snapshot_missing", None

    raw_tests = raw_contract.get("allowed_tests")
    if not isinstance(raw_tests, list) or not raw_tests:
        return False, "gitev_explicit_tests_required", None
    allowed_tests: list[str] = []
    for entry in raw_tests:
        rel = _is_safe_relative_path(entry)
        if not rel:
            return False, "gitev_unsafe_test_path", None
        allowed_tests.append(rel)

    top_tests = inputs.get("allowed_tests")
    if top_tests is not None:
        if not isinstance(top_tests, list) or top_tests != allowed_tests:
            return False, "gitev_allowed_tests_mismatch", None

    symbol = raw_contract.get("symbol")
    if symbol is not None and (not isinstance(symbol, str) or not symbol.isidentifier()):
        return False, "gitev_invalid_symbol", None

    try:
        validated_target = health_target(ticket)
    except ValueError:
        return False, "gitev_template_not_admitted", None
    if validated_target != target_file:
        return False, "gitev_target_scope_mismatch", None

    if project is not None:
        root_resolved = project.resolve()
        candidate = project / target_file
        if candidate.is_symlink():
            return False, "gitev_unsafe_target_path", None
        for parent in candidate.parents:
            if parent == project:
                break
            if parent.is_symlink():
                return False, "gitev_unsafe_target_path", None
        try:
            resolved = candidate.resolve()
            resolved.relative_to(root_resolved)
        except (OSError, ValueError):
            return False, "gitev_unsafe_target_path", None
        if not resolved.is_file():
            return False, "gitev_target_missing", None
        actual_sha256 = sha256(resolved.read_bytes()).hexdigest()
        if actual_sha256 != snapshot_sha256:
            return False, "gitev_snapshot_mismatch", None

    return True, "admitted", {
        "target_file": target_file,
        "symbol": symbol,
        "snapshot_sha256": snapshot_sha256,
        "allowed_tests": allowed_tests,
    }


def plan_admitted_health_ticket(
    ticket: dict[str, Any],
    root: Path,
    bundle: Path,
    *,
    behavior_retry: bool = False,
) -> dict[str, Any]:
    """Fail-closed planner entrypoint that refuses interrupted bundles and unadmitted tickets."""
    ok, reason, contract = admit_gitev_queue_ticket(ticket, root)
    if not ok or contract is None:
        raise ValueError(f"[{reason}] GitEv ticket not admitted")
    if bundle.exists() or bundle.is_symlink():
        raise ValueError(
            "[gitev_plan_bundle_interrupted] Refusing to resume or overwrite an existing GitEv plan bundle"
        )
    return plan_health_ticket(
        ticket,
        root,
        bundle,
        tests=tuple(contract["allowed_tests"]),
        symbol=contract["symbol"],
        behavior_retry=behavior_retry,
    )
