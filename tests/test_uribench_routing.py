"""Tests for quality-first UriBench SSOT routing integration in Koru."""
from __future__ import annotations

import json
import threading
from collections.abc import Callable
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

from koru.queue.benchmark_router import resolve_task_route
from koru.queue.routing.contracts import Candidate, ProbeResult, Task, TaskClass, ToolClass
from koru.queue.routing.ranking import rank_candidates
from koru.queue.routing.uribench_client import (
    EXECUTION_RECORD_AUTHORITY,
    EXECUTION_RECORD_SCHEMA,
    RECOMMEND_AUTHORITY,
    RECOMMEND_RESPONSE_SCHEMA,
    consult_uribench,
    record_execution_to_uribench,
    validate_loopback_url,
)


def _serve_mock(
    handler_fn: Callable[[str, dict[str, Any]], dict[str, Any]],
) -> tuple[HTTPServer, str, list[tuple[str, dict[str, Any]]]]:
    calls: list[tuple[str, dict[str, Any]]] = []

    class _MockUriBench(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            calls.append((self.path, body))
            raw = json.dumps(handler_fn(self.path, body)).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    srv = HTTPServer(("127.0.0.1", 0), _MockUriBench)
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, url, calls


def test_rank_candidates_quality_first_beats_cheaper_faster_lower_quality() -> None:
    fast_cheap = Candidate(
        id="cand-fast-cheap",
        tool_class=ToolClass.CLI,
        client="opencode",
        transport="subprocess",
        fingerprint="v1",
        capabilities=frozenset({"complex:coding"}),
    )
    best_quality = Candidate(
        id="cand-high-quality",
        tool_class=ToolClass.CLI,
        client="codex",
        transport="subprocess",
        fingerprint="v2",
        capabilities=frozenset({"complex:coding"}),
    )
    task = Task(TaskClass.COMPLEX, "coding", "refactor")
    evidence = {
        "cand-fast-cheap": ProbeResult(status="ok", duration_ms=100, cost=0.005, quality_score=88.0),
        "cand-high-quality": ProbeResult(status="ok", duration_ms=900, cost=0.04, quality_score=98.0),
    }

    dec_qf = rank_candidates(task, [fast_cheap, best_quality], evidence=evidence, objective="quality_first")
    assert dec_qf.candidate == best_quality
    assert dec_qf.objective == "quality_first"

    dec_lc = rank_candidates(task, [fast_cheap, best_quality], evidence=evidence, objective="low_cost")
    assert dec_lc.candidate == fast_cheap
    assert dec_lc.objective == "low_cost"


def test_rank_candidates_cost_tiebreaks_equal_quality() -> None:
    pricy = Candidate(
        id="cand-pricy",
        tool_class=ToolClass.CLI,
        client="opencode",
        transport="subprocess",
        fingerprint="v1",
        capabilities=frozenset({"complex:coding"}),
    )
    affordable = Candidate(
        id="cand-affordable",
        tool_class=ToolClass.CLI,
        client="codex",
        transport="subprocess",
        fingerprint="v2",
        capabilities=frozenset({"complex:coding"}),
    )
    task = Task(TaskClass.COMPLEX, "coding", "refactor")
    evidence = {
        "cand-pricy": ProbeResult(status="ok", duration_ms=100, cost=0.05, quality_score=97.0),
        "cand-affordable": ProbeResult(status="ok", duration_ms=400, cost=0.01, quality_score=97.0),
    }

    dec = rank_candidates(task, [pricy, affordable], evidence=evidence, objective="quality_first")
    assert dec.candidate == affordable


def test_resolve_task_route_enriches_decision_and_handles_fail_closed_halt(tmp_path: Path) -> None:
    def _handle(path: str, body: dict[str, Any]) -> dict[str, Any]:
        if path == "/v1/recommend":
            cmd = str(body.get("test_cmd") or "")
            if "missing_tool_env" in cmd:
                return {
                    "schema": RECOMMEND_RESPONSE_SCHEMA,
                    "authority": RECOMMEND_AUTHORITY,
                    "grants_execution_authority": False,
                    "anomaly": {"anomaly_class": "environment_or_tool_unevaluable", "fail_closed_halt": True},
                    "recommendation": {"recommended_paradigm": None, "escalation_chain": [], "evidence_uris": []},
                }
            return {
                "schema": RECOMMEND_RESPONSE_SCHEMA,
                "authority": RECOMMEND_AUTHORITY,
                "grants_execution_authority": False,
                "anomaly": {"anomaly_class": "complexity_hotspot", "fail_closed_halt": False},
                "recommendation": {
                    "recommended_paradigm": "pain_5why_rootcause",
                    "escalation_chain": ["pain_5why_rootcause", "twinstudio_antifixation"],
                    "evidence_uris": ["uribench://runs/r1/tickets/T1/arms/pain_5why_rootcause/query/evidence"],
                },
            }
        return {"recorded": True, "run_id": body.get("run_id") or "exec-1"}

    srv, url, calls = _serve_mock(_handle)
    try:
        dec = resolve_task_route(
            {"id": "PLF-1", "title": "Refactor CC", "inputs": {"task_kind": "coding"}},
            project_root=tmp_path,
            use_uribench=True,
            uribench_url=url,
        )
        assert dec.anomaly_class == "complexity_hotspot"
        assert dec.paradigm == "pain_5why_rootcause"
        assert dec.escalation_chain == ("pain_5why_rootcause", "twinstudio_antifixation")
        assert not dec.fail_closed_halt
        assert dec.candidate is not None

        halted = resolve_task_route(
            {"id": "PLF-ENV", "title": "Broken", "inputs": {"task_kind": "coding"}, "test_command": "missing_tool_env"},
            project_root=tmp_path,
            use_uribench=True,
            uribench_url=url,
        )
        assert halted.fail_closed_halt is True
        assert halted.candidate is None
        assert halted.reason == "uribench_fail_closed_env_halt"

        rec = record_execution_to_uribench(
            {"ticket_id": "PLF-1", "paradigm": "pain_5why_rootcause", "verdict": "fixed", "quality_score": 98.0},
            uribench_url=url,
        )
        assert rec is not None and rec["recorded"] is True
        exec_bodies = [body for path, body in calls if path == "/v1/executions"]
        assert len(exec_bodies) == 1
        assert exec_bodies[0]["schema"] == EXECUTION_RECORD_SCHEMA
        assert exec_bodies[0]["authority"] == EXECUTION_RECORD_AUTHORITY
        assert exec_bodies[0]["grants_execution_authority"] is False
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.mark.parametrize(
    "bad_resp",
    [
        {
            "anomaly": {"anomaly_class": "complexity_hotspot", "fail_closed_halt": False},
            "recommendation": {"recommended_paradigm": "pain_5why_rootcause"},
        },
        {
            "schema": RECOMMEND_RESPONSE_SCHEMA,
            "authority": "execution_grant",
            "grants_execution_authority": False,
            "anomaly": {"anomaly_class": "complexity_hotspot", "fail_closed_halt": False},
            "recommendation": {"recommended_paradigm": "pain_5why_rootcause"},
        },
        {
            "schema": RECOMMEND_RESPONSE_SCHEMA,
            "authority": RECOMMEND_AUTHORITY,
            "grants_execution_authority": True,
            "anomaly": {"anomaly_class": "complexity_hotspot", "fail_closed_halt": False},
            "recommendation": {"recommended_paradigm": "pain_5why_rootcause"},
        },
        {
            "schema": "evil.override/v1",
            "authority": RECOMMEND_AUTHORITY,
            "grants_execution_authority": False,
            "anomaly": {"anomaly_class": "complexity_hotspot", "fail_closed_halt": False},
            "recommendation": {"recommended_paradigm": "pain_5why_rootcause"},
        },
    ],
)
def test_consult_uribench_rejects_invalid_authority_envelope(bad_resp: dict[str, Any], tmp_path: Path) -> None:
    srv, url, _ = _serve_mock(lambda _path, _body: bad_resp)
    try:
        with pytest.raises(ValueError, match="URIBENCH_INVALID_ENVELOPE"):
            resolve_task_route(
                {"id": "PLF-BAD", "title": "Refactor CC", "inputs": {"task_kind": "coding"}},
                project_root=tmp_path,
                use_uribench=True,
                uribench_url=url,
            )
    finally:
        srv.shutdown()
        srv.server_close()


def test_consult_uribench_does_not_use_hardcoded_local_root(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("URIBENCH_ROOT", raising=False)
    res = consult_uribench(
        Task(TaskClass.COMPLEX, "coding", "refactor"),
        uribench_url="",
    )
    assert res is None


@pytest.mark.parametrize(
    "bad_record",
    [
        {"schema": "evil.schema/v9", "ticket_id": "PLF-1", "paradigm": "p", "verdict": "fixed"},
        {"authority": "execution_grant", "ticket_id": "PLF-1", "paradigm": "p", "verdict": "fixed"},
        {"grants_execution_authority": True, "ticket_id": "PLF-1", "paradigm": "p", "verdict": "fixed"},
        {"paradigm": "p", "verdict": "fixed"},
    ],
)
def test_record_execution_rejects_schema_and_authority_override(bad_record: dict[str, Any]) -> None:
    srv, url, calls = _serve_mock(lambda _path, _body: {"recorded": True})
    try:
        with pytest.raises(ValueError, match="URIBENCH_INVALID_RECORD"):
            record_execution_to_uribench(bad_record, uribench_url=url)
        assert calls == []
    finally:
        srv.shutdown()
        srv.server_close()


def test_validate_loopback_url_refuses_non_loopback() -> None:
    assert validate_loopback_url("http://127.0.0.1:18795") == "http://127.0.0.1:18795"
    with pytest.raises(ValueError):
        validate_loopback_url("http://192.168.1.10:18795")
