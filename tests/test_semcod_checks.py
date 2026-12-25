"""Contract checks for the four additional local Semcod commands."""

import json

import pytest

from koru.semcod_slm import collect, structured
from koruapi.semcod_execute import dispatch


def queue(root):
    counts = dict.fromkeys(("open", "in_progress", "blocked", "done", "review", "failed", "canceled", "excluded"), 0)
    counts.update(total_scanned=1, open=1, executable=1)
    return {
        "schema": "planfile.executable-queue/v1",
        "project_dir": str(root),
        "sprint": "all",
        "queue": None,
        "counts": counts,
        "candidates": [{"name": "PRIVATE", "description": "sensitive"}],
    }


@pytest.mark.parametrize("value", ["unknown", True, 2, -1])
def test_bad_queue_counts(tmp_path, value):
    q = queue(tmp_path)
    q["counts"]["open"] = value
    with pytest.raises(ValueError):
        structured.queue_totals(json.dumps(q), tmp_path)


def test_wrong_queue_source(tmp_path):
    with pytest.raises(ValueError):
        structured.queue_totals(json.dumps(queue(tmp_path.parent)), tmp_path)


def test_queue_read_only_argv_and_no_ticket_content(tmp_path, monkeypatch):
    cfg = tmp_path / ".planfile"
    cfg.mkdir()
    (cfg / "config.yaml").touch()
    binary = tmp_path / "planfile"
    binary.touch()
    binary.chmod(0o700)
    monkeypatch.setenv("KORU_PLANFILE_CMD", str(binary))

    def run(argv, work):
        assert argv == [
            str(binary),
            "executable-queue",
            "--project",
            str(tmp_path),
            "--sprint",
            "all",
            "--format",
            "json",
        ]
        (work / "stdout").write_text(json.dumps(queue(tmp_path)))
        return 0

    monkeypatch.setattr(collect, "execute", run)
    result = dispatch(tmp_path, {"query": "sprawdź planfile"})
    assert result["success"] and "PRIVATE" not in json.dumps(result)
    assert result["data"]["result"]["observation"]["metrics"]["executable"] == 1
    monkeypatch.setenv("KORU_PLANFILE_CMD", str(binary) + " --other")
    assert not dispatch(tmp_path, {"query": "check planfile"})["success"]


def test_old_planfile_version(tmp_path, monkeypatch):
    monkeypatch.delenv("KORU_PLANFILE_CMD", raising=False)
    (tmp_path / ".planfile").mkdir()
    (tmp_path / ".planfile/config.yaml").touch()

    def old(argv, work):
        (work / "stderr").write_text("No such command 'executable-queue'.")
        return 2

    monkeypatch.setattr(collect, "execute", old)
    assert collect.collect("planfile", "planfile", tmp_path, tmp_path)["status"] == "unsupported_version"


@pytest.mark.parametrize("tool", ["testwins", "sumd", "mdflow", "pyqual"])
def test_empty_output_is_never_validation(tool, tmp_path):
    with pytest.raises((KeyError, ValueError)):
        collect.metrics(tool, "", tmp_path, tmp_path)


def test_sumd_negative_validation_and_process_error_are_distinct(tmp_path, monkeypatch):
    source = tmp_path / "SUMD.md"
    source.touch()
    error = "❌ Validation failed:\n  - Missing required section: Interfaces\n"

    def validate(argv, work):
        assert argv[1:] == ["validate", str(source)]
        (work / "stderr").write_text(error)
        return 1

    monkeypatch.setattr(collect, "execute", validate)
    observed = collect.collect("sumd", "sumd", tmp_path, tmp_path)
    assert observed == {"status": "observed", "metrics": {"issues": 1}}
    error = "unexpected"
    assert collect.collect("sumd", "sumd", tmp_path, tmp_path) == {"status": "invalid_report"}


def test_only_read_selected_config(tmp_path, monkeypatch):
    source = tmp_path / "ui.yaml"
    source.touch()

    def validate(argv, work):
        assert argv[1:] == ["validate", "--config", str(source)]
        (work / "stdout").write_text(json.dumps({"valid": True, "config": str(source)}))
        return 0

    monkeypatch.setattr(collect, "execute", validate)
    assert collect.collect("testwins", "testwins", source, tmp_path)["metrics"]["config_valid"] == 1
    with pytest.raises(ValueError):
        structured.configuration("testwins", '{"valid":true,"config":"other"}', source)


def test_default_child_symlink_cannot_escape_scope(tmp_path, monkeypatch):
    sub = tmp_path / "sub"
    sub.mkdir()
    (tmp_path / "README.md").touch()
    (sub / "README.md").symlink_to(tmp_path / "README.md")
    monkeypatch.setattr(collect, "execute", lambda *a: pytest.fail("escaped scope"))
    assert collect.collect("mdflow", "mdflow", sub, tmp_path)["status"] == "invalid_report"


def test_mdflow_discards_source_text():
    raw = "Headings: 3\nCode blocks: 1\nLinks: 2 (1 internal, 1 external)\n"
    assert structured.markdown_totals(raw) == {"headings": 3, "code_blocks": 1, "links": 2}
    with pytest.raises(ValueError):
        structured.markdown_totals(raw * 2)


def test_unknown_severity_cannot_mask_a_gate_failure(tmp_path):
    raw = json.dumps({"errors": 0, "warnings": 1, "violations": [{"metric": "cc", "severity": "unknown"}]})
    with pytest.raises(ValueError):
        collect.metrics("regix", raw, tmp_path, tmp_path)
