#!/usr/bin/python3
"""Native queue transport through an independently accepted OpenCode gateway.

The gateway is a fixed, digest-pinned executable, never a command supplied by
a ticket. Its runtime projection must match the independent controller's live
authority reference. Workspace admission alone cannot authorize a transport.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

if __name__ != "__main__":
    from koru.queue.types import LlmRunResult
    from koru.repository_admission import AdmissionClient, AdmissionUnavailable

PROFILE_ENV = "KORU_OPENCODE_PROFILE"
PIN_ENV = "KORU_OPENCODE_PROFILE_SHA256"
SCHEMA = "koru.opencode-transport-profile/v1"
LIMIT = 1_048_576
SHA256 = re.compile(r"^[a-f0-9]{64}$")
SESSION = re.compile(r"^ses_[A-Za-z0-9_-]{1,128}$")


class TransportDenied(ValueError):
    """A bounded diagnostic which contains no credentials or raw model data."""


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise TransportDenied("duplicate_profile_field")
        result[key] = value
    return result


def _document(raw: bytes) -> dict:
    if len(raw) > LIMIT:
        raise TransportDenied("transport_document_too_large")
    try:
        value = json.loads(raw, object_pairs_hook=_pairs)
    except (ValueError, UnicodeError) as exc:
        raise TransportDenied("invalid_transport_document") from exc
    if not isinstance(value, dict):
        raise TransportDenied("invalid_transport_document")
    return value


def _read(path: Path) -> bytes:
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise TransportDenied("transport_document_too_large")
    return raw


def _safe_path(value: str) -> Path:
    path = Path(value)
    if (not path.is_absolute() or str(path) != value or ".." in path.parts
            or any(part.is_symlink() for part in (path, *path.parents))):
        raise TransportDenied("noncanonical_transport_path")
    return path


def _external(value: str, primary: Path) -> Path:
    path = _safe_path(value)
    if path.is_relative_to(primary):
        raise TransportDenied("transport_authority_inside_checkout")
    return path


def runtime_digest(runtime: dict) -> str:
    """Bind execution details without a circular profile/intent hash."""
    raw = json.dumps(runtime, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def _session(request: dict, runtime: dict) -> str | None:
    value = request.get("session_id")
    if value is not None and (not isinstance(value, str) or not SESSION.fullmatch(value)
                              or value not in runtime["resume_sessions"]):
        raise TransportDenied("unadmitted_opencode_session")
    return value


def _model(request: dict) -> str | None:
    task = request.get("task") or {}
    if not isinstance(task, dict):
        raise TransportDenied("invalid_opencode_task")
    task_inputs = task.get("inputs") or {}
    if not isinstance(task_inputs, dict):
        raise TransportDenied("invalid_opencode_task")
    nested = task_inputs.get("llm_model")
    direct = request.get("model")
    if direct is not None and nested is not None and direct != nested:
        raise TransportDenied("conflicting_opencode_models")
    return direct if direct is not None else nested


def _admitted(request: dict, project: Path) -> dict:
    profile_path = os.environ.get(PROFILE_ENV)
    pin = os.environ.get(PIN_ENV, "")
    if not profile_path or not SHA256.fullmatch(pin):
        raise TransportDenied("missing_protected_opencode_profile")
    profile_file = _safe_path(profile_path)
    raw = _read(profile_file)
    if hashlib.sha256(raw).hexdigest() != pin:
        raise TransportDenied("opencode_profile_pin_mismatch")
    profile = _document(raw)
    if set(profile) != {"schema", "runtime", "admission"} or profile["schema"] != SCHEMA:
        raise TransportDenied("invalid_opencode_profile")
    runtime, admission = profile["runtime"], profile["admission"]
    if (not isinstance(runtime, dict) or set(runtime) != {
            "primary", "workspace", "host", "model", "model_digest", "command",
            "executable_sha256", "timeout_seconds", "expires_at", "resume_sessions"}
            or not isinstance(admission, dict) or set(admission) != {
                "client", "client_sha256", "request", "receipt"}):
        raise TransportDenied("invalid_opencode_profile")
    primary = _safe_path(runtime["primary"])
    _external(profile_path, primary)
    workspace = _safe_path(runtime["workspace"])
    if workspace != project.absolute():
        raise TransportDenied("opencode_workspace_mismatch")
    command = runtime["command"]
    if (not isinstance(command, list) or not 1 <= len(command) <= 64
            or any(not isinstance(arg, str) or not arg or len(arg) > 4096
                   or any(ord(c) < 32 for c in arg) for arg in command)
            or not isinstance(runtime["model"], str)
            or not re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._:-]{1,128}", runtime["model"])
            or not isinstance(runtime["host"], str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,254}", runtime["host"])
            or not SHA256.fullmatch(runtime["model_digest"])
            or not SHA256.fullmatch(runtime["executable_sha256"])
            or type(runtime["timeout_seconds"]) is not int
            or not 1 <= runtime["timeout_seconds"] <= 600
            or not isinstance(runtime["resume_sessions"], list)
            or len(runtime["resume_sessions"]) > 64
            or any(not isinstance(s, str) or not SESSION.fullmatch(s)
                   for s in runtime["resume_sessions"])):
        raise TransportDenied("invalid_opencode_runtime")
    expiry = datetime.fromisoformat(runtime["expires_at"])
    if expiry.tzinfo is None or expiry.astimezone(UTC) <= datetime.now(UTC):
        raise TransportDenied("opencode_runtime_expired")
    if _model(request) != runtime["model"]:
        raise TransportDenied("opencode_model_mismatch")
    _session(request, runtime)
    executable = _external(command[0], primary)
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise TransportDenied("opencode_executable_unavailable")
    with executable.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != runtime["executable_sha256"]:
            raise TransportDenied("opencode_executable_changed")
    binding = admission["request"]
    if not isinstance(binding, dict) or not re.fullmatch(r"ticket-[0-9]{3,}", binding.get("ticketId", "")):
        raise TransportDenied("invalid_opencode_admission")
    if workspace != primary / ".worktrees" / binding.get("worktreeId", ""):
        raise TransportDenied("opencode_workspace_mismatch")
    client_path = _external(admission["client"], primary)
    receipt = _document(_read(_external(admission["receipt"], primary)))
    client = AdmissionClient(client_path, admission["client_sha256"], primary)
    # A cached receipt and local profile never grant execution.
    # The independent endpoint must accept the exact current intent and fence.
    result = client.check(binding, receipt)
    if result.get("authorizationGranted") is not True or "workspace_write" not in result.get("capabilities", []):
        raise TransportDenied("opencode_workspace_not_admitted")
    expected_authority = "policy:opencode-runtime/" + runtime_digest(runtime)
    if result.get("authorityRef") != expected_authority:
        raise TransportDenied("opencode_runtime_not_independently_admitted")
    admission_expiry = datetime.fromisoformat(result["admissionExpiresAt"])
    if admission_expiry.tzinfo is None or expiry > admission_expiry:
        raise TransportDenied("opencode_runtime_exceeds_admission")
    return profile


def preflight(request: dict, project: Path) -> tuple[bool, str]:
    try:
        _admitted(request, project)
        return True, "protected_opencode_transport_ready"
    except TransportDenied as exc:
        return False, str(exc)
    except (AdmissionUnavailable, OSError, TypeError, KeyError, ValueError):
        return False, "protected_opencode_transport_unavailable"


def run(request: dict[str, Any], project: Path) -> LlmRunResult:
    try:
        profile = _admitted(request, project)
        runtime = profile["runtime"]
        prompt = request.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt.encode()) > LIMIT:
            raise TransportDenied("invalid_opencode_prompt")
        payload = {"schema": "koru.opencode-gateway-request/v1", "prompt": prompt,
                   "model": runtime["model"], "session_id": _session(request, runtime)}
        # Spool process output privately instead of keeping an unbounded
        # vendor stream in memory; only a bounded response is consumed.
        with (tempfile.TemporaryDirectory(prefix="koru-opencode-gateway-") as directory,
              tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr):
            # Execute a private verified copy, so a gateway replacement during
            # the controller round trip cannot change the admitted executable.
            executable = Path(directory) / "gateway"
            shutil.copyfile(runtime["command"][0], executable)
            with executable.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != runtime["executable_sha256"]:
                    raise TransportDenied("opencode_executable_changed")
            executable.chmod(0o700)
            completed = subprocess.run(
                [str(executable), *runtime["command"][1:]], cwd=project, input=json.dumps(payload),
                text=True, stdout=stdout, stderr=stderr, check=False, shell=False,
                timeout=runtime["timeout_seconds"],
                env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
                     PROFILE_ENV: os.environ[PROFILE_ENV], PIN_ENV: os.environ[PIN_ENV]},
            )
            if completed.returncode:
                raise TransportDenied("opencode_gateway_failed")
            stdout.seek(0)
            result = _document(stdout.read(LIMIT + 1))
        if (set(result) != {"schema", "text", "model", "model_digest", "host", "session_id"}
                or result["schema"] != "koru.opencode-gateway-response/v1"
                or any(result[key] != runtime[key] for key in ("model", "model_digest", "host"))
                or not isinstance(result["text"], str) or not result["text"].strip()
                or not isinstance(result["session_id"], str) or not SESSION.fullmatch(result["session_id"])
                or (payload["session_id"] is not None and result["session_id"] != payload["session_id"])):
            raise TransportDenied("opencode_gateway_identity_mismatch")
        return LlmRunResult(0, result["text"], "", 0, runtime["model"], {}, {
            "transport": "opencode", "host": runtime["host"],
            "model_digest": runtime["model_digest"], "session_id": result["session_id"],
        })
    except subprocess.TimeoutExpired:
        diagnostic = "opencode_gateway_timeout"
    except (TransportDenied, AdmissionUnavailable, OSError, TypeError, KeyError, ValueError):
        diagnostic = "opencode_transport_refused"
    return LlmRunResult(1, "", f"[{diagnostic}] OpenCode execution unavailable", 0, "", {},
                        {"diagnostic_code": diagnostic})


# The deployment copies this exact file into an external executable artifact.
# The gateway CLI uses only the standard library, with no source checkout or
# Python path inherited by the isolated vendor process.
REMOTE_GATEWAY = r'''
import datetime, fcntl, hashlib, json, os, shutil, signal, sqlite3, subprocess, sys, uuid
import urllib.request
from contextlib import closing
from pathlib import Path

data = json.load(sys.stdin)
config, request = data['config'], data['request']
base = Path.home() / '.local/state/uncrash-qualification'
def safe(raw):
    p = Path(raw)
    assert p.is_absolute() and str(p) == raw and '..' not in p.parts
    assert p.is_relative_to(base) and p != base
    assert not any(x.is_symlink() for x in (p, *p.parents))
    return p
def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()
def backup_session(database, snapshot):
    # sqlite3's transaction context does not close connections. Finalize WAL
    # into a standalone file and close both connections before recording hash.
    with closing(sqlite3.connect('file:' + str(database) + '?mode=ro', uri=True)) as source:
        with closing(sqlite3.connect(str(snapshot))) as target:
            source.backup(target)
            target.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            assert target.execute('PRAGMA journal_mode=DELETE').fetchone()[0] == 'delete'
    return digest(snapshot)
def call(argv, **kwargs):
    return subprocess.run(argv, capture_output=True, text=True, check=True, **kwargs)
root = safe(config['remote_root'])
binary = safe(config['remote_binary'])
snapshot = safe(config['source_snapshot'])
assert digest(binary) == config['binary_sha256']
assert digest(snapshot) == config['snapshot_sha256']
model_provider, model_name = config['model'].split('/', 1)
def db_info(path, session):
    with sqlite3.connect('file:' + str(path) + '?mode=ro', uri=True) as db:
        assert db.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
        row = db.execute('SELECT model FROM session WHERE id=?', (session,)).fetchone()
        assert row is not None
        actual = json.loads(row[0])
        assert actual['id'] == model_name and actual['providerID'] == model_provider
        return db.execute('SELECT count(*) FROM message WHERE session_id=?', (session,)).fetchone()[0]
db_info(snapshot, config['source_session'])
with sqlite3.connect('file:' + str(snapshot) + '?mode=ro', uri=True) as db:
    assert db.execute('SELECT count(*) FROM session').fetchone()[0] == 1
with urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=5) as response:
    models = json.load(response)['models']
assert any(m.get('name', m.get('model')) == model_name and m['digest'] == config['model_digest'] for m in models)
metadata = {k: config[k] for k in ('model', 'model_digest', 'binary_sha256', 'snapshot_sha256', 'source_session')}
if not root.exists():
    root.mkdir(parents=True, mode=0o700)
    (root / 'owner.json').write_text(json.dumps(metadata))
assert json.loads(safe(str(root / 'owner.json')).read_text()) == metadata
assert root.stat().st_uid == os.getuid() and not root.stat().st_mode & 0o077
lock = (root / 'gateway.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
home = safe(str(root / 'home'))
database = safe(str(home / '.local/share/opencode/opencode.db'))
if not database.exists():
    database.parent.mkdir(parents=True, mode=0o700)
    shutil.copyfile(snapshot, database)
work = safe(str(root / 'work'))
work.mkdir(exist_ok=True)
private_binary = safe(str(root / 'opencode'))
if not private_binary.exists():
    shutil.copyfile(binary, private_binary)
    private_binary.chmod(0o700)
assert digest(private_binary) == config['binary_sha256']
session = request['session_id']
if session:
    db_info(database, session)
vendor_config = {
    'model': config['model'], 'small_model': config['model'],
    'enabled_providers': [model_provider], 'plugin': [], 'lsp': False,
    'permission': {'*': 'deny'}, 'provider': {model_provider: {
        'npm': '@ai-sdk/openai-compatible',
        'options': {'baseURL': 'http://127.0.0.1:11434/v1', 'timeout': 180000},
        'models': {model_name: {'name': model_name, 'limit': {'context': 16384, 'output': 384},
                              'options': {'reasoningEffort': 'none', 'temperature': 0}}}}}
}
name = 'koru-ticket446-' + uuid.uuid4().hex[:16]
label = 'koru.qualification=' + root.name
args = ['docker', 'run', '--pull=never', '--read-only', '--cap-drop=ALL',
        '--security-opt=no-new-privileges', '--user=' + str(os.getuid()) + ':' + str(os.getgid()),
        '--pids-limit=128', '--memory=1g', '--cpus=2', '--label', label, '--name', name,
        '--network=host', '--tmpfs=/tmp:rw,nosuid,nodev,size=256m', '--workdir=/work',
        '--mount', 'type=bind,src=' + str(private_binary) + ',dst=/opt/opencode,readonly',
        '--mount', 'type=bind,src=' + str(home) + ',dst=/home/tom',
        '--mount', 'type=bind,src=' + str(work) + ',dst=/work,readonly',
        '--env=HOME=/home/tom', '--env=LANG=C.UTF-8', '--env=TERM=dumb',
        '--env=OPENCODE_DISABLE_AUTOUPDATE=true', '--env=OPENCODE_DISABLE_SHARE=true',
        '--env=OPENCODE_DISABLE_LSP_DOWNLOAD=true', '--env=OPENCODE_DISABLE_MODELS_FETCH=true',
        '--env=OPENCODE_CONFIG_CONTENT=' + json.dumps(vendor_config),
        '--entrypoint=/opt/opencode', config['image'], 'run', '--format', 'json', '--model', config['model']]
if session:
    args += ['--session', session]
args += ['--', request['prompt']]
def terminate(signum, frame):
    raise SystemExit(128 + signum)
signal.signal(signal.SIGTERM, terminate)
signal.signal(signal.SIGINT, terminate)
try:
    output = call(args, stdin=subprocess.DEVNULL, timeout=210)
    assert len(output.stdout.encode()) <= 1048576
    events = [json.loads(line) for line in output.stdout.splitlines() if line.strip()]
    assert events and not any(e.get('type') in ('tool_use', 'error') for e in events)
    sessions = {e['sessionID'] for e in events if e.get('sessionID')}
    assert len(sessions) == 1
    actual_session = sessions.pop()
    assert not session or actual_session == session
    text = ''.join(e.get('part', {}).get('text', '') for e in events if e.get('type') == 'text')
    assert text.strip()
    count = db_info(database, actual_session)
    snapshot_sha256 = backup_session(database, root / 'last-session.sqlite')
    (root / 'last-events.jsonl').write_text(output.stdout)
    (root / 'last-session.json').write_text(json.dumps({'session_id': actual_session, 'messages': count,
        'snapshot_sha256': snapshot_sha256, 'model': config['model']}))
    print(json.dumps({'schema': 'koru.opencode-gateway-response/v1', 'text': text,
          'model': config['model'], 'model_digest': config['model_digest'],
          'host': config['host'], 'session_id': actual_session}))
finally:
    found = subprocess.run(['docker', 'inspect', '--format={{json .Config.Labels}}', name],
                           capture_output=True, text=True, timeout=10)
    if found.returncode == 0:
        assert json.loads(found.stdout).get('koru.qualification') == root.name
        subprocess.run(['docker', 'stop', '--time=3', name], capture_output=True, timeout=15)
        subprocess.run(['docker', 'rm', name], capture_output=True, timeout=15)
'''


def gateway_main(argv=None) -> int:
    """Pinned standalone SSH/Docker gateway for owned analytical sessions."""
    import argparse

    parser = argparse.ArgumentParser(description=gateway_main.__doc__)
    for name in ("ssh-target", "host", "remote-root", "remote-binary", "binary-sha256",
                 "source-snapshot", "snapshot-sha256", "source-session", "model", "model-digest", "image"):
        parser.add_argument("--" + name, required=True)
    args = vars(parser.parse_args(argv))
    if __name__ == "__main__":
        try:
            from koru.repository_admission import AdmissionClient as _Client
            from koru.repository_admission import AdmissionUnavailable as _Unavailable

            globals().update(AdmissionClient=_Client, AdmissionUnavailable=_Unavailable)
        except ImportError:
            print("opencode_gateway_unavailable", file=sys.stderr)
            return 1
    try:
        request = _document(sys.stdin.buffer.read(LIMIT + 1))
        if (set(request) != {"schema", "prompt", "model", "session_id"}
                or request["schema"] != "koru.opencode-gateway-request/v1"
                or request["model"] != args["model"]
                or not isinstance(request["prompt"], str) or not request["prompt"].strip()
                or (request["session_id"] is not None and not SESSION.fullmatch(request["session_id"]))
                or not re.fullmatch(r"[a-zA-Z0-9._-]+@[a-zA-Z0-9._-]+", args["ssh_target"])
                or any(not SHA256.fullmatch(args[key]) for key in ("binary_sha256", "snapshot_sha256", "model_digest"))
                or not re.fullmatch(r"sha256:[a-f0-9]{64}", args["image"])
                or not SESSION.fullmatch(args["source_session"])):
            raise TransportDenied("invalid_opencode_gateway_request")
        profile = _admitted(request, Path.cwd())
        if list(sys.argv[1:] if argv is None else argv) != profile["runtime"]["command"][1:]:
            raise TransportDenied("opencode_gateway_command_mismatch")
        command = ["/usr/bin/ssh", "-T", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes",
                   args["ssh_target"], shlex.join(["/usr/bin/python3", "-c", REMOTE_GATEWAY])]
        result = subprocess.run(command, input=json.dumps({"config": args, "request": request}),
                                capture_output=True, text=True, check=False, timeout=260)
        if result.returncode or len(result.stdout.encode()) > LIMIT:
            raise TransportDenied("opencode_remote_gateway_failed")
        response = _document(result.stdout.encode())
        if response.get("schema") != "koru.opencode-gateway-response/v1":
            raise TransportDenied("invalid_opencode_gateway_response")
        print(json.dumps(response))
        return 0
    except (TransportDenied, AdmissionUnavailable, OSError, TypeError, KeyError, ValueError,
            ImportError, subprocess.TimeoutExpired):
        print("opencode_gateway_unavailable", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(gateway_main())
