"""Contract parity, request confinement and real stdio/HTTP transports."""

from __future__ import annotations

import http.client
import json
import os
import subprocess
import sys
import threading
from http.server import ThreadingHTTPServer

import jsonschema
import pytest

from koru.semcod_slm import DIRECT
from koruapi.invoke import invoke_integration
from koruapi.mcp_server import TOOL_DISPATCH, TOOLS, handle_message
from koruapi.semcod_execute import dispatch
from koruapi.semcod_protocol import ROLES, contracts, definition
from koruapi.server import KoruAPIHandler


def mcp(tool, arguments):
    return handle_message(
        {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": tool, "arguments": arguments}}
    )["result"]


def test_catalog_is_unique_and_not_a_deployment_grant(tmp_path):
    document = invoke_integration("semcod", project=tmp_path, method="schema")
    registry = document["registry"]
    ops = registry["operations"]
    assert len(ops) == len(ROLES) == len({row["uri"] for row in ops}) == len({row["id"] for row in ops})
    assert all(not row["available"] and row["unavailableReason"] for row in ops)
    assert document["api"]["endpoints"][0]["mcp"] == document["mcp"]["tools"][0]
    assert registry["revision"] == contracts()["registry"]["revision"]
    assert [row["name"] for row in TOOLS].count("koru_semcod") == 1


@pytest.mark.parametrize("name", list(ROLES))
def test_every_tool_has_a_shared_live_adapter(name, tmp_path, monkeypatch):
    monkeypatch.setenv("KORU_PROJECT_ROOT", str(tmp_path))
    tool = definition(name)
    assert tool in TOOLS and tool["name"] in TOOL_DISPATCH
    assert ("check" in tool["inputSchema"]["properties"]["action"]["enum"]) == (name in DIRECT)
    reply = mcp(tool["name"], {})
    assert not reply["isError"]
    reference = json.loads(reply["content"][0]["text"])
    assert reference["success"] and reference["data"]["tool"] == name
    uri = f"proc://semcod/{name}"
    variants = [
        invoke_integration("semcod." + name, project=tmp_path),
        dispatch(tmp_path, {"uri": uri}),
        dispatch(tmp_path, {"entity": name, "operation": "query"}),
        dispatch(tmp_path, {"query": f"POKAŻ {name}."}),
        dispatch(tmp_path, {"query": f"describe {name}"}),
    ]
    for result in variants:
        assert result["meta"]["canonicalDsl"] == uri
        assert result["data"]["result"] == reference["data"]["result"]
        assert result["data"]["gateway"]["receipt"]["status"] == "succeeded"
    counts = {"action": "evidence", "evidence": {"checks": 4, "issues": 1}}
    response = mcp(tool["name"], counts)
    assert response["isError"]
    result = json.loads(response["content"][0]["text"])
    assert not result["success"] and not result["data"]["result"]["executed"]
    assert result["data"]["gateway"]["receipt"]["status"] == "failed"


@pytest.mark.parametrize(
    "request_body",
    [
        {"query": "deploy tagi"},
        {"query": "opisz testql i uruchom redeploy"},
        {"query": "check redeploy"},
        {"uri": "proc://semcod/unknown"},
        {"uri": "proc://semcod/regix?path=/etc"},
        {"uri": "proc://semcod/regix", "query": "describe testql"},
        {"entity": "regix", "operation": "delete"},
        {"entity": [], "operation": "query"},
        {"uri": "proc://semcod/regix", "payload": {"path": "../outside", "action": "check"}},
        {"uri": "proc://semcod/regix", "payload": {"action": "evidence", "evidence": {"checks": True, "issues": 0}}},
        {"uri": "proc://semcod/regix", "payload": {"action": "check", "model": "cloud"}},
    ],
)
def test_bad_calls_never_execute(tmp_path, monkeypatch, request_body):
    monkeypatch.setattr("koruapi.semcod_execute.audit", lambda *a: pytest.fail("unexpected analyzer"))
    assert dispatch(tmp_path, request_body)["status"] == "VALIDATION_ERROR"


def test_scope_and_mcp_failure_are_preserved(tmp_path, monkeypatch):
    monkeypatch.setenv("KORU_PROJECT_ROOT", str(tmp_path))
    (tmp_path / "escape").symlink_to(tmp_path.parent, target_is_directory=True)
    for args in ({"action": "check", "path": "escape"}, {"project_root": "/"}, [], {"action": "check", "path": "/"}):
        assert mcp("koru_semcod_regix", args)["isError"]
    assert mcp("koru_semcod_redeploy", {"action": "check"})["isError"]
    assert mcp("koru_semcod", {"query": "check nonexistent"})["isError"]


def test_real_cli_and_stdio(tmp_path):
    commands = [
        {"id": 1, "jsonrpc": "2.0", "method": "tools/list"},
        {
            "id": 2,
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {"name": "koru_semcod", "arguments": {"query": "show regix"}},
        },
    ]
    run = subprocess.run(
        [sys.executable, "-m", "koru.cli", "mcp-serve", "--project", str(tmp_path)],
        input="".join(json.dumps(row) + "\n" for row in commands),
        capture_output=True,
        timeout=30,
        text=True,
        check=True,
        env={**os.environ, "KORU_PROJECT_ROOT": str(tmp_path)},
    )
    first, second = [json.loads(line)["result"] for line in run.stdout.splitlines()]
    assert definition("regix") in first["tools"]
    assert json.loads(second["content"][0]["text"])["data"]["tool"] == "regix"


def test_real_http_and_local_check(tmp_path, monkeypatch):
    binary = tmp_path / "testql"
    binary.write_text("#!/bin/sh\necho 'Test Patterns Found: 7'\n")
    binary.chmod(0o700)
    monkeypatch.setenv("PATH", str(tmp_path))

    class Handler(KoruAPIHandler):
        project = tmp_path

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    def call(path, payload=None):
        client = http.client.HTTPConnection(*server.server_address, timeout=8)
        try:
            client.request(
                "GET" if payload is None else "POST",
                "/api/v1/" + path,
                None if payload is None else json.dumps(payload),
            )
            response = client.getresponse()
            return response.status, json.loads(response.read())
        finally:
            client.close()

    try:
        assert {"/api/v1/schema", "/api/v1/query", "/api/v1/dsl"} <= set(call("openapi.json")[1]["paths"])
        assert call("schema")[1]["api"]["schema"] == "wellmanifest.api-registry/v1"
        for query in ("sprawdź testql", "check testql"):
            status, result = call("query", {"query": query})
            assert status == 200 and result["success"]
            assert result["data"]["result"]["observation"]["metrics"] == {"test_patterns": 7}
        assert call("dsl", {"uri": "proc://semcod/testql"})[1]["success"]
        assert call("query", {"uri": "proc://semcod/testql"})[0] == 400
        assert call("invoke", {"integration_id": "semcod.testql", "project": str(tmp_path.parent)})[0] == 400
        assert not call("invoke", {"integration_id": "semcod.redeploy", "body": {"action": "check"}})[1]["ok"]
    finally:
        server.shutdown()
        thread.join(timeout=3)
        server.server_close()


def test_schema_matches_action_boundaries():
    for name in ROLES:
        check = jsonschema.Draft202012Validator(definition(name)["inputSchema"])
        assert check.is_valid({})
        assert check.is_valid({"action": "evidence", "evidence": {"checks": 1, "issues": 0}})
        assert not check.is_valid({"action": "evidence"})
        assert not check.is_valid({"action": "describe", "prioritize": True})
        assert check.is_valid({"action": "check", "path": "src"}) == (name in DIRECT)


def test_wellmanifest_contracts(tmp_path):
    """Check all public shapes offline, plus upstream schemas when supplied."""
    from pathlib import Path

    source = os.environ.get("WELLMANIFEST_STANDARDS_ROOT")
    fields = {
        "api-registry": "schema version services endpoints",
        "mcp-contract": "serverName version tools",
        "api-contract": "endpoints",
        "contracts": "schema revision expiresAt operations",
        "dsl-command": "entity operation arguments",
        "dsl-result": "success status data errors meta",
        "process-uri": "uri",
        "mcp-process-gateway": "schema mcp_method tool_name process_uri arguments receipt",
    }

    def check(relative, payload):
        required = fields[Path(relative).name.split(".")[0]].split()
        assert isinstance(payload, dict) and set(required) <= payload.keys()
        if source is not None:
            schema = json.loads((Path(source) / relative).read_text())
            if relative.startswith("mcp/"):
                schema = schema["$defs"]["registry"]
            jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker()).validate(payload)

    doc = contracts()
    for key, relative in {
        "api": "nl-api-llm/schemas/api-registry.schema.json",
        "mcp": "nl-dsl-llm/schemas/mcp-contract.schema.json",
        "rest": "nl-dsl-llm/schemas/api-contract.schema.json",
        "registry": "mcp/src/wellmanifest_mcp/schemas/contracts.json",
    }.items():
        check(relative, doc[key])
    assert doc["api"]["schema"] == "wellmanifest.api-registry/v1"
    assert doc["registry"]["schema"] == "wellmanifest.mcp/registry/v1"
    assert set(doc["rest"]["endpoints"]) == {"dsl", "query", "schema"}
    for op in doc["registry"]["operations"]:
        assert op["effect"] == "read" and op["owner"] == "semcod/koru"
        jsonschema.Draft202012Validator.check_schema(op["inputSchema"])
        jsonschema.Draft202012Validator.check_schema(op["outputSchema"])
    for name in ROLES:
        command = {"entity": name, "operation": "query", "arguments": {}}
        check("nl-dsl-llm/schemas/dsl-command.schema.json", command)
        response = dispatch(tmp_path, command)
        check("nl-dsl-llm/schemas/dsl-result.schema.json", response)
        check("nl-uri-dsl-llm/schemas/process-uri.schema.json", {"uri": response["meta"]["canonicalDsl"]})
        check("nl-uri-dsl-llm/schemas/mcp-process-gateway.schema.json", response["data"]["gateway"])
        gateway = response["data"]["gateway"]
        assert gateway["process_uri"] == response["meta"]["canonicalDsl"] == f"proc://semcod/{name}"
        assert gateway["tool_name"] == definition(name)["name"]
        assert gateway["mcp_method"] == "tools/call"
        assert gateway["receipt"]["urn"] == "urn:koru:semcod:" + response["meta"]["traceId"]
        assert gateway["receipt"]["status"] == "succeeded" and response["success"]
