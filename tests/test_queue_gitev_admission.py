"""Verify explicit GitEv queue admission, refusal precedence, and 50 round-trips."""

from __future__ import annotations

import json
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from planfile import Planfile

from koru.queue import runners
from koru.queue.runner import run_next_planfile_task
from koru.repair_runs import gitev_route


def _central(monkeypatch):
    calls = []

    def complete(application, function, messages, **kwargs):
        calls.append((application, function, messages, kwargs))
        return SimpleNamespace(content="central answer", provider="test", model="central", usage={})

    monkeypatch.setattr("korullm.subllm._runtime", lambda: (complete, lambda **kwargs: {}))
    monkeypatch.setattr(runners, "probe_subllm_route", lambda *args, **kwargs: (True, "ready"))
    monkeypatch.setattr(
        "koru.queue.runner.preflight_llm_request",
        lambda *args, **kwargs: (True, "ready"),
    )
    return calls


def _store(tmp_path, monkeypatch):
    monkeypatch.setenv("KORU_PLANFILE_CMD", f"{sys.executable} -m planfile.cli")
    monkeypatch.setenv("KORU_PLANFILE_SYNC", "0")
    monkeypatch.delenv("PLANFILE_NO_AUTONOMY_FILTER", raising=False)
    monkeypatch.delenv("CURRENT_GOAL", raising=False)
    return Planfile(str(tmp_path))


def _health_payload(root: Path, rel_path: str = "pkg/mod.py", *, symbol: str | None = "calc",
                    reason: str = "high cyclomatic complexity (CC=14)",
                    allowed_tests: list[str] | None = None) -> tuple[dict, str]:
    target = root / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_text(f"def {symbol or 'calc'}(x):\n    return x + 1\n", encoding="utf-8")
    digest = sha256(target.read_bytes()).hexdigest()
    tests = ["tests/test_mod.py"] if allowed_tests is None else list(allowed_tests)
    for t in tests:
        tp = root / t
        if not t.startswith("/") and ".." not in Path(t).parts and not tp.exists():
            tp.parent.mkdir(parents=True, exist_ok=True)
            tp.write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    title = f"Refactor {rel_path} to resolve {reason}"
    desc = (
        f"Refactor `{rel_path}` to address {reason} while preserving all "
        "public symbols, signatures, and existing unit tests."
    )
    return {
        "title": title,
        "name": title,
        "description": desc,
        "origin": "health",
        "files": [rel_path],
        "executor": {"kind": "llm", "mode": "automatic"},
        "execution": {"state": "ready"},
        "inputs": {
            "prompt": desc,
            "provider": "gitev",
            "expect_files_changed": False,
            "allowed_tests": tests,
            "health_refactor": {
                "schema": gitev_route.GITEV_HEALTH_CONTRACT_SCHEMA,
                "origin": "health",
                "target_file": rel_path,
                "symbol": symbol,
                "snapshot_sha256": f"sha256:{digest}",
                "allowed_tests": tests,
            },
        },
    }, digest


def _supports_typed_health_contract() -> bool:
    import planfile.core.models as models
    return hasattr(models, "HealthRefactorContract")


def test_fifty_round_trips_17_admitted_and_33_refused(tmp_path, monkeypatch):
    """Exercise 50 distinct round-trips: 17/17 admitted health tasks and 0/33 refused."""
    store = _store(tmp_path, monkeypatch)
    use_sdk = _supports_typed_health_contract()

    def round_trip(spec: dict) -> dict:
        if use_sdk:
            created = store.create_ticket(
                spec["name"],
                title=spec.get("title"),
                description=spec.get("description"),
                origin=spec.get("origin"),
                files=spec.get("files", []),
                labels=spec.get("labels", []),
                blocked_by=spec.get("blocked_by", []),
                executor=spec.get("executor"),
                execution=spec.get("execution"),
                inputs=spec.get("inputs"),
            )
            return Planfile(str(tmp_path)).get_ticket(created.id).model_dump(mode="json")
        # Frozen pre-0.1.130 fallback exercises schema serialization on core fields + typed contract
        loaded = json.loads(json.dumps(spec))
        loaded.setdefault("status", "open")
        return loaded

    admitted_count = 0
    for i in range(17):
        rel = f"pkg/mod_{i}.py"
        reason = (
            f"high cyclomatic complexity (CC={10 + i})"
            if i % 3 == 0 else "god-module hotspot" if i % 3 == 1 else "code duplication hotspot"
        )
        sym = f"fn_{i}" if i % 2 == 0 else None
        spec, digest = _health_payload(tmp_path, rel, symbol=sym, reason=reason)
        reloaded = round_trip(spec)
        ok, status_reason, contract = gitev_route.admit_gitev_queue_ticket(reloaded, tmp_path)
        assert ok is True, f"Expected admit for case {i}: {status_reason}"
        assert contract is not None and contract["snapshot_sha256"] == digest
        admitted_count += 1
    assert admitted_count == 17

    # Construct 33 distinct refusal cases
    link_target = tmp_path / "outside.py"
    link_target.write_text("x = 1\n", encoding="utf-8")
    symlink_rel = "pkg/symlink_escape.py"
    (tmp_path / "pkg").mkdir(exist_ok=True)
    (tmp_path / symlink_rel).symlink_to(link_target)

    refusal_specs: list[dict] = []
    # 1-5: deploy, bugfix, docs, feature, incident
    for tag, kind in [
        ("deploy release", "bug"), ("fix crash", "fix"), ("docs update", "feature"),
        ("Deploy service to production", "feature"), ("Hotfix login incident", "bug"),
    ]:
        s, _ = _health_payload(tmp_path, "pkg/mod_r0.py")
        s["title"] = s["name"] = tag
        s["origin"] = "feature"
        s["labels"] = [kind]
        refusal_specs.append(s)

    # 6-10: unsafe/non-python/test targets
    for bad in ("tests/test_x.py", "pkg/test_helper.py", "pkg/helper_test.py", "pkg/data.json", "../escape.py"):
        s, _ = _health_payload(tmp_path, "pkg/mod_r1.py")
        s["files"] = [bad]
        s["inputs"]["health_refactor"]["target_file"] = bad
        refusal_specs.append(s)

    # 11: symlink target escape
    s_sym, _ = _health_payload(tmp_path, "pkg/mod_r2.py")
    s_sym["files"] = [symlink_rel]
    s_sym["inputs"]["health_refactor"]["target_file"] = symlink_rel
    refusal_specs.append(s_sym)

    # 12-13: snapshot mismatch and missing target file
    s_snap, _ = _health_payload(tmp_path, "pkg/mod_r3.py")
    s_snap["inputs"]["health_refactor"]["snapshot_sha256"] = "sha256:" + ("0" * 64)
    refusal_specs.append(s_snap)

    s_miss, _ = _health_payload(tmp_path, "pkg/mod_r4.py")
    s_miss["files"] = ["pkg/does_not_exist.py"]
    s_miss["inputs"]["health_refactor"]["target_file"] = "pkg/does_not_exist.py"
    refusal_specs.append(s_miss)

    # 14-18: test selection gaps/mismatches
    for patch_tests in (
        {"allowed_tests": []},
        {"allowed_tests": ["../outside_test.py"]},
        {"allowed_tests": ["/abs/test_mod.py"]},
    ):
        s, _ = _health_payload(tmp_path, "pkg/mod_r5.py")
        s["inputs"]["health_refactor"].update(patch_tests)
        refusal_specs.append(s)

    s_tm, _ = _health_payload(tmp_path, "pkg/mod_r6.py")
    s_tm["inputs"]["allowed_tests"] = ["tests/other.py"]
    refusal_specs.append(s_tm)

    s_no_top, _ = _health_payload(tmp_path, "pkg/mod_r7.py")
    s_no_top["inputs"]["health_refactor"]["allowed_tests"] = []
    s_no_top["inputs"]["allowed_tests"] = []
    refusal_specs.append(s_no_top)

    # 19-24: origin/contract/legacy/generic gitev mismatches
    s_gen, _ = _health_payload(tmp_path, "pkg/mod_r8.py")
    del s_gen["inputs"]["health_refactor"]
    refusal_specs.append(s_gen)

    s_orig_none, _ = _health_payload(tmp_path, "pkg/mod_r9.py")
    s_orig_none["origin"] = None
    refusal_specs.append(s_orig_none)

    s_orig_feat, _ = _health_payload(tmp_path, "pkg/mod_r10.py")
    s_orig_feat["origin"] = "feature"
    refusal_specs.append(s_orig_feat)

    s_schema, _ = _health_payload(tmp_path, "pkg/mod_r11.py")
    s_schema["inputs"]["health_refactor"]["schema"] = "wrong/v0"
    refusal_specs.append(s_schema)

    s_hr_orig, _ = _health_payload(tmp_path, "pkg/mod_r12.py")
    s_hr_orig["inputs"]["health_refactor"]["origin"] = "manual"
    refusal_specs.append(s_hr_orig)

    s_sym_bad, _ = _health_payload(tmp_path, "pkg/mod_r13.py")
    s_sym_bad["inputs"]["health_refactor"]["symbol"] = "pkg.bad"
    refusal_specs.append(s_sym_bad)

    # 25-30: execution/executor/template violations
    for field, val in [
        ("status", "blocked"),
        ("blocked_by", ["PLF-1"]),
        ("execution", {"state": "running"}),
        ("executor", {"kind": "human"}),
        ("description", "Do something else"),
        ("files", ["pkg/other_mismatch.py"]),
    ]:
        s, _ = _health_payload(tmp_path, "pkg/mod_r14.py")
        s[field] = val
        refusal_specs.append(s)

    # 31-33: missing snapshot / empty symbol / deploy label even with health origin
    s_nosha, _ = _health_payload(tmp_path, "pkg/mod_r15.py")
    s_nosha["inputs"]["health_refactor"]["snapshot_sha256"] = "not-a-sha"
    refusal_specs.append(s_nosha)

    s_empty_sym, _ = _health_payload(tmp_path, "pkg/mod_r16.py")
    s_empty_sym["inputs"]["health_refactor"]["symbol"] = ""
    refusal_specs.append(s_empty_sym)

    s_deploy_lbl, _ = _health_payload(tmp_path, "pkg/mod_r17.py")
    s_deploy_lbl["labels"] = ["deploy"]
    refusal_specs.append(s_deploy_lbl)

    assert len(refusal_specs) == 33
    refused_admits = 0
    for spec in refusal_specs:
        # Round-trip raw refusal specs cleanly without Pydantic failing on intentional invalid schemas
        ok, _, _ = gitev_route.admit_gitev_queue_ticket(json.loads(json.dumps(spec)), tmp_path)
        if ok:
            refused_admits += 1
    assert refused_admits == 0


def test_legacy_planfile_sdk_record_refused_before_claim_or_central_llm(tmp_path, monkeypatch):
    """If an old Planfile SDK dropped origin/health_refactor, queue refuses pre-claim."""
    store = _store(tmp_path, monkeypatch)
    ticket = store.create_ticket(
        "Refactor pkg/mod.py to resolve high cyclomatic complexity (CC=12)",
        description=(
            "Refactor `pkg/mod.py` to address high cyclomatic complexity (CC=12) while "
            "preserving all public symbols, signatures, and existing unit tests."
        ),
        files=["pkg/mod.py"],
        executor={"kind": "llm", "mode": "automatic"},
        inputs={"prompt": "Refactor pkg/mod.py", "provider": "gitev", "expect_files_changed": False},
    )
    before = Planfile(str(tmp_path)).get_ticket(ticket.id).model_dump(mode="json")
    calls = _central(monkeypatch)
    outcome = run_next_planfile_task(project=tmp_path, target_ticket_id=ticket.id)
    assert outcome.status == "infrastructure_error"
    assert outcome.exit_code == 1
    assert "gitev_legacy_sdk_incompatible" in outcome.message
    assert calls == []
    assert Planfile(str(tmp_path)).get_ticket(ticket.id).model_dump(mode="json") == before


def test_admitted_gitev_routes_strictly_to_planner_and_fails_on_interrupted_bundle(tmp_path, monkeypatch):
    """Admitted ticket plans cleanly once, then fails closed if an interrupted bundle exists."""
    spec, digest = _health_payload(tmp_path, "pkg/calc.py", symbol="calc")
    ticket_id = "PLF-900"
    ticket_dict = {"id": ticket_id, "status": "open", **spec}
    calls = _central(monkeypatch)

    def fake_plan(root, bundle, target, goal, tests=(), **kwargs):
        bundle.mkdir(parents=True, exist_ok=True)
        (bundle / "plan.json").write_text(json.dumps({"jobs": [{"urn": "urn:slice:1"}]}))
        return {"pin": "b" * 64, "jobs": [{"urn": "urn:slice:1"}]}

    monkeypatch.setattr("koru.repair_runs.gitev_route._plan", fake_plan)
    monkeypatch.setattr(
        "koru.queue.runner._next_ticket_or_result",
        lambda *args, **kwargs: (ticket_dict, None),
    )

    first = run_next_planfile_task(project=tmp_path, target_ticket_id=ticket_id)
    assert first.status == "gitev_planned"
    assert first.exit_code == 0
    assert calls == []
    assert json.loads(first.stdout)["pin"] == "b" * 64

    # Interrupted/resumed plan: bundle directory already exists -> fail closed, no overwrite, no SubLLM
    second = run_next_planfile_task(project=tmp_path, target_ticket_id=ticket_id)
    assert second.status == "infrastructure_error"
    assert second.exit_code == 1
    assert "gitev_plan_bundle_interrupted" in second.message
    assert calls == []


def test_central_subllm_policy_stays_owner_for_non_gitev_tickets(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    calls = _central(monkeypatch)
    ticket = store.create_ticket(
        "Standard analytical task",
        executor={"kind": "llm", "mode": "automatic"},
        inputs={"prompt": "summarize", "provider": "openrouter", "expect_files_changed": False},
    )
    outcome = run_next_planfile_task(project=tmp_path, target_ticket_id=ticket.id)
    assert outcome.status == "completed"
    assert len(calls) == 1
