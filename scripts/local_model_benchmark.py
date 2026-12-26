#!/usr/bin/env python3
"""Compare local models on small lint repairs with results bound to exact conditions.

``run`` asks models on an Ollama server that is already running and stores their answers without a verdict.
``score`` judges stored answers in a separate step. It never executes them. It binds every result with
``standard/benchmark_binding.py`` of wellmanifest/uribench and shows how Koru would rank the models per case.

Loading a model can push another one out of the server's memory. Use a server that nobody else depends on.
A ranking is an observation: nothing is stored for routing and no execution is granted.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import io
import json
import re
import subprocess
import sys
import time
import tokenize
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from koru.queue.routing.bound_evidence import probe_from_binding_result
from koru.queue.routing.contracts import Candidate, Task, TaskClass, ToolClass
from koru.queue.routing.ranking import rank_candidates
from koru.queue.routing.uribench_client import validate_loopback_url

ANSWERS_SCHEMA = "koru.local-model-answers/v1"
RUNNER = "urn:uritime:runner:koru-local-models"
SCORER = "urn:uritime:verifier:koru-lint-structure"
EXIT_UNAVAILABLE = 75
OPTIONS = {"temperature": 0, "seed": 1, "num_predict": 2000, "num_ctx": 4096, "num_thread": 4, "num_gpu": 0}
QUESTION = "Which local model repairs a lint finding without another change?"
PROMPT = (
    "Fix these findings of ruff in the Python file below. Change nothing else. "
    "Answer with the complete file only.\n\n{finding}\n\n```python\n{source}```\n"
)
# name: (ruff finding, file as given, only accepted repair)
CASES = {
    "unused-import": (
        "unused-import.py:1:8: F401 [*] `os` imported but unused",
        "import os\n\n\ndef hello():\n    return 'world'\n",
        "def hello():\n    return 'world'\n",
    ),
    "one-of-two-imports": (
        "one-of-two-imports.py:2:8: F401 [*] `sys` imported but unused",
        "import json\nimport sys\n\n\ndef load(text):\n    return json.loads(text)\n",
        "import json\n\n\ndef load(text):\n    return json.loads(text)\n",
    ),
    "unused-from-name": (
        "unused-from-name.py:1:27: F401 [*] `pathlib.PurePath` imported but unused",
        "from pathlib import Path, PurePath\n\n\ndef name(value):\n    return Path(value).name\n",
        "from pathlib import Path\n\n\ndef name(value):\n    return Path(value).name\n",
    ),
    "empty-f-string": (
        "empty-f-string.py:2:12: F541 [*] f-string without any placeholders",
        "def label():\n    return f'ready'\n",
        "def label():\n    return 'ready'\n",
    ),
    "none-comparison": (
        "none-comparison.py:2:17: E711 Comparison to `None` should be `cond is None`",
        "def missing(value):\n    if value == None:\n        return True\n    return False\n",
        "def missing(value):\n    if value is None:\n        return True\n    return False\n",
    ),
    "unused-variable": (
        "unused-variable.py:2:5: F841 Local variable `count` is assigned to but never used",
        "def total(items):\n    count = 0\n    return sum(items)\n",
        "def total(items):\n    return sum(items)\n",
    ),
}


class Unavailable(RuntimeError):
    """The environment cannot give a comparable result, so the benchmark stops without one."""


def _call(base: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = None if payload is None else json.dumps(payload).encode()
    try:
        request = Request(base + path, data=data, headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=900) as reply:
            response = json.load(reply)
        if not isinstance(response, dict):
            raise Unavailable(f"{path}: expected an object")
        return response
    except (OSError, ValueError) as error:
        raise Unavailable(f"{path}: {error}") from error


def _model_entry(base: str, path: str, model: str) -> dict[str, Any] | None:
    models = _call(base, path).get("models")
    if not isinstance(models, list) or not all(isinstance(item, dict) for item in models):
        raise Unavailable(f"{path}: expected a model list")
    matches = [item for item in models if model in (item.get("name"), item.get("model"))]
    if not matches:
        return None
    entry = matches[0]
    if len(matches) != 1 or entry.get("name") != model or entry.get("model") != model:
        raise Unavailable(f"{path}: cannot confirm the identity of {model}")
    if entry.get("remote_host") or entry.get("remote_model"):
        raise Unavailable(f"{model} runs on a remote service")
    return entry


def _installed(base: str, model: str) -> str:
    entry = _model_entry(base, "/api/tags", model)
    if entry is None:
        raise Unavailable(f"{model} is not installed")
    digest = entry.get("digest")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise Unavailable(f"{model} has no valid installed digest")
    return digest


def _check_loaded(base: str, model: str, digest: str) -> None:
    entry = _model_entry(base, "/api/ps", model)
    if entry is None or entry.get("digest") != digest:
        raise Unavailable(f"{model} is not loaded with its installed digest")
    context = entry.get("context_length")
    if type(context) is not int or context != OPTIONS["num_ctx"]:
        raise Unavailable(f"{model} does not have the requested context length")
    vram = entry.get("size_vram")
    if type(vram) is not int or vram != 0:
        raise Unavailable(f"cannot confirm that {model} runs on the CPU only")


def harness_digest() -> str:
    return "sha256:" + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def run(base: str, models: list[str], revision: str) -> dict[str, Any]:
    """Ask every model every case, one after another."""
    digests = {model: _installed(base, model) for model in models}
    version = _call(base, "/api/version").get("version")
    if not isinstance(version, str) or not version.strip():
        raise Unavailable("cannot confirm the Ollama version")
    runs = []
    for model in models:
        warm = _model_entry(base, "/api/ps", model) is not None
        started = time.monotonic()
        load = _call(base, "/api/generate", {"model": model, "stream": False, "options": OPTIONS})
        cold = None if warm else round((time.monotonic() - started) * 1000)
        if load.get("model") != model or load.get("done") is not True or load.get("done_reason") != "load":
            raise Unavailable(f"cannot confirm the warmup of {model}")
        _check_loaded(base, model, digests[model])
        for name, (finding, source, _) in CASES.items():
            message = {"role": "user", "content": PROMPT.format(finding=finding, source=source)}
            started = time.monotonic()
            reply = _call(
                base,
                "/api/chat",
                {"model": model, "stream": False, "think": False, "messages": [message], "options": OPTIONS},
            )
            seconds = round(time.monotonic() - started, 2)
            if reply.get("model") != model:
                raise Unavailable(f"cannot confirm that {model} answered")
            # A reload between cases invalidates the run, including the last answer.
            _check_loaded(base, model, digests[model])
            runs.append(
                {
                    "case": name,
                    "requested": model,
                    "answered": reply.get("model"),
                    "installed_digest": digests[model],
                    "text": reply["message"]["content"],
                    "done": reply.get("done_reason"),
                    "tokens": reply.get("eval_count"),
                    "seconds": seconds,
                    "cold_ms": cold,
                }
            )
            print(model, name, runs[-1]["seconds"], file=sys.stderr, flush=True)
        if _installed(base, model) != digests[model]:
            raise Unavailable(f"{model} changed during the run")
    return {
        "schema": ANSWERS_SCHEMA,
        "source_revision": revision,
        "harness_digest": harness_digest(),
        "environment": {"server": f"ollama {version}", "device": "cpu", "options": OPTIONS},
        "runs": runs,
    }


def extract_code(text: str) -> str:
    """Return the answer: the text after the reasoning, or its only code block."""
    text = text.rsplit("</think>", 1)[-1]
    blocks = re.findall(r"```(?:python)?\n(.*?)```", text, re.DOTALL)
    return blocks[0] if len(blocks) == 1 else text


def structure(code: str) -> tuple[str, list[str]] | None:
    """Syntax tree and comments. Spacing and quotes do not count, a commented-out line does."""
    try:
        tree = ast.dump(ast.parse(code))
        tokens = list(tokenize.generate_tokens(io.StringIO(code).readline))
    except (SyntaxError, ValueError, tokenize.TokenError):
        return None
    return tree, [token.string for token in tokens if token.type == tokenize.COMMENT]


def _findings(code: str) -> int:
    command = ["ruff", "check", "--isolated", "--select", "F,E711", "--output-format", "json", "--no-cache", "-"]
    try:
        return len(json.loads(subprocess.run(command, input=code, text=True, capture_output=True, timeout=30).stdout))
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        raise Unavailable(f"ruff: {error}") from error


def load_contract(uribench: Path) -> Any:
    path = uribench / "standard" / "benchmark_binding.py"
    if not path.is_file():
        raise Unavailable(f"{path} is missing")
    spec = importlib.util.spec_from_file_location("uribench_benchmark_binding", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _expected(answers: dict[str, Any], name: str, contract: Any) -> dict[str, str]:
    finding, source, accepted = CASES[name]
    return {
        "scope": "scope://github.com/semcod/koru/routing",
        "source_revision": answers["source_revision"],
        "gap": "urn:uritime:gap:local-model-lint-repair",
        "gap_digest": contract.digest(QUESTION),
        "case_digest": contract.digest([source, accepted]),
        "context_digest": contract.digest(PROMPT.format(finding=finding, source=source)),
        "environment_digest": contract.digest(answers["environment"]),
        "harness_digest": answers["harness_digest"],
    }


def _assess(item: dict[str, Any], expected: dict[str, str], contract: Any) -> dict[str, Any]:
    _, source, accepted = CASES[item["case"]]
    code = extract_code(item["text"])
    parsed = structure(code)
    fixed = parsed is not None and parsed == structure(accepted)
    record = {
        "schema": contract.RECORD_SCHEMA,
        "authority": contract.AUTHORITY,
        "grants_execution_authority": False,
        "run_id": f"{item['case']}-{item['requested']}",
        "repository": "semcod/koru",
        "ticket_id": "bench-adopt-01",
        "paradigm": "local-model",
        "model": item["answered"],
        "git_head": expected["source_revision"],
        "verdict": "fixed" if fixed else "not_fixed",
        "quality_score": 100 if fixed else 0,
        "cost_usd": 0.0,  # no paid service: remote models are refused
        "duration_s": item["seconds"],
        "complexity_smuggled": False if fixed else None,
        "ruff_delta": None if parsed is None else _findings(code) - _findings(source),
    }
    binding = {
        "schema": contract.BINDING_SCHEMA,
        "authority": contract.AUTHORITY,
        "record_digest": contract.digest(record),
        "conditions": expected,
        "model": {
            "requested": item["requested"],
            "answered": item["answered"],
            "installed_digest": f"sha256:{item['installed_digest']}",
        },
        "timing_ms": {"cold_load": item["cold_ms"], "warm": round(item["seconds"] * 1000)},
        "evidence": "urn:uritime:evidence:" + contract.digest(item).removeprefix("sha256:"),
        "producer": RUNNER,
        "verified_by": SCORER,
    }
    return contract.assess(record, binding, expected, [SCORER])


def score(answers: dict[str, Any], contract: Any) -> list[dict[str, Any]]:
    """Judge all answers and show Koru's choice for each case."""
    if answers.get("schema") != ANSWERS_SCHEMA:
        raise ValueError(f"expected {ANSWERS_SCHEMA}")
    if answers["harness_digest"] != harness_digest():
        raise ValueError("the answers were made with another version of this script")
    models = list(dict.fromkeys(item["requested"] for item in answers["runs"]))
    if sorted((item["requested"], item["case"]) for item in answers["runs"]) != sorted(
        (model, name) for model in models for name in CASES
    ):
        raise ValueError("every model needs exactly one answer per case")
    task = Task(TaskClass.SIMPLE, "ruff", "local-model-benchmark")
    candidates = [Candidate(m, ToolClass.API, "ollama", "loopback", m, frozenset({task.key}), model=m) for m in models]
    report = []
    for name in CASES:
        expected = _expected(answers, name, contract)
        evidence, results = {}, {}
        for item in (item for item in answers["runs"] if item["case"] == name):
            result = _assess(item, expected, contract)
            evidence[item["requested"]] = probe_from_binding_result(
                result,
                model=item["requested"],
                conditions_digest=contract.digest(expected),
                duration_ms=round(item["seconds"] * 1000),
            )
            measured = {key: item[key] for key in ("seconds", "tokens", "done")}
            results[item["requested"]] = {"status": result["status"], **measured}
        decision = rank_candidates(task, candidates, evidence)
        chosen = None if decision.low_confidence or decision.candidate is None else decision.candidate.id
        report.append({"case": name, "results": results, "chosen": chosen})
    return report


def _revision() -> str:
    root = Path(__file__).resolve().parents[1]

    def git(*args: str) -> str:
        command = ["git", "-C", str(root), *args]
        return subprocess.run(command, text=True, capture_output=True, check=True).stdout.strip()

    if git("status", "--porcelain", "--untracked-files=no"):
        raise Unavailable("the checkout has uncommitted changes, so its revision does not describe the code")
    return git("rev-parse", "HEAD")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    run_parser = commands.add_parser("run", help="ask the models and store their answers")
    run_parser.add_argument("--url", required=True, help="loopback URL of a running Ollama server")
    run_parser.add_argument("--output", type=Path, required=True)
    run_parser.add_argument("models", nargs="+")
    score_parser = commands.add_parser("score", help="judge stored answers")
    score_parser.add_argument("--uribench", type=Path, required=True, help="checkout of wellmanifest/uribench")
    score_parser.add_argument("answers", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            base = validate_loopback_url(args.url)
            if base is None or len(set(args.models)) != len(args.models):
                raise ValueError("a loopback URL and different models are required")
            args.output.write_text(json.dumps(run(base, args.models, _revision()), indent=1) + "\n", encoding="utf-8")
        else:
            answers = json.loads(args.answers.read_text(encoding="utf-8"))
            print(json.dumps(score(answers, load_contract(args.uribench)), indent=1))
    except Unavailable as error:
        print(f"unavailable: {error}", file=sys.stderr)
        return EXIT_UNAVAILABLE
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
