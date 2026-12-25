"""Bound UriBench results as routing evidence (ticket-537, bench-adopt-01)."""
from __future__ import annotations

import pytest

from koru.queue.routing.bound_evidence import probe_from_binding_result
from koru.queue.routing.contracts import Candidate, ProbeResult, Task, TaskClass, ToolClass
from koru.queue.routing.ranking import rank_candidates

TASK = Task(TaskClass.SIMPLE, "coding", "test")
CONDITIONS = "sha256:" + "a" * 64
MODEL = "model-a"


def _result(**changes):
    return {
        "schema": "wellmanifest.uribench/binding-result/v1",
        "authority": "observation_only_no_execution_grant",
        "grants_execution_authority": False,
        "status": "eligible",
        "detail": None,
        "record_digest": "sha256:" + "b" * 64,
        "conditions_digest": CONDITIONS,
        "model": {"requested": MODEL, "answered": MODEL, "installed_digest": "sha256:" + "c" * 64},
        "quality_score": 90,
        "cost_usd": 0.5,
        **changes,
    }


def _probe(result, **changes):
    return probe_from_binding_result(result, **{"model": MODEL, "conditions_digest": CONDITIONS, **changes})


def _candidate(name: str) -> Candidate:
    return Candidate(name, ToolClass.API, name, "api", "f", frozenset({TASK.key}), model=name)


def _winner(evidence, objective="quality_first"):
    return rank_candidates(TASK, [_candidate("a"), _candidate("b")], evidence, objective=objective)


def test_eligible_result_is_verified_evidence() -> None:
    probe = _probe(_result(), duration_ms=7)
    assert (probe.status, probe.quality_score, probe.cost, probe.duration_ms) == ("verified", 90.0, 0.5, 7)
    assert probe.validator_digest == "sha256:" + "b" * 64
    assert _winner({"b": probe}).candidate.id == "b"
    assert _winner({"b": probe}).low_confidence is False


@pytest.mark.parametrize("status", ["unbound", "model_substituted", "quality_gate_failed", "metric_unknown", "other"])
def test_other_results_prove_nothing(status: str) -> None:
    probe = _probe(_result(status=status, detail="why", model=None, quality_score=None, cost_usd=None))
    assert (probe.status, probe.quality_score, probe.cost) == ("unproven", None, None)
    assert probe.detail == f"{status}: why"
    decision = _winner({"b": probe})
    assert (decision.candidate.id, decision.low_confidence) == ("a", True)


@pytest.mark.parametrize(
    "result",
    [
        None,
        {**_result(), "extra": 1},
        _result(schema="other"),
        _result(authority="grant"),
        _result(grants_execution_authority=True),
        _result(grants_execution_authority=0),
        _result(record_digest="b"),
        _result(conditions_digest=None),
        _result(conditions_digest="sha256:" + "d" * 64),
        _result(model=None),
        _result(model={"requested": MODEL, "answered": "other", "installed_digest": "sha256:" + "c" * 64}),
        _result(model={"requested": "other", "answered": "other", "installed_digest": "sha256:" + "c" * 64}),
        _result(model={"requested": MODEL, "answered": MODEL, "installed_digest": None}),
        _result(model={"requested": MODEL, "answered": MODEL, "installed_digest": "c"}),
        _result(quality_score=None),
        _result(quality_score=True),
        _result(quality_score=float("nan")),
        _result(cost_usd=None),
        _result(cost_usd=-1),
    ],
)
def test_malformed_or_foreign_results_are_refused(result) -> None:
    with pytest.raises(ValueError, match="URIBENCH_INVALID_BINDING_RESULT"):
        _probe(result)


@pytest.mark.parametrize("objective", ["quality_first", "low_cost"])
def test_unknown_cost_is_not_free(objective: str) -> None:
    evidence = {
        "a": ProbeResult("ok", 1, cost=None, quality_score=90),
        "b": ProbeResult("ok", 100, cost=0.01, quality_score=90),
    }
    assert _winner(evidence, objective).candidate.id == "b"
