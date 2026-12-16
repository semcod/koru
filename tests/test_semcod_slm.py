"""Contract tests for the opt-in local Semcod checks."""

import json
import subprocess

import pytest

from koru.cli_scan import scan_main
from koru.semcod_slm import collect, local
from koru.semcod_slm.audit import audit, import_evidence


def model_info(count=4_000_000_000):
    return {"model_info": {"general.parameter_count": count}, "capabilities": ["completion"]}


def reply(raw):
    return {"model": "tiny", "done": True, "message": {"content": raw}}


def evidence(tmp_path, rows):
    report = tmp_path / "report.json"
    report.write_text(json.dumps({"schema": "koru.semcod-evidence/v1", "results": rows}))
    return report


@pytest.mark.parametrize("count", [None, True, 0, -1, "4B", 8_000_000_001, 8_200_000_000])
def test_unverified_or_oversized_models_never_get_a_prompt(monkeypatch, count):
    def show(route, data):
        assert route == "/api/show"
        return model_info(count)

    monkeypatch.setattr(local, "post", show)
    with pytest.raises(ValueError):
        local.inspect_model("small:4b")


def test_boundary_and_remote_models(monkeypatch):
    monkeypatch.setattr(local, "post", lambda *a: model_info(8_000_000_000))
    assert local.inspect_model("tiny") == 8_000_000_000
    monkeypatch.setattr(local, "post", lambda *a: {**model_info(), "remote_host": "example.org"})
    with pytest.raises(ValueError):
        local.inspect_model("tiny")


@pytest.mark.parametrize("raw", ["{}", '{"id":true}', '{"id":-1}', '{"id":1}', '{"id":0,"command":"bad"}', "[]", ""])
def test_reject_invented_actions(monkeypatch, raw):
    monkeypatch.setattr(local, "post", lambda *a: reply(raw))
    with pytest.raises(ValueError):
        local.select("tiny", [{"category": "coverage", "counters": {"test_candidates": 4}}])


def test_cli_import_no_raw_source_or_ticket_writes(tmp_path, monkeypatch, capsys):
    report = evidence(tmp_path, [{"tool": "testwins", "checks": 3, "issues": 2}])
    calls = []

    def fake(route, body):
        calls.append(route)
        if route == "/api/show":
            return model_info()
        prompt = json.dumps(body)
        for word in ("testwins", str(tmp_path), "report.json"):
            assert word not in prompt
        assert body["stream"] is False
        return reply('{"id":0}')

    monkeypatch.setattr(local, "post", fake)
    monkeypatch.setattr(collect, "execute", lambda *args: pytest.fail("unexpected process"))
    args = ["--project", str(tmp_path), "--semcod-evidence", str(report), "--slm", "tiny", "--format", "json"]
    assert scan_main(args) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["gate"] == "failed" and data["advisor"]["first"] == 0
    assert data["suggestions"][0]["tool"] == "testwins"
    with pytest.raises(SystemExit):
        scan_main([*args, "--apply"])
    assert calls == ["/api/show", "/api/chat"]


def test_incomplete_measurement_preserves_findings(tmp_path, monkeypatch):
    report = evidence(tmp_path, [{"tool": "regix", "checks": 4, "issues": 1}])
    monkeypatch.setattr(local, "post", lambda *args: model_info(9_000_000_000))
    data = audit(tmp_path, tmp_path, [], False, report, "tiny")
    assert data["status"] == "partial"
    assert data["gate"] == "failed"
    assert data["advisor"]["status"] == "unavailable"
    assert len(data["suggestions"]) == 1


@pytest.mark.parametrize(
    "row",
    [
        {"tool": "../x", "checks": 1, "issues": 0},
        {"tool": "testql", "checks": False, "issues": 0},
        {"tool": "metrun", "checks": 2, "issues": -1},
        {"tool": "redup", "checks": 2, "issues": 0, "script": "ignored"},
    ],
)
def test_bad_import(tmp_path, row):
    with pytest.raises(ValueError):
        import_evidence(evidence(tmp_path, [row]))


def test_tools_confined_to_scope_and_separate_output(tmp_path, monkeypatch):
    folder = tmp_path / "space ; $()"
    folder.mkdir()

    def execute(argv, work):
        assert argv[1] == str(folder)
        assert not work.is_relative_to(folder)
        (work / "logic.json").write_text('{"statistics":{"files":2,"lines":4}}')
        return 0

    monkeypatch.setattr(collect, "execute", execute)
    result = collect.collect("code2logic", "/bin/tool", folder, tmp_path)
    assert result == {"status": "observed", "metrics": {"files": 2, "lines": 4}}
    with pytest.raises(ValueError):
        audit(folder, tmp_path, [], False, None, None)


@pytest.mark.parametrize("tool", ["redup", "testless", "testql", "docval", "regix", "code2llm", "vallm"])
def test_unreadable_report_is_not_success(tmp_path, tool):
    with pytest.raises((ValueError, TypeError, KeyError)):
        collect.metrics(tool, "no report", tmp_path, tmp_path)


def test_missing_timeout_and_failed_bins(tmp_path, monkeypatch):
    assert collect.collect("redup", None, tmp_path, tmp_path)["status"] == "missing"

    def timeout(*args):
        raise subprocess.TimeoutExpired("redup", 1)

    monkeypatch.setattr(collect, "execute", timeout)
    assert collect.collect("redup", "/bin/tool", tmp_path, tmp_path)["status"] == "timeout"
    monkeypatch.setattr(collect, "execute", lambda *a: 42)
    assert collect.collect("redup", "/bin/tool", tmp_path, tmp_path) == {"status": "failed", "exit_code": 42}


def test_gate_failures_are_measured_not_hidden(tmp_path, monkeypatch):
    def failed(argv, work):
        report = {"errors": 1, "warnings": 0, "violations": [{"metric": "mi", "severity": "error"}]}
        (work / "stdout").write_text(json.dumps(report))
        return 1

    monkeypatch.setattr(collect, "execute", failed)
    result = collect.collect("regix", "/bin/tool", tmp_path, tmp_path)
    assert result["metrics"]["errors"] == 1
    assert result["metrics"]["mi"] == 1


def test_real_cli_subprocess_without_model(tmp_path, monkeypatch, capsys):
    command = tmp_path / "testql"
    command.write_text("#!/bin/sh\necho 'Test Patterns Found: 5'\n")
    command.chmod(0o700)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert scan_main(["--project", str(tmp_path), "--semcod-tool", "testql", "--format", "json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["observations"][0]["metrics"] == {"test_patterns": 5}
    assert result["advisor"] == {"status": "off"}


def test_selected_checkout_is_not_an_exclusion(tmp_path):
    from koru.scan_todo import count_todo_markers_in_project

    project = tmp_path / ".worktrees" / "active"
    child = project / ".subactor"
    child.mkdir(parents=True)
    for folder in (child, project):
        (folder / "test.py").write_text("# TO" + "DO: marker\n")
    counts = count_todo_markers_in_project(project, min_per_file=1, use_rust_if_available=False)
    assert counts == {"test.py": 1}


def test_batching_does_not_discard_late_findings(monkeypatch):
    sizes = []

    def choose_last(model, rows):
        sizes.append(len(rows))
        return len(rows) - 1

    monkeypatch.setattr(local, "select", choose_last)
    assert local.prioritize("tiny", [{} for _ in range(26)]) == 25
    assert sizes == [12, 12, 2, 3]


def test_broken_shim_hides_private_stderr(tmp_path):
    shim = tmp_path / "broken"
    shim.write_text("#!/bin/sh\necho 'ModuleNotFoundError: private-path' >&2\nexit 1\n")
    shim.chmod(0o700)
    assert collect.collect("regix", str(shim), tmp_path, tmp_path) == {"status": "missing_dependency", "exit_code": 1}


def test_report_locations_reject_parent_escape(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    (tmp_path / "other.py").touch()
    with pytest.raises(ValueError):
        collect.location(source, "../other.py", tmp_path)


def test_empty_evidence_skips_inference(tmp_path, monkeypatch):
    report = evidence(tmp_path, [{"tool": "regix", "checks": 2, "issues": 0}])

    def show(route, data):
        assert route == "/api/show"
        return model_info()

    monkeypatch.setattr(local, "post", show)
    result = audit(tmp_path, tmp_path, [], False, report, "tiny")
    assert result["advisor"]["status"] == "no_candidates"
    assert result["gate"] == "no_failures_observed"


def test_every_registered_tool_can_contribute_evidence_without_execution(tmp_path, monkeypatch):
    from koru.semcod_tools import detect_semcod_tools

    tools = [item.id for item in detect_semcod_tools(tmp_path)]
    report = evidence(tmp_path, [{"tool": name, "checks": 2, "issues": 1} for name in tools])
    monkeypatch.setattr(collect, "execute", lambda *args: pytest.fail("unexpected process"))

    def choose_last(route, body):
        if route == "/api/show":
            return model_info()
        items = json.loads(body["messages"][1]["content"])
        assert 1 <= len(items) <= local.MAX_CANDIDATES
        assert all(set(item) == {"id", "category", "metrics"} for item in items)
        return reply(json.dumps({"id": items[-1]["id"]}))

    monkeypatch.setattr(local, "post", choose_last)
    result = audit(tmp_path, tmp_path, [], False, report, "tiny")
    assert result["gate"] == "failed"
    assert result["advisor"]["first"] == len(tools) - 1
    assert [row["tool"] for row in result["suggestions"]] == tools


def test_unavailable_check_cannot_erase_confirmed_failure(tmp_path, monkeypatch):
    report = evidence(tmp_path, [{"tool": "testwins", "checks": 1, "issues": 1}])
    monkeypatch.setattr(collect, "collect", lambda *args: {"status": "missing"})
    result = audit(tmp_path, tmp_path, ["regix"], False, report, None)
    assert (result["status"], result["gate"]) == ("partial", "failed")
