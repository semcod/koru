"""One Semcod catalog for MCP, API, DSL and Polish/English discovery.

Koru owns this adapter. A valid tool definition alone is never evidence that
the underlying program ran. Only the closed set of local checks can be run.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from hashlib import sha256

from koru.semcod_slm import DIRECT
from koru.semcod_tools import _TOOLS

ROLES = {name: role for name, role, *_ in _TOOLS}
ROUTES = {f"proc://semcod/{name}": name for name in ROLES}
VERSION = "1.0.0"


def _object(**fields: dict) -> dict:
    return {"type": "object", "properties": fields, "additionalProperties": False}


def arguments(name: str) -> dict:
    """Describe only the modes this adapter can actually handle."""
    count = {"type": "integer", "minimum": 0, "maximum": 1_000_000_000}
    evidence = {**_object(checks={**count, "minimum": 1}, issues=count), "required": ["checks", "issues"]}
    fields = {
        "action": {"type": "string", "enum": ["describe", "evidence"], "default": "describe"},
        "evidence": evidence,
        "prioritize": {"type": "boolean"},
    }
    if name in DIRECT:
        fields["action"]["enum"].append("check")
        fields["path"] = {"type": "string", "minLength": 1, "maxLength": 512}
    choices = [
        _object(action={"const": "describe"}),
        {
            **_object(action={"const": "evidence"}, evidence=evidence, prioritize=fields["prioritize"]),
            "required": ["action", "evidence"],
        },
    ]
    if name in DIRECT:
        choices.append(
            {
                **_object(action={"const": "check"}, path=fields["path"], prioritize=fields["prioritize"]),
                "required": ["action"],
            }
        )
    return {**_object(**fields), "oneOf": choices}


def phrases(name: str) -> dict:
    """Associate exact intents with actions. No substring matching or shell expansion."""
    actions = {"describe": {"pl": [f"opisz {name}", f"pokaż {name}"], "en": [f"describe {name}", f"show {name}"]}}
    if name in DIRECT:
        actions["check"] = {"pl": [f"sprawdź {name}"], "en": [f"check {name}"]}
    return actions


def definition(name: str) -> dict:
    """Name one operation consistently on every surface."""
    modes = "Describe or summarize supplied counts."
    if name in DIRECT:
        modes += " Use action=check to run the local analyzer."
    return {
        "name": f"koru_semcod_{name}",
        "description": f"{name} ({ROLES[name]}). {modes}",
        "inputSchema": arguments(name),
    }


def endpoint(name: str) -> dict:
    """Derive transport bindings for the shared NL-API registry."""
    tool = definition(name)
    return {
        "id": f"semcod.{name}",
        "title": name,
        "service": "koru",
        "protocol": "mcp",
        "readOnly": True,
        "description": tool["description"],
        "mcp": tool,
        "uri": {"uri": f"proc://semcod/{name}", "sensitivity": "internal", "ephemeral": True},
        "rest": {"method": "POST", "path": "/api/v1/dsl", "contentType": "application/json"},
        "cli": {"binary": "koru", "commandTemplate": f"koru api invoke semcod.{name}"},
        "parameters": [
            {
                "name": key,
                "type": field["type"],
                "location": "body",
                "required": False,
                **({"enum": field["enum"]} if "enum" in field else {}),
            }
            for key, field in tool["inputSchema"]["properties"].items()
        ],
        "nlIntents": [
            {"lang": lang, "phrases": words} for group in phrases(name).values() for lang, words in group.items()
        ],
    }


def contracts() -> dict:
    """Return a short-lived schema snapshot. It confers no Dockuri execution rights."""
    from .mcp_server_runtime import SERVER_NAME, SERVER_VERSION

    endpoints = [endpoint(name) for name in ROLES]
    revision = sha256(json.dumps(endpoints, sort_keys=True).encode()).hexdigest()
    expiry = datetime.now(UTC) + timedelta(minutes=5)
    operations = [
        {
            "id": row["mcp"]["name"],
            "uri": row["uri"]["uri"],
            "owner": "semcod/koru",
            "description": row["description"],
            "effect": "read",
            "available": False,
            "unavailableReason": "Koru local adapter only. Requires separate Dockuri enrollment.",
            "deploymentRevision": revision,
            "inputSchema": row["mcp"]["inputSchema"],
            "outputSchema": {"type": "object"},
        }
        for row in endpoints
    ]
    return {
        "api": {
            "schema": "wellmanifest.api-registry/v1",
            "version": VERSION,
            "services": [{"id": "koru", "name": "Koru", "protocol": "mcp"}],
            "endpoints": endpoints,
        },
        "mcp": {"serverName": SERVER_NAME, "version": SERVER_VERSION, "tools": [row["mcp"] for row in endpoints]},
        "rest": {
            "endpoints": {
                key: {"method": "GET" if key == "schema" else "POST", "path": f"/api/v1/{key}"}
                for key in ("schema", "query", "dsl")
            }
        },
        "registry": {
            "schema": "wellmanifest.mcp/registry/v1",
            "revision": revision,
            "expiresAt": expiry.isoformat(),
            "operations": operations,
        },
    }


def openapi_paths() -> dict:
    """Expose the actual request envelope at each Semcod endpoint."""
    paths = {}
    examples = {"query": {"query": "describe regix"}, "dsl": {"entity": "regix", "operation": "query", "arguments": {}}}
    for key, route in contracts()["rest"]["endpoints"].items():
        operation = {
            "operationId": f"semcod_{key}",
            "responses": {"200": {"description": "Semcod contract or DSL result"}},
        }
        if key in examples:
            operation["requestBody"] = {
                "required": True,
                "content": {"application/json": {"schema": {"type": "object"}, "example": examples[key]}},
            }
            operation["responses"]["400"] = {"description": "Invalid Semcod request"}
        paths[route["path"]] = {route["method"].lower(): operation}
    return paths
