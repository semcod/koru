"""Bindings for the existing Koru integrations, HTTP server and MCP stdio loop."""

from __future__ import annotations

import json
import os
from functools import partial
from pathlib import Path

from .semcod_execute import dispatch
from .semcod_protocol import ROLES, contracts, definition


def specs(spec):
    """Build the CLI / HTTP inventory from the same IDs as MCP."""
    for name, role in ROLES.items():
        yield spec(
            id=f"semcod.{name}",
            title=name,
            description=role,
            transport="koru",
            methods=("run",),
            mcp_tool=definition(name)["name"],
            tags=("semcod", "quality"),
            cli_equivalent=f"koru api invoke semcod.{name}",
        )
    yield spec(
        id="semcod",
        title="Semcod",
        description="Inspect schemas or submit a DSL, URI or NL query.",
        transport="koru",
        methods=("schema", "run"),
        mcp_tool="koru_semcod",
        tags=("semcod",),
    )


def invoke_semcod(name: str | None, project: Path, method: str, body: dict) -> dict:
    """Bind the selected tool rather than trusting client-supplied selectors."""
    if not name and method == "schema" and body == {}:
        return contracts()
    if method != "run":
        return dispatch(project, {})
    request = {"entity": name, "operation": "query", "arguments": body} if name else body
    return dispatch(project, request)


HANDLERS = {f"semcod.{name}": partial(invoke_semcod, name) for name in ROLES}
HANDLERS["semcod"] = partial(invoke_semcod, None)
TOOLS = [definition(name) for name in ROLES] + [
    {
        "name": "koru_semcod",
        "description": "Describe a Semcod tool or run a supported check using Polish or English.",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string", "minLength": 1, "maxLength": 256}},
            "required": ["query"],
            "additionalProperties": False,
        },
    }
]


def _mcp(name: str | None, args: dict) -> dict:
    root = Path(os.environ.get("KORU_PROJECT_ROOT") or Path.cwd())
    if not name and (not isinstance(args, dict) or set(args) != {"query"}):
        return dispatch(root, {})
    return invoke_semcod(name, root, "run", args)


MCP = {definition(name)["name"]: partial(_mcp, name) for name in ROLES}
MCP["koru_semcod"] = partial(_mcp, None)


def wrap_call(original):
    """Surface nested failures to MCP clients without changing legacy tools."""

    def call(params):
        name = params.get("name")
        if not isinstance(name, str) or name not in MCP:
            return original(params)
        result = MCP[name](params.get("arguments", {}))
        return {
            "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
            "isError": not result["success"],
        }

    return call


def http(project: Path, route: str, body: dict) -> tuple[int, dict]:
    """Route only the declared typed and natural-language shapes."""
    query = route == "/api/v1/query"
    if query != ("query" in body):
        body = {}
    result = dispatch(project, body)
    return (400 if result["status"] == "VALIDATION_ERROR" else 200), result
