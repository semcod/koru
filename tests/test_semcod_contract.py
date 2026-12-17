"""Planfile, Diagit and Bottlenecks through one catalog: absence, refusal, unknown schema."""

from __future__ import annotations

import json
import subprocess

import pytest

from koru import semcod_tools
from koru.semcod_slm import DIRECT, collect
from koruapi import ask
from koruapi.semcod_execute import dispatch
from koruapi.semcod_protocol import ROLES, contracts

TOOLS = ("planfile", "diagit", "bottlenecks")


@pytest.fixture(autouse=True)
def _no_processes(monkeypatch):
    """A preview or a refusal must not start any program."""
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: pytest.fail("unexpected process"))


@pytest.mark.parametrize("name", TOOLS)
def test_one_identity_in_every_projection(name) -> None:
    document = contracts()
    endpoint = next(row for row in document["api"]["endpoints"] if row["id"] == f"semcod.{name}")
    operation = next(row for row in document["registry"]["operations"] if row["uri"] == f"proc://semcod/{name}")
    assert operation["id"] == endpoint["mcp"]["name"] == f"koru_semcod_{name}"
    assert operation["inputSchema"] == endpoint["mcp"]["inputSchema"]
    assert operation["effect"] == "read" and operation["available"] is False


@pytest.mark.parametrize("name", TOOLS)
def test_missing_command_is_reported_without_running_it(name, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(semcod_tools.shutil, "which", lambda _: None)
    monkeypatch.setattr(semcod_tools, "find_spec", lambda _: None)
    result = dispatch(tmp_path, {"query": f"opisz {name}"})
    assert result["success"]
    assert result["data"]["result"]["via"] == "missing" and not result["data"]["result"]["executed"]


def test_missing_planfile_never_passes_a_check(tmp_path, monkeypatch) -> None:
    (tmp_path / ".planfile").mkdir()
    (tmp_path / ".planfile/config.yaml").write_text("{}\n", encoding="utf-8")
    monkeypatch.delenv("KORU_PLANFILE_CMD", raising=False)
    assert collect.collect("planfile", None, tmp_path, tmp_path) == {"status": "missing"}


@pytest.mark.parametrize("name", ("diagit", "bottlenecks"))
def test_tools_without_a_bounded_check_refuse_one(name, tmp_path) -> None:
    assert name not in DIRECT
    for body in (
        {"query": f"sprawdź {name}"},
        {"uri": f"proc://semcod/{name}", "payload": {"action": "check"}},
        {"uri": f"proc://semcod/{name}", "payload": {"action": "apply"}},
    ):
        assert dispatch(tmp_path, body)["status"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("name", TOOLS)
def test_an_unknown_preview_schema_is_refused(name, monkeypatch) -> None:
    argv = ["koru", "api", "invoke", f"semcod.{name}", "--body", '{"action":"describe"}']
    reply = {"schema": "apifit/ask/v2", "operation": f"semcod.{name}", "argv": argv, "executed": False}
    monkeypatch.setattr(ask, "_library", lambda: lambda *_: reply)
    with pytest.raises(ValueError, match="Invalid ApiFit preview"):
        ask.preview(f"show {name}")


@pytest.mark.parametrize("raw", ["{}", "[]", '{"schema":"planfile.other/v9","tickets":[]}', "not json"])
def test_an_unknown_planfile_report_is_not_an_observation(raw, tmp_path) -> None:
    with pytest.raises((ValueError, KeyError, TypeError)):
        collect.metrics("planfile", raw, tmp_path, tmp_path)


def test_preview_is_offline_and_inert(monkeypatch) -> None:
    monkeypatch.setattr(ask, "_library", lambda: None)
    for name in TOOLS:
        for prompt in (f"pokaż {name}", f"opisz {name}?", f"describe {name}", f"SHOW {name}"):
            row = ask.preview(prompt)
            assert row["operation"] == f"semcod.{name}" and row["executed"] is False
            assert json.loads(row["argv"][-1]) == {"action": "describe"}
    assert set(TOOLS) <= set(ROLES)
