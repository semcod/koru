"""Local model benchmark script (ticket-539, bench-adopt-01). No model is used here."""
from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "local_model_benchmark.py"
_spec = importlib.util.spec_from_file_location("local_model_benchmark", SCRIPT)
bench = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bench)

REVISION = "1" * 40
DIGEST = "a" * 64


class _Ollama(BaseHTTPRequestHandler):
    """The part of the Ollama API that the script uses."""

    def _reply(self, value) -> None:
        body = json.dumps(value).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        state = self.server.state
        if self.path == "/api/tags":
            state["tags"] += 1
            digest = "b" * 64 if state["changes"] and state["tags"] > 2 else DIGEST
            models = [{"name": name, "model": name, "digest": digest, **state["extra"]} for name in ("good", "lazy")]
            self._reply({"models": models})
        elif self.path == "/api/ps":
            models = [
                {"name": name, "model": name, "digest": DIGEST, "size_vram": state["vram"], "context_length": 4096}
                for name in state["loaded"]
            ]
            self._reply({"models": models})
        else:
            self._reply({"version": "test"})

    def do_POST(self) -> None:
        state = self.server.state
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        state["posts"].append(self.path)
        state["loaded"].add(payload["model"])
        if self.path == "/api/generate":
            self._reply({"model": payload["model"], "done": True, "done_reason": "load"})
            return
        prompt = payload["messages"][0]["content"]
        source, accepted = next((case[1], case[2]) for case in bench.CASES.values() if case[1] in prompt)
        text = f"```python\n{accepted if payload['model'] == 'good' else source}```"
        reply = {"model": payload["model"], "message": {"content": text}, "done_reason": "stop", "eval_count": 5}
        self._reply(reply)

    def log_message(self, *args) -> None:
        pass


@pytest.fixture
def ollama():
    server = HTTPServer(("127.0.0.1", 0), _Ollama)
    server.state = {"tags": 0, "changes": False, "extra": {}, "vram": 0, "loaded": set(), "posts": []}
    threading.Thread(target=server.serve_forever, daemon=True).start()
    server.url = f"http://127.0.0.1:{server.server_port}"
    yield server
    server.shutdown()
    server.server_close()


class _Contract:
    """Stand-in with the result shape of wellmanifest/uribench."""

    RECORD_SCHEMA = "record"
    BINDING_SCHEMA = "binding"
    AUTHORITY = "observation_only_no_execution_grant"

    @staticmethod
    def digest(value) -> str:
        import hashlib

        return "sha256:" + hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

    @classmethod
    def assess(cls, record, binding, expected, accepted):
        assert binding["conditions"] == expected
        assert binding["producer"] != binding["verified_by"] and binding["verified_by"] in accepted
        same = binding["model"]["answered"] == binding["model"]["requested"]
        status = "model_substituted" if not same else "eligible"
        if same and record["verdict"] != "fixed":
            status = "quality_gate_failed"
        good = status == "eligible"
        return {
            "schema": "wellmanifest.uribench/binding-result/v1",
            "authority": cls.AUTHORITY,
            "grants_execution_authority": False,
            "status": status,
            "detail": None,
            "record_digest": cls.digest(record),
            "conditions_digest": cls.digest(expected),
            "model": binding["model"] if good else None,
            "quality_score": record["quality_score"] if good else None,
            "cost_usd": record["cost_usd"] if good else None,
        }


@pytest.fixture
def answers(ollama):
    return bench.run(ollama.url, ["lazy", "good"], REVISION)


@pytest.fixture
def no_ruff(monkeypatch):
    monkeypatch.setattr(bench, "_findings", lambda code: 0)


def test_run_stores_answers_without_a_verdict(answers) -> None:
    assert len(answers["runs"]) == 2 * len(bench.CASES)
    assert answers["source_revision"] == REVISION
    assert {item["installed_digest"] for item in answers["runs"]} == {DIGEST}
    assert not {"verdict", "quality_score", "status"} & set(answers["runs"][0])


def test_only_the_repairing_model_becomes_evidence(answers, no_ruff) -> None:
    for row in bench.score(answers, _Contract):
        assert row["chosen"] == "good"
        assert row["results"]["lazy"]["status"] == "quality_gate_failed"


def test_another_model_or_no_repair_gives_no_choice(answers, no_ruff) -> None:
    for item in answers["runs"]:
        if item["requested"] == "good":
            item["answered"] = "lazy"
    assert {row["chosen"] for row in bench.score(answers, _Contract)} == {None}


def test_a_model_that_was_loaded_before_has_no_cold_time(ollama) -> None:
    ollama.state["loaded"].add("good")
    runs = bench.run(ollama.url, ["good", "lazy"], REVISION)["runs"]
    assert {item["cold_ms"] for item in runs if item["requested"] == "good"} == {None}
    assert None not in {item["cold_ms"] for item in runs if item["requested"] == "lazy"}


@pytest.mark.parametrize(
    ("models", "state", "message"),
    [
        (["missing"], {}, "not installed"),
        (["good"], {"extra": {"remote_host": "https://example.com"}}, "remote service"),
        (["good"], {"vram": 1}, "CPU only"),
        (["good"], {"changes": True, "tags": 1}, "changed during the run"),
    ],
)
def test_an_unsuitable_environment_stops_the_run(ollama, models, state, message) -> None:
    ollama.state.update(state)
    with pytest.raises(bench.Unavailable, match=message):
        bench.run(ollama.url, models, REVISION)


def test_remote_and_missing_models_are_refused_before_any_request(ollama) -> None:
    for models in (["good", "missing"], ["missing"]):
        with pytest.raises(bench.Unavailable):
            bench.run(ollama.url, models, REVISION)
    assert ollama.state["posts"] == []


@pytest.mark.parametrize(
    ("endpoint", "field", "value"),
    [
        ("tags", "model", "lazy"),
        ("tags", "digest", None),
        ("tags", "digest", "z" * 64),
        ("version", "version", None),
        ("generate", "model", None),
        ("generate", "model", "lazy"),
        ("generate", "done", False),
        ("generate", "done_reason", "stop"),
        ("ps", "model", "lazy"),
        ("ps", "digest", None),
        ("ps", "digest", "b" * 64),
        ("ps", "context_length", None),
        ("ps", "context_length", 8192),
        ("ps", "size_vram", None),
        ("ps", "size_vram", False),
    ],
)
def test_unproven_model_stops_before_chat(ollama, monkeypatch, tmp_path, endpoint, field, value) -> None:
    call = bench._call

    def incomplete(base, path, payload=None):
        response = call(base, path, payload)
        if path == f"/api/{endpoint}" and (endpoint != "ps" or response["models"]):
            entry = response["models"][0] if endpoint in {"tags", "ps"} else response
            if value is None:
                del entry[field]
            else:
                entry[field] = value
        return response

    monkeypatch.setattr(bench, "_call", incomplete)
    monkeypatch.setattr(bench, "_revision", lambda: REVISION)
    output = tmp_path / "answers.json"
    assert bench.main(["run", "--url", ollama.url, "--output", str(output), "good"]) == bench.EXIT_UNAVAILABLE
    assert ollama.state["posts"] == ([] if endpoint in {"tags", "version"} else ["/api/generate"])
    assert not output.exists()


@pytest.mark.parametrize("change", ["duplicate", "reloaded", "substituted"])
def test_ambiguous_or_changed_process_stops_further_prompts(ollama, monkeypatch, change) -> None:
    call = bench._call

    def drift(base, path, payload=None):
        response = call(base, path, payload)
        if path == "/api/ps" and response["models"]:
            if change == "duplicate":
                response["models"] *= 2
            elif change == "reloaded" and "/api/chat" in ollama.state["posts"]:
                response["models"][0]["digest"] = "b" * 64
        elif path == "/api/chat" and change == "substituted":
            response["model"] = "lazy"
        return response

    monkeypatch.setattr(bench, "_call", drift)
    with pytest.raises(bench.Unavailable):
        bench.run(ollama.url, ["good"], REVISION)
    assert ollama.state["posts"].count("/api/chat") == (0 if change == "duplicate" else 1)


def test_unavailable_server_writes_nothing(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(bench, "_revision", lambda: REVISION)
    output = tmp_path / "answers.json"
    assert bench.main(["run", "--url", "http://127.0.0.1:9", "--output", str(output), "good"]) == 75
    assert not output.exists()
    assert "unavailable" in capsys.readouterr().err


@pytest.mark.parametrize(
    "arguments",
    [["--url", "http://192.0.2.1:11434", "a"], ["--url", "http://127.0.0.1:9", "a", "a"]],
)
def test_other_hosts_and_repeated_models_are_refused(tmp_path, arguments) -> None:
    output = tmp_path / "answers.json"
    assert bench.main(["run", "--output", str(output), *arguments]) == 1
    assert not output.exists()


@pytest.mark.parametrize("change", ["schema", "harness", "missing", "duplicate"])
def test_incomplete_or_foreign_answers_are_refused(answers, no_ruff, change) -> None:
    broken = copy.deepcopy(answers)
    if change == "schema":
        broken["schema"] = "other"
    elif change == "harness":
        broken["harness_digest"] = "sha256:" + "0" * 64
    elif change == "missing":
        broken["runs"].pop()
    else:
        broken["runs"].append(broken["runs"][0])
    with pytest.raises(ValueError):
        bench.score(broken, _Contract)


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("```python\nx = 1\n```", "x = 1\n"),
        ("x = 1\n", "x = 1\n"),
        ("```python\nold\n``` thinking </think>\n```python\nx = 1\n```", "x = 1\n"),
        ("thinking </think>x = 1", "x = 1"),
    ],
)
def test_reasoning_is_not_part_of_the_answer(text, code) -> None:
    assert bench.extract_code(text) == code


def test_structure_ignores_spacing_but_not_comments() -> None:
    accepted = bench.CASES["unused-import"][2]
    assert bench.structure('def hello():\n  return "world"') == bench.structure(accepted)
    assert bench.structure("# import os\n" + accepted) != bench.structure(accepted)
    assert bench.structure("We are given a file") is None


def test_findings_are_counted_from_the_ruff_report(monkeypatch) -> None:
    def fake_run(command, **options):
        assert command[:2] == ["ruff", "check"] and "--isolated" in command
        return subprocess.CompletedProcess(command, 1, stdout=json.dumps([{}] * options["input"].count("import")))

    monkeypatch.setattr(bench.subprocess, "run", fake_run)
    assert bench._findings("import a\nimport b\n") == 2
    assert bench._findings("x = 1\n") == 0


def test_missing_ruff_is_unavailable(monkeypatch) -> None:
    monkeypatch.setenv("PATH", "")
    with pytest.raises(bench.Unavailable, match="ruff"):
        bench._findings("x = 1\n")


def test_missing_contract_is_unavailable(tmp_path) -> None:
    with pytest.raises(bench.Unavailable):
        bench.load_contract(tmp_path)
