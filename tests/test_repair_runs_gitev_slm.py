"""Exercise broker persistence with and without the optional GitEv package."""
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from koru.repair_runs import gitev_slm as bridge
from koru.repair_runs import lifecycle
from koru.repair_runs.memory_store import MemoryRepairRunStore
from koru.repair_runs.models import RepairFact, stable_hash
from koru.repair_runs.sqlite_store import SqliteRepairRunStore
from koru.repair_runs.store import UnknownRun

PIN = "a" * 64
URN = "urn:gitev:slice:" + "b" * 64
MESSAGES = [{"role": "user", "content": "private code"}]
JOB = {
    "urn": URN, "id": "c" * 64, "bytes": 522, "guidance": {"steps": ["re.fullmatch"]},
    "tests": {"unit": ["test.py::test_a"], "e2e": []},
}


def _run(store, root):
    return store.create_run(ticket_id="T-1", project_root=str(root), max_iterations=3)


def _prepare(store, run_id, **changes):
    args = {"bundle": Path("/dispatcher"), "pin": PIN, "urn": URN}
    return bridge.prepare_slice(store, run_id, **{**args, **changes})


@pytest.mark.parametrize("sqlite", [False, True])
def test_one_live_read_per_dispatch_and_no_source_in_the_store(tmp_path, sqlite):
    store = SqliteRepairRunStore(tmp_path / "runs.db") if sqlite else MemoryRepairRunStore()
    run = _run(store, tmp_path)
    store.put_fact(RepairFact.observed(
        run.id, schema_id="other.v1", fact_key="other", value={"unrelated": True}, source="other",
    ))
    with patch.object(bridge, "_read", return_value=(JOB, MESSAGES)) as read:
        result = _prepare(store, run.id)
        assert result.messages == MESSAGES
        assert "private code" not in repr(result)
        assert result.request_id == JOB["id"]
        assert result == _prepare(store, run.id)
        read.assert_called_with(tmp_path, Path("/dispatcher"), PIN, URN)
        assert read.call_count == 2
        read.side_effect = ValueError("input drift")
        with pytest.raises(ValueError, match="drift"):
            _prepare(store, run.id)
    facts = [fact for fact in store.facts(run.id) if fact.schema_id == bridge.SCHEMA]
    assert len(facts) == 1
    assert facts[0].value["has_guidance"]
    assert facts[0].value["unit_cases"] == 1
    assert facts[0].value["e2e_cases"] == 0
    assert not facts[0].value["publication_authorized"]
    assert "private code" not in json.dumps(facts[0].value)
    assert len([e for e in store.events(run.id) if e.event_type == "context_snapshot_created"]) == 1
    if sqlite:
        store.close()


def test_retry_pin_changes_fact_and_wrong_slice_is_rejected(tmp_path):
    store = MemoryRepairRunStore()
    run = _run(store, tmp_path)
    with patch.object(bridge, "_read", return_value=(JOB, MESSAGES)):
        first = _prepare(store, run.id)
        second = _prepare(store, run.id, pin="d" * 64)
        with pytest.raises(ValueError, match="unexpected"):
            _prepare(store, run.id, urn="another")
    assert first.fact.key != second.fact.key
    assert len(store.facts(run.id)) == 2


def test_conflicting_live_fact_is_never_delivered(tmp_path):
    store = MemoryRepairRunStore()
    run = _run(store, tmp_path)
    store.put_fact(RepairFact.observed(
        run.id, schema_id=bridge.SCHEMA, fact_key=stable_hash([PIN, URN]),
        value={"publication_authorized": True}, source="unrelated",
    ))
    with patch.object(bridge, "_read", return_value=(JOB, MESSAGES)):
        with pytest.raises(ValueError, match="conflicting"):
            _prepare(store, run.id)


def test_refuse_unknown_inactive_and_relative_roots_before_read(tmp_path):
    store = MemoryRepairRunStore()
    run = _run(store, tmp_path)
    store.transition(run.id, lifecycle.FAILED, expected_version=run.version)
    relative = _run(store, ".")
    with patch.object(bridge, "_read") as read:
        with pytest.raises(UnknownRun):
            _prepare(store, "absent")
        for run_id in (relative.id, run.id):
            with pytest.raises(ValueError, match="active"):
                _prepare(store, run_id)
        read.assert_not_called()


def test_missing_optional_dependency(tmp_path):
    store = MemoryRepairRunStore()
    run = _run(store, tmp_path)
    with patch.dict("sys.modules", {"gitev.slm": None}):
        with pytest.raises(RuntimeError, match="verified_request"):
            _prepare(store, run.id)
    assert not store.facts(run.id)


def test_live_gitev_reader_rechecks_reference_after_restart(tmp_path):
    slm = pytest.importorskip("gitev.slm")
    if not hasattr(slm, "verified_request"):
        pytest.skip("install GitEv with the verified slice reader")
    code = "def unique(xs):\n    return list(set(xs))\n\ndef unrelated(): pass\n"
    (tmp_path / "logic.py").write_text(code)
    ref = tmp_path / "examples.py"
    ref.write_text(
        "def unique_tags(xs):\n    result = []\n    for x in xs:\n"
        "        if x not in result:\n            result.append(x)\n    return result\n"
    )
    bundle = tmp_path / "plan"
    receipt = slm.plan(tmp_path, bundle, [("logic.py", "Preserve order")], references=[ref.name])
    first, other = json.loads((bundle / "plan.json").read_bytes())["jobs"]
    database = tmp_path / "runs.db"
    store = SqliteRepairRunStore(database)
    run = _run(store, tmp_path)
    params = {"bundle": bundle, "pin": receipt["pin"], "urn": first["urn"]}
    try:
        job = bridge.prepare_slice(store, run.id, **params)
        assert job.request_id == first["id"] != other["id"]
        assert "unrelated" not in repr(job.messages)
        assert store.facts(run.id)[0].value["has_guidance"]
    finally:
        store.close()
    store = SqliteRepairRunStore(database)
    try:
        assert bridge.prepare_slice(store, run.id, **params) == job
        ref.write_text("pass\n")
        with pytest.raises(ValueError, match="drift"):
            bridge.prepare_slice(store, run.id, **params)
        assert len(store.facts(run.id)) == 1
    finally:
        store.close()
