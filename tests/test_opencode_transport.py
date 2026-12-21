"""Bounded native transport fixtures; no real model or protected service."""

from __future__ import annotations

import ast
import hashlib
import io
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from planfile import Planfile

from koru.queue import opencode_transport as transport
from koru.queue import runners
from koru.queue.runner import run_next_planfile_task
from koru.repository_admission import AdmissionUnavailable


def test_gateway_backup_hash_is_stable_after_wal_finalization(tmp_path):
    tree = ast.parse(transport.REMOTE_GATEWAY)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name in {"digest", "backup_session"}]
    namespace = {"sqlite3": sqlite3, "hashlib": hashlib, "closing": closing}
    exec(compile(ast.Module(body=functions, type_ignores=[]), "gateway-backup", "exec"), namespace)
    database = tmp_path / "live.sqlite"
    snapshot = tmp_path / "snapshot.sqlite"
    with closing(sqlite3.connect(database)) as live:
        live.execute("PRAGMA journal_mode=WAL")
        live.execute("CREATE TABLE messages (text TEXT)")
        for count in (1, 2):
            live.execute("INSERT INTO messages VALUES (?)", (f"message {count}",))
            live.commit()
            pin = namespace["backup_session"](database, snapshot)
            assert hashlib.sha256(snapshot.read_bytes()).hexdigest() == pin
            assert not snapshot.with_name(snapshot.name + "-wal").exists()
            with closing(sqlite3.connect(f"file:{snapshot}?mode=ro", uri=True)) as restored:
                assert restored.execute("PRAGMA quick_check").fetchone()[0] == "ok"
                assert restored.execute("SELECT count(*) FROM messages").fetchone()[0] == count
            assert hashlib.sha256(snapshot.read_bytes()).hexdigest() == pin


@pytest.fixture
def admitted(tmp_path, monkeypatch):
    primary = tmp_path / "primary"
    workspace = primary / ".worktrees" / "ticket-001--fixture"
    folder = workspace / "project" / "ticket-001"
    folder.mkdir(parents=True)
    gateway = tmp_path / "gateway"
    response = {"schema": "koru.opencode-gateway-response/v1", "text": "fixture reply",
                "model": "minis-qwen38/qwen3.8:27b", "model_digest": "a" * 64,
                "host": "minis", "session_id": "ses_fixture"}
    gateway.write_text("#!/usr/bin/python3\nimport json,sys\nfrom pathlib import Path\nrequest=json.load(sys.stdin)\n"
                       + "Path(" + repr(str(gateway.with_suffix('.request.json')))
                       + ").write_text(json.dumps(request))\n"
                       + "response=" + repr(response) + "\n"
                       + "response['text']=request['prompt']\nprint(json.dumps(response))\n")
    gateway.chmod(0o700)
    client = tmp_path / "client.json"
    client.write_text("{}")
    receipt = tmp_path / "receipt.json"
    receipt.write_text("{}")
    profile_path = tmp_path / "profile.json"
    runtime = {
        "primary": str(primary), "workspace": str(workspace), "host": "minis",
        "model": response["model"], "model_digest": response["model_digest"],
        "command": [str(gateway)], "executable_sha256": hashlib.sha256(gateway.read_bytes()).hexdigest(),
        "timeout_seconds": 5, "expires_at": (datetime.now(UTC) + timedelta(minutes=10)).isoformat(),
        "resume_sessions": ["ses_fixture"],
    }
    profile = {"schema": transport.SCHEMA, "runtime": runtime, "admission": {
        "client": str(client), "client_sha256": "b" * 64,
        "receipt": str(receipt), "request": {"ticketId": "ticket-001", "worktreeId": workspace.name},
    }}
    calls = []
    runtime_accepted = True

    class Client:
        def __init__(self, *args):
            pass

        def check(self, request, receipt):
            calls.append((request, receipt))
            authority = "policy:opencode-runtime/" + transport.runtime_digest(runtime)
            return {"authorizationGranted": True, "capabilities": ["workspace_write"],
                    "authorityRef": authority if runtime_accepted else "policy:workspace-only",
                    "admissionExpiresAt": runtime["expires_at"]}

    monkeypatch.setattr(transport, "AdmissionClient", Client)

    def save(*, accept_runtime=True):
        nonlocal runtime_accepted
        runtime_accepted = accept_runtime
        raw = json.dumps(profile).encode()
        profile_path.write_bytes(raw)
        monkeypatch.setenv(transport.PROFILE_ENV, str(profile_path))
        monkeypatch.setenv(transport.PIN_ENV, hashlib.sha256(raw).hexdigest())
        tags = ["opencode-runtime-sha256:" + transport.runtime_digest(runtime)] if accept_runtime else []
        (folder / "intent.json").write_text(json.dumps({"delivery": {"architecture": {"interfaceChanges": tags}}}))

    save()
    request = {"provider": "opencode", "model": runtime["model"], "prompt": "fixture prompt"}
    return workspace, profile, profile_path, request, calls, save


def test_native_transport_pinned_gateway_and_live_check(admitted):
    project, _, _, request, calls, _ = admitted
    assert transport.preflight(request, project)[0]
    result = runners.run_llm_request(request, project)
    assert result.returncode == 0
    assert result.stdout == request["prompt"]
    assert result.model == request["model"]
    assert result.raw["host"] == "minis"
    assert result.raw["session_id"] == "ses_fixture"
    assert len(calls) == 3


def test_resume_preserves_session(admitted):
    project, _, _, request, _, _ = admitted
    result = transport.run({**request, "session_id": "ses_fixture"}, project)
    assert result.returncode == 0
    assert result.raw["session_id"] == "ses_fixture"


@pytest.mark.parametrize("mutation", [
    "missing_pin", "changed_profile", "expired", "wrong_model", "wrong_workspace",
    "changed_executable", "runtime_not_accepted", "wrong_session", "symlink", "bad_timeout",
    "conflicting_model", "malformed_task", "nonexecutable",
])
def test_refusal_precedes_gateway(admitted, monkeypatch, mutation):
    project, profile, path, request, _, save = admitted
    runtime = profile["runtime"]
    if mutation == "missing_pin":
        monkeypatch.delenv(transport.PIN_ENV)
    elif mutation == "changed_profile":
        path.write_text("{}")
    elif mutation == "expired":
        runtime["expires_at"] = "2020-01-01T00:00:00Z"
        save()
    elif mutation == "wrong_model":
        request["model"] = "ollama/different"
    elif mutation == "wrong_workspace":
        project = project.parent
    elif mutation == "changed_executable":
        Path(runtime["command"][0]).write_text("changed")
    elif mutation == "runtime_not_accepted":
        save(accept_runtime=False)
    elif mutation == "wrong_session":
        request["session_id"] = "ses_someone_else"
    elif mutation == "symlink":
        link = path.with_name("profile-link.json")
        link.symlink_to(path)
        monkeypatch.setenv(transport.PROFILE_ENV, str(link))
    elif mutation == "bad_timeout":
        runtime["timeout_seconds"] = True
        save()
    elif mutation == "conflicting_model":
        request["task"] = {"inputs": {"llm_model": "other/model"}}
    elif mutation == "malformed_task":
        request["task"] = "invalid"
    elif mutation == "nonexecutable":
        Path(runtime["command"][0]).chmod(0o600)
    monkeypatch.setattr(transport.subprocess, "run", lambda *a, **k: pytest.fail("Gateway must not start"))
    assert not transport.preflight(request, project)[0]
    assert transport.run(request, project).returncode == 1


def test_live_controller_refusal_cannot_be_replaced_by_cached_profile(admitted, monkeypatch):
    project, _, _, request, _, _ = admitted

    class RefusingClient:
        def __init__(self, *args):
            pass

        def check(self, *args):
            raise AdmissionUnavailable("stale fence")

    monkeypatch.setattr(transport, "AdmissionClient", RefusingClient)
    monkeypatch.setattr(transport.subprocess, "run", lambda *a, **k: pytest.fail("Gateway must not start"))
    assert not transport.preflight(request, project)[0]
    assert transport.run(request, project).returncode == 1


@pytest.mark.parametrize("field,value", [("model", "other/model"), ("model_digest", "b" * 64),
                                        ("host", "other-host"), ("session_id", "ses_wrong")])
def test_gateway_identity_mismatch_is_failure(admitted, field, value):
    project, profile, _, request, _, save = admitted
    gateway = Path(profile["runtime"]["command"][0])
    code = gateway.read_text().replace(
        "print(json.dumps(response))", f"response[{field!r}]={value!r}\nprint(json.dumps(response))",
    )
    gateway.write_text(code)
    profile["runtime"]["executable_sha256"] = hashlib.sha256(gateway.read_bytes()).hexdigest()
    save()
    result = transport.run({**request, "session_id": "ses_fixture"}, project)
    assert result.returncode == 1
    assert result.stdout == ""


def test_prompt_is_data_and_cannot_choose_command(admitted):
    project, _, _, request, _, _ = admitted
    prompt = "$(touch /tmp/not-a-command); `uname`; quote'\nsecond line"
    result = transport.run({**request, "prompt": prompt, "command": ["ignored"]}, project)
    assert result.returncode == 0
    assert result.stdout == prompt


def test_no_central_fallback_for_admitted_gateway_failure(admitted, monkeypatch):
    project, _, _, request, _, _ = admitted
    monkeypatch.setattr(runners, "run_subllm_messages", lambda *a, **k: pytest.fail("No central fallback"))
    monkeypatch.setattr(transport, "run", lambda *a, **k: transport.LlmRunResult(1, "", "failed", 0, "", {}, {}))
    assert runners.run_llm_request(request, project).returncode == 1


def test_actual_native_queue_uses_gateway_without_central_preflight(admitted, monkeypatch):
    project, profile, _, request, calls, _ = admitted
    monkeypatch.setenv("KORU_PLANFILE_CMD", f"{sys.executable} -m planfile.cli")
    monkeypatch.setenv("KORU_PLANFILE_SYNC", "0")
    monkeypatch.delenv("CURRENT_GOAL", raising=False)
    monkeypatch.delenv("PLANFILE_NO_AUTONOMY_FILTER", raising=False)
    monkeypatch.setattr("koru.queue.runner.preflight_llm_request",
                        lambda *a, **k: pytest.fail("OpenCode must not probe central SubLLM"))
    store = Planfile(str(project))
    ticket = store.create_ticket(
        "owned analytical gateway fixture", executor={"kind": "llm", "mode": "automatic"},
        labels=["opencode-session:ses_fixture"],
        inputs={"prompt": request["prompt"], "provider": "opencode", "llm_model": request["model"],
                "patch_mode": False, "expect_files_changed": False},
    )
    assert Planfile(str(project)).get_ticket(ticket.id).labels == ["opencode-session:ses_fixture"]
    outcome = run_next_planfile_task(project=project, target_ticket_id=ticket.id)
    assert outcome.status == "completed"
    assert outcome.stdout == request["prompt"]
    assert len(calls) == 3
    gateway_request = Path(profile["runtime"]["command"][0]).with_suffix(".request.json")
    assert json.loads(gateway_request.read_text())["session_id"] == "ses_fixture"
    restored = Planfile(str(project)).get_ticket(ticket.id)
    evidence = "\n".join(restored.outputs.notes)
    if "KORU-OPENCODE-SESSION" not in evidence:
        artifacts = list((project / ".planfile" / ".koru" / "runs").rglob("*.txt"))
        evidence += "\n".join(path.read_text() for path in artifacts)
    assert "KORU-OPENCODE-SESSION" in evidence
    assert "ses_fixture" in evidence


@pytest.mark.parametrize("labels", [
    ["opencode-session:ses_other"], ["opencode-session:"],
    ["opencode-session:ses_fixture", "opencode-session:ses_fixture"],
    ["opencode-session:ses_fixture", "opencode-session:ses_other"],
])
def test_native_resume_labels_refuse_before_claim(admitted, monkeypatch, labels):
    project, profile, _, request, calls, _ = admitted
    monkeypatch.setenv("KORU_PLANFILE_CMD", f"{sys.executable} -m planfile.cli")
    monkeypatch.setenv("KORU_PLANFILE_SYNC", "0")
    monkeypatch.delenv("CURRENT_GOAL", raising=False)
    monkeypatch.delenv("PLANFILE_NO_AUTONOMY_FILTER", raising=False)
    store = Planfile(str(project))
    ticket = store.create_ticket(
        "invalid resume request", labels=labels,
        executor={"kind": "llm", "mode": "automatic"},
        inputs={"prompt": request["prompt"], "provider": "opencode",
                "llm_model": request["model"], "patch_mode": False, "expect_files_changed": False},
    )
    before = Planfile(str(project)).get_ticket(ticket.id).model_dump(mode="json")
    outcome = run_next_planfile_task(project=project, target_ticket_id=ticket.id)
    assert outcome.status == "infrastructure_error"
    assert "unadmitted_opencode_session" in outcome.message
    assert Planfile(str(project)).get_ticket(ticket.id).model_dump(mode="json") == before
    assert calls == []
    assert not Path(profile["runtime"]["command"][0]).with_suffix(".request.json").exists()


def test_unaccepted_runtime_keeps_native_queue_attempt_zero(admitted, monkeypatch):
    project, _, _, request, _, save = admitted
    save(accept_runtime=False)
    monkeypatch.setenv("KORU_PLANFILE_CMD", f"{sys.executable} -m planfile.cli")
    monkeypatch.setenv("KORU_PLANFILE_SYNC", "0")
    store = Planfile(str(project))
    ticket = store.create_ticket(
        "unaccepted runtime fixture", executor={"kind": "llm", "mode": "automatic"},
        inputs={"prompt": request["prompt"], "provider": "opencode", "llm_model": request["model"],
                "patch_mode": False, "expect_files_changed": False},
    )
    before = store.get_ticket(ticket.id).model_dump(mode="json")
    outcome = run_next_planfile_task(project=project, target_ticket_id=ticket.id)
    assert outcome.status == "infrastructure_error"
    assert "shell_provider_not_admitted" in outcome.message
    assert Planfile(str(project)).get_ticket(ticket.id).model_dump(mode="json") == before


def test_gateway_replacement_during_admission_is_not_executed(admitted, monkeypatch):
    project, profile, _, request, _, _ = admitted
    original_client = transport.AdmissionClient

    class ReplacingClient(original_client):
        def check(self, *args):
            response = super().check(*args)
            Path(profile["runtime"]["command"][0]).write_text("replaced after hash check")
            return response

    monkeypatch.setattr(transport, "AdmissionClient", ReplacingClient)
    monkeypatch.setattr(transport.subprocess, "run", lambda *a, **k: pytest.fail("Changed gateway must not run"))
    assert transport.run(request, project).returncode == 1


def test_gateway_response_is_bounded(admitted):
    project, profile, _, request, _, save = admitted
    gateway = Path(profile["runtime"]["command"][0])
    gateway.write_text("#!/usr/bin/python3\nprint('x' * 1048577)\n")
    profile["runtime"]["executable_sha256"] = hashlib.sha256(gateway.read_bytes()).hexdigest()
    save()
    assert transport.run(request, project).returncode == 1


def test_gateway_timeout_is_explicit_and_has_no_model_reply(admitted, monkeypatch):
    project, _, _, request, _, _ = admitted

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    monkeypatch.setattr(transport.subprocess, "run", timeout)
    result = transport.run(request, project)
    assert result.returncode == 1
    assert result.raw["diagnostic_code"] == "opencode_gateway_timeout"
    assert result.stdout == ""


def _gateway_args(profile):
    runtime = profile["runtime"]
    values = {
        "ssh-target": "tom@minis", "host": runtime["host"],
        "remote-root": "/home/tom/.local/state/uncrash-qualification/fixture",
        "remote-binary": "/home/tom/.local/state/uncrash-qualification/source/opencode",
        "binary-sha256": "b" * 64,
        "source-snapshot": "/home/tom/.local/state/uncrash-qualification/source/session.sqlite",
        "snapshot-sha256": "c" * 64, "source-session": "ses_fixture",
        "model": runtime["model"], "model-digest": runtime["model_digest"], "image": "sha256:" + "d" * 64,
    }
    return [part for key, value in values.items() for part in ("--" + key, value)]


def test_real_gateway_protocol_keeps_prompt_out_of_ssh_command(admitted, monkeypatch, capsys):
    project, profile, _, request, _, save = admitted
    args = _gateway_args(profile)
    profile["runtime"]["command"] += args
    save()
    monkeypatch.chdir(project)
    payload = {"schema": "koru.opencode-gateway-request/v1", "prompt": "quote'; $(danger)\nline",
               "model": request["model"], "session_id": "ses_fixture"}
    monkeypatch.setattr(transport.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(json.dumps(payload).encode())))
    calls = []
    response = {"schema": "koru.opencode-gateway-response/v1", "text": "reply", "host": "minis",
                "model": request["model"], "model_digest": "a" * 64, "session_id": "ses_fixture"}

    def ssh(command, **kwargs):
        calls.append((command, kwargs))
        return SimpleNamespace(returncode=0, stdout=json.dumps(response))

    monkeypatch.setattr(transport.subprocess, "run", ssh)
    assert transport.gateway_main(args) == 0
    command, kwargs = calls[0]
    assert command[:2] == ["/usr/bin/ssh", "-T"]
    assert "-oStrictHostKeyChecking=yes" in command
    assert payload["prompt"] not in " ".join(command)
    assert json.loads(kwargs["input"])["request"] == payload
    assert json.loads(capsys.readouterr().out) == response


def test_standalone_gateway_still_requires_runtime_authority(admitted, monkeypatch):
    project, profile, _, request, _, save = admitted
    args = _gateway_args(profile)
    profile["runtime"]["command"] += args
    save(accept_runtime=False)
    monkeypatch.chdir(project)
    payload = {"schema": "koru.opencode-gateway-request/v1", "prompt": "test",
               "model": request["model"], "session_id": None}
    monkeypatch.setattr(transport.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(json.dumps(payload).encode())))
    monkeypatch.setattr(transport.subprocess, "run", lambda *a, **k: pytest.fail("No SSH before admission"))
    assert transport.gateway_main(args) == 1


def test_gateway_rejects_ssh_target_injection(admitted, monkeypatch):
    _, profile, _, request, _, _ = admitted
    args = _gateway_args(profile)
    args[1] = "tom@minis; injected"
    payload = {"schema": "koru.opencode-gateway-request/v1", "prompt": "test",
               "model": request["model"], "session_id": None}
    monkeypatch.setattr(transport.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(json.dumps(payload).encode())))
    monkeypatch.setattr(transport.subprocess, "run", lambda *a, **k: pytest.fail("No SSH on invalid target"))
    assert transport.gateway_main(args) == 1


def test_copied_gateway_can_show_help_without_package_dependencies(tmp_path):
    copied = tmp_path / "gateway.py"
    copied.write_bytes(Path(transport.__file__).read_bytes())
    copied.chmod(0o700)
    result = subprocess.run([str(copied), "--help"], capture_output=True, text=True,
                            env={"PATH": "/usr/bin:/bin"}, timeout=5)
    assert result.returncode == 0
    assert "--ssh-target" in result.stdout


def test_remote_gateway_source_is_syntactically_valid():
    compile(transport.REMOTE_GATEWAY, "<owned-remote-gateway>", "exec")
