"""Planfile repair proposals use the ordinary scan admission and ticket producer."""

import json
from types import SimpleNamespace

import pytest
import yaml

from koru import scan
from koru.cli_scan import scan_main
from koru.semcod_slm import collect
from koru.semcod_slm.tickets import plan, proposals


def measured(tool="regix", **metrics):
    return {"tool": tool, "source": "cli", "status": "observed", "metrics": metrics}


def summary(*rows):
    return {"observations": list(rows), "status": "complete", "suggestions": [], "scope": ".", "advisor": {}}


def test_file_scope_and_untrusted_inputs(tmp_path):
    (tmp_path / "ok.py").touch()
    (tmp_path / ".env").touch()
    row = measured(errors=2, locations=[{"file": n} for n in ("ok.py", "ok.py", "../outside", ".env")])
    (item,) = proposals(tmp_path, summary(row, {**row, "source": "artifact"}, {**row, "source": "import"}))
    assert item.files == ("ok.py",)
    assert item.priority == "high"
    assert item.source_context["semcod"]["counters"] == {"errors": 2}
    assert proposals(tmp_path, summary(measured(errors=7)))[0].signal == item.signal


def test_model_reorders_only_existing_candidates_with_equal_priority(tmp_path):
    from koru.semcod_slm.audit import recommendations

    rows = [measured("testless", test_candidates=1), measured("sumd", issues=1), measured("redup", duplicates=1)]
    report = summary(*rows)
    report["suggestions"] = [recommendations(r["tool"], r["metrics"])[0] for r in rows]
    report["advisor"]["first"] = 2
    assert [s.labels[1] for s in proposals(tmp_path, report)] == ["sumd", "redup", "testless"]


def test_partial_scan_and_fleet_rejection_have_no_writes(tmp_path, monkeypatch):
    report = summary(measured(errors=1))
    monkeypatch.setattr(scan, "_apply_scan_suggestions", lambda *a, **kw: pytest.fail("unexpected write"))
    monkeypatch.setattr(scan, "scan_admission", lambda p: {"admit_new": False})
    assert plan(tmp_path, report, True, 1).skipped
    monkeypatch.setattr(scan, "scan_admission", lambda p: None)
    assert plan(tmp_path, {**report, "status": "partial"}, True, None).skipped
    assert not plan(tmp_path, report, True, 0).suggestions
    assert not (tmp_path / ".planfile").exists()


def test_fleet_admission_bounds_creation(tmp_path, monkeypatch):
    from koru.scan_types import ScanResult

    report = summary(measured(errors=1), measured("testless", test_candidates=2))
    monkeypatch.setattr(scan, "scan_admission", lambda p: {"admit_new": True})
    monkeypatch.setattr(
        scan, "_apply_scan_suggestions", lambda p, items, **kw: ScanResult(items, [i.title for i in items])
    )
    result = plan(tmp_path, report, True, None)
    assert len(result.applied) == len(result.skipped) == 1


def test_real_planfile_round_trip_and_duplicate(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("KORU_PLANFILE_SYNC", "0")
    monkeypatch.setenv("KORU_SCAN_EXECUTOR_KIND", "human")
    monkeypatch.setattr(scan, "scan_admission", lambda p: None)
    monkeypatch.setattr(collect, "collect", lambda *a: {"status": "observed", "metrics": {"issues": 1}})
    (tmp_path / "SUMD.md").write_text("# Test")
    args = ["--project", str(tmp_path), "--semcod-tool", "sumd", "--path", "SUMD.md", "--format", "json"]
    assert scan_main(args) == 1
    preview = json.loads(capsys.readouterr().out)["planfile"]
    assert not preview["applied"] and len(preview["suggestions"]) == 1
    path = tmp_path / ".planfile/sprints/current.yaml"
    assert not path.exists()
    for key in ("applied", "skipped_as_duplicate"):
        assert scan_main([*args, "--apply"]) == 1
        output = json.loads(capsys.readouterr().out)
        assert len(output["planfile"][key]) == 1
        assert output["gate"] == "failed"
    tickets = yaml.safe_load(path.read_text())["sprint"]["tickets"]
    assert len(tickets) == 1
    ticket = next(iter(tickets.values()))
    assert ticket["source"]["context"]["semcod"]["counters"] == {"issues": 1}
    assert ticket["files"] == ["SUMD.md"]


@pytest.mark.parametrize("extra", [["--semcod-evidence", "unknown"], ["--semcod-artifacts"], ["--limit", "-1"]])
def test_apply_rejects_mixed_sources_and_invalid_limit(tmp_path, extra):
    with pytest.raises(SystemExit):
        scan_main(["--project", str(tmp_path), "--semcod-tool", "regix", "--apply", *extra])


def test_queue_failure_is_not_a_pass(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(collect, "collect", lambda *a: {"status": "observed", "metrics": {"warnings": 1}})
    monkeypatch.setattr(scan, "scan_admission", lambda p: None)
    monkeypatch.setattr(scan, "_existing_scan_titles", lambda *a, **kw: set())
    monkeypatch.setattr(scan, "_create_ticket", lambda *a, **kw: SimpleNamespace(ok=False, detail="rejected"))
    assert scan_main(["--project", str(tmp_path), "--semcod-tool", "regix", "--format", "json", "--apply"]) == 2
    assert json.loads(capsys.readouterr().out)["planfile"]["skipped_create_failed"]


def test_planfile_symlink_cannot_redirect_writes(tmp_path, monkeypatch):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (tmp_path / ".planfile").symlink_to(elsewhere, target_is_directory=True)
    monkeypatch.setattr(scan, "scan_admission", lambda p: None)
    with pytest.raises(ValueError, match="write paths"):
        plan(tmp_path, summary(measured(errors=1)), True, 1)
    assert not list(elsewhere.iterdir())
