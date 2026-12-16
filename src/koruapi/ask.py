"""Offline descriptions from the shared Semcod catalog. No invocation or grants."""

from __future__ import annotations

import json

from .semcod_execute import _normalized, resolve
from .semcod_protocol import ROLES, contracts, definition


def _library():
    try:
        from apifit import ask
    except ModuleNotFoundError as exc:
        if exc.name != "apifit":
            raise
        return None
    return ask


def preview(prompt: str) -> dict:
    """Preview exactly one description. Never interpret a shell string."""
    if not isinstance(prompt, str) or not prompt.isprintable():
        raise ValueError("Expected one printable query")
    text = _normalized(prompt)
    ask = _library()
    if ask is None:
        name, args, _ = resolve({"query": text})
        if args != {"action": "describe"}:
            raise ValueError("Only descriptions are supported")
    else:
        candidate = ask(text, contracts())
        if not isinstance(candidate, dict) or candidate.get("schema") != "apifit/ask/v1":
            raise ValueError("Invalid ApiFit preview")
        operation = candidate.get("operation")
        if not isinstance(operation, str) or not operation.startswith("semcod."):
            raise ValueError("Unknown operation")
        name = operation.removeprefix("semcod.")
    if name not in ROLES or text.split()[-1:] != [name]:
        raise ValueError("Unknown or conflicting tool")
    operation = f"semcod.{name}"
    body = json.dumps({"action": "describe"}, separators=(",", ":"))
    argv = ["koru", "api", "invoke", operation, "--body", body]
    if ask is not None and (candidate.get("executed") is not False or candidate.get("argv") != argv):
        raise ValueError("Conflicting ApiFit command")
    return {
        "schema": "koru.api.ask/v1",
        "source": "apifit" if ask is not None else "native",
        "operation": operation,
        "description": definition(name)["description"],
        "argv": argv,
        "executed": False,
    }
