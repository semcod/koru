"""GitEv selection must precede any model, setup or control dispatch."""

import json
from unittest.mock import Mock

import pytest
from nlp2koru import apply
from nlp2koru.to_dsl import to_dsl, to_dsl_lines

from koru.repair_runs.gitev_route import health_target, plan_health_ticket


@pytest.fixture(autouse=True)
def no_dispatch(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("unexpected control dispatch")

    monkeypatch.setattr(apply, "dispatch", forbidden)
    monkeypatch.setattr(apply, "_execute_line", forbidden)


@pytest.mark.parametrize(
    "prompt",
    [
        "Nie refaktoryzuj, napisz dokumentację",
        "Fix regression after refactor",
        "Document refactor in README",
        "Refactor and change tax rates",
        "Refactor UI.ts",
        "refactor ../secret.py",
        "refactor /tmp/x.py",
        "refactor a.py and b.py",
        "refactor a.py; deploy",
        "refactor a.py\nrun",
        "refactor a.py and change API",
        "Please refactor clamp in calc.py and deploy",
        "Proszę uprościć clamp w calc.py i zmień działanie",
        "Nie zmniejsz złożoność clamp w calc.py",
        "Explain how to simplify clamp in calc.py",
    ],
)
def test_unrelated_or_unsafe_request_is_not_setup(prompt):
    for convert in (to_dsl, to_dsl_lines):
        with pytest.raises(ValueError, match="Ambiguous"):
            convert(prompt, use_llm=True)
    for result in (apply.apply_nl(prompt), apply.apply_prompt(prompt)):
        assert not result.ok and not result.data and not result.results


@pytest.mark.parametrize(
    "prompt",
    [
        "Uprość calc.py bez zmiany zachowania",
        "Extract helper from names.py preserving behavior",
        "Zrefaktoryzuj src/calc.py",
        "Refactor calc.py",
        "Simplify calc.py",
    ],
)
def test_missing_context_requests_gitev_inputs(prompt):
    for result in (apply.apply_nl(prompt, use_llm=True), apply.apply_prompt(prompt)):
        assert not result.ok
        assert result.data == {"tool": "gitev", "stage": "needs_input"}


@pytest.mark.parametrize("prompt", ["Run projan", "Uruchom projan", "Execute gitev"])
def test_tool_run_needs_explicit_operation(prompt):
    for convert in (to_dsl, to_dsl_lines):
        with pytest.raises(ValueError, match="registered Semcod operation"):
            convert(prompt, use_llm=True)
    for result in (apply.apply_nl(prompt), apply.apply_prompt(prompt)):
        assert not result.ok and not result.data and not result.results


def test_both_entry_points_plan_without_applying(tmp_path):
    slm = pytest.importorskip("gitev.slm")
    code = "def positive(x):\n    return x > 0\n"
    source = tmp_path / "calc.py"
    source.write_text(code)
    for index, (entry, arg) in enumerate(((apply.apply_nl, "project"), (apply.apply_prompt, "default_file"))):
        bundle = tmp_path / f"plan-{index}"
        result = entry("Refactor calc.py", **{arg: str(tmp_path)}, gitev_bundle=bundle)
        assert result.ok and result.data["stage"] == "planned"
        assert not result.data["publication_authorized"]
        assert source.read_text() == code
        (job,) = json.loads((bundle / "plan.json").read_bytes())["jobs"]
        slm.verified_request(tmp_path, bundle, result.data["pin"], job["urn"])
    source.write_text(code + "# changed\n")
    with pytest.raises(ValueError, match="drift"):
        slm.verified_request(tmp_path, bundle, result.data["pin"], job["urn"])


@pytest.fixture
def health_ticket():
    return {
        "title": "Refactor pkg/utils.py to resolve code duplication hotspot",
        "description": "Refactor `pkg/utils.py` to address code duplication hotspot while preserving "
        "all public symbols, signatures, and existing unit tests.",
        "status": "open",
        "origin": "health",
        "files": ["pkg/utils.py"],
        "execution": {"state": "ready"},
        "executor": {"kind": "llm", "mode": "automatic"},
    }


def test_health_ticket_requires_exact_scope_and_readiness(tmp_path, monkeypatch, health_ticket):
    ticket = health_ticket
    assert health_target(ticket) == "pkg/utils.py"
    plan = Mock()
    monkeypatch.setattr("koru.repair_runs.gitev_route._plan", plan)
    for changes in (
        {"blocked_by": ["T-1"]},
        {"files": ["other.py"]},
        {"status": "closed"},
        {"execution": {"state": "running"}},
        {"description": "Also change tax rates"},
        {"executor": {"kind": "human"}},
        {"origin": "feature"},
        {"name": "Deploy replacement instead"},
    ):
        with pytest.raises(ValueError):
            plan_health_ticket({**ticket, **changes}, tmp_path, tmp_path / "jobs")
    plan.assert_not_called()
    plan_health_ticket(ticket, tmp_path, tmp_path / "jobs")
    plan.assert_called_once()


def test_named_function_never_widens_to_file(tmp_path):
    pytest.importorskip("gitev.slm")
    source = tmp_path / "calc.py"
    source.write_text("def clamp(x):\n    return max(0, x)\n\ndef unrelated():\n    return 2\n")
    bundle = tmp_path / "plan"
    result = apply.apply_nl("Uprość clamp w calc.py bez zmiany zachowania", project=str(tmp_path), gitev_bundle=bundle)
    assert result.ok, result.error
    (job,) = json.loads((bundle / "plan.json").read_bytes())["jobs"]
    assert job["symbol"] == "clamp"
    for code in ("def other(): pass", "def clamp(): pass\ndef clamp(): pass"):
        source.write_text(code)
        missing = tmp_path / "no-plan"
        result = apply.apply_nl("Simplify clamp in calc.py", project=str(tmp_path), gitev_bundle=missing)
        assert not result.ok and not missing.exists()


@pytest.mark.parametrize("prompt", [
    "Zrefaktoryzuj funkcję clamp w calc.py",
    "Proszę uprościć clamp w calc.py",
    "Refaktoryzacja funkcji clamp w pliku calc.py",
    "Uprość kod funkcji clamp w calc.py",
    "Zmniejsz złożoność clamp w calc.py",
    "Uprość clamp w pliku calc.py",
    "Refactor the function clamp in calc.py",
    "Please refactor clamp in calc.py",
])
def test_named_paraphrases_preserve_target_and_test_selection(tmp_path, prompt):
    slm = pytest.importorskip("gitev.slm")
    (tmp_path / "calc.py").write_text("def clamp(x): return max(0, x)\ndef unrelated(): return 2\n")
    test = "test_calc.py"
    (tmp_path / test).write_text(
        "from calc import clamp\ndef test_clamp(): assert clamp(-1) == 0\n"
    )
    for index, (entry, arg) in enumerate(((apply.apply_nl, "project"), (apply.apply_prompt, "default_file"))):
        bundle = tmp_path / f"plan-{index}"
        result = entry(prompt, **{arg: str(tmp_path)}, gitev_bundle=bundle, gitev_tests=(test,))
        assert result.ok, result.error
        job, = json.loads((bundle / "plan.json").read_bytes())["jobs"]
        assert job["symbol"] == "clamp"
        assert job["tests"]["unit"] == [f"{test}::test_clamp"]
        slm.verified_request(tmp_path, bundle, result.data["pin"], job["urn"])
        unsafe = tmp_path / f"unsafe-{index}"
        result = entry(prompt, **{arg: str(tmp_path)}, gitev_bundle=unsafe, gitev_tests=("../outside.py",))
        assert not result.ok and not unsafe.exists()


@pytest.mark.parametrize("target", ["tests/x.py", "pkg/test_utils.py", "pkg/utils_test.py"])
def test_health_never_refactors_tests(health_ticket, target):
    with pytest.raises(ValueError, match="implementation"):
        health_target(json.loads(json.dumps(health_ticket).replace("pkg/utils.py", target)))


def test_health_narrowing_and_retry_are_bound_to_plan(tmp_path, health_ticket):
    slm = pytest.importorskip("gitev.slm")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg/utils.py").write_text("def helper(x): return x\ndef private_other(): pass\n")
    pins = set()
    for retry in (False, True):
        bundle = tmp_path / str(retry)
        receipt = plan_health_ticket(health_ticket, tmp_path, bundle, symbol="helper", behavior_retry=retry)
        (job,) = json.loads((bundle / "plan.json").read_bytes())["jobs"]
        _, messages = slm.verified_request(tmp_path, bundle, receipt["pin"], job["urn"])
        assert "private_other" not in repr(messages)
        assert ("exact boolean types" in repr(messages)) is retry
        pins.add(receipt["pin"])
    assert len(pins) == 2
    for invalid in ("", "missing", "pkg.helper"):
        with pytest.raises(ValueError):
            plan_health_ticket(health_ticket, tmp_path, tmp_path / "invalid", symbol=invalid)
    assert not (tmp_path / "invalid").exists()
