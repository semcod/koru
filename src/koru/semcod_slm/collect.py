"""Local Semcod analyzers. Only the adapter chooses commands and arguments."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import tempfile
from pathlib import Path

from . import command, structured, target
from .structured import MAX_BYTES as MAX_BYTES
from .structured import location as location
from .structured import number as number
from .structured import read as read

TIMEOUT = 60


def _regix(data: dict, path: Path, project: Path) -> dict:
    """Check both severity totals and only return actionable error locations."""
    errors, warnings = number(data["errors"]), number(data["warnings"])
    violations = data["violations"]
    if not isinstance(violations, list) or len(violations) != errors + warnings:
        raise ValueError("Inconsistent gate report")
    failed = [v for v in violations if v["severity"] == "error"]
    if len(failed) != errors or sum(v["severity"] == "warning" for v in violations) != warnings:
        raise ValueError("Inconsistent severity counts")
    keys = ("docstring_coverage", "mi", "cc")
    result = {key: sum(v["metric"] == key for v in failed) for key in keys}
    return {
        **result,
        "errors": errors,
        "warnings": warnings,
        "locations": _error_locations(failed, keys, path, project),
    }


def _error_locations(rows: list, keys: tuple, path: Path, project: Path) -> list:
    """Retain at most 24 scoped locations for known metric categories."""
    return [
        {"file": location(path, v["file"], project), "metric": v["metric"]}
        for v in rows
        if v.get("file") and v["metric"] in keys
    ][:24]


def _code2llm(data: dict, path: Path, project: Path) -> dict:
    """Rank functions by complexity and keep three examples."""
    functions = data["functions"]
    if not isinstance(functions, dict) or not isinstance(data["smells"], list):
        raise ValueError("missing complexity data")
    rows = sorted(
        ((number(f["complexity"]["cyclomatic_complexity"]), f) for f in functions.values()),
        key=lambda row: row[0],
        reverse=True,
    )
    return {
        "functions": len(rows),
        "smells": len(data["smells"]),
        "max_cc": rows[0][0] if rows else 0,
        "locations": [
            {"file": location(path, f["file"], project), "line": number(f["line"]), "cc": cc} for cc, f in rows[:3]
        ],
    }


def _redup(data: dict, path: Path, project: Path) -> dict:
    """Extract duplicate counts and representative fragment pairs."""
    summary = data["summary"]
    return {
        "duplicates": number(summary["total_groups"]),
        "actionable": number(summary["actionable_groups"]),
        "recoverable_lines": number(summary["total_saved_lines"]),
        "locations": [
            {"file": location(path, item["file"], project), "line": number(item["line_start"])}
            for group in data["groups"][:3]
            for item in group["fragments"][:2]
        ],
    }


def metrics(tool: str, raw: str, path: Path, project: Path) -> dict:
    """Decode an analyzer result into local locations and numeric counters."""
    if tool in {"testwins", "pyqual", "sumd"}:
        return structured.configuration(tool, raw, path)
    if tool == "planfile":
        return structured.queue_totals(raw, path)
    if tool == "mdflow":
        return structured.markdown_totals(raw)
    if tool in ("testless", "testql"):
        return structured.test_summary(tool, raw)
    return _analysis(tool, raw, path, project)


def _analysis(tool: str, raw: str, path: Path, project: Path) -> dict:
    """Extract metrics from source analyzer JSON reports."""
    # Vallm may emit a human-readable banner before the JSON document.
    if tool == "vallm":
        raw = raw[raw.index("{") :]
    data = json.loads(raw)
    reader = {"regix": _regix, "code2llm": _code2llm, "redup": _redup}.get(tool)
    if reader:
        return reader(data, path, project)
    if tool == "code2logic":
        return {key: number(data["statistics"][key]) for key in ("files", "lines")}
    if tool == "docval":
        return {
            key: number(data["summary"][key])
            for key in (
                "files_scanned",
                "chunks_invalid",
                "chunks_outdated",
                "chunks_duplicate",
                "chunks_orphaned",
                "chunks_empty",
            )
        }
    if tool == "vallm" and data["verdict"] in ("pass", "fail") and isinstance(data["issues"], list):
        return {"syntax_error": int(data["verdict"] == "fail"), "issues": len(data["issues"])}
    raise ValueError("unsupported report")


def execute(argv: list[str], work: Path) -> int:
    """Run one installed analyzer and stop its process group on timeout."""
    env = {**os.environ, "AUTO_UPGRADE": "0", "NO_AUTOUPDATE": "1", "NO_COLOR": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    with (work / "stdout").open("wb") as stream, (work / "stderr").open("wb") as errors:
        with subprocess.Popen(
            argv,
            cwd=work,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=stream,
            stderr=errors,
            start_new_session=True,
        ) as process:
            try:
                return process.wait(timeout=TIMEOUT)
            except BaseException:
                if os.name == "posix":
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                else:
                    process.kill()
                raise


def _diagnostic(tool: str, code: int, work: Path) -> dict | None:
    """Distinguish unavailable executables from known negative validator results."""
    if code and (work / "stderr").exists():
        with (work / "stderr").open("rb") as stream:
            err = stream.read(8192)
            if tool == "planfile" and b"No such command 'executable-queue'" in err:
                return {
                    "status": "unsupported_version",
                    "exit_code": code,
                    "requires": "planfile executable-queue",
                    "setting": "KORU_PLANFILE_CMD",
                }
            if b"ModuleNotFoundError:" in err:
                return {"status": "missing_dependency", "exit_code": code}
    if tool == "sumd" and code == 1:
        return {"status": "observed", "metrics": structured.sumd_issues(read(work / "stderr"))}
    return None


def _result(tool: str, code: int, work: Path, report: str, path: Path, project: Path) -> dict:
    """Distinguish incomplete runs from analyzers with a nonzero finding status."""
    diagnostic = _diagnostic(tool, code, work)
    if diagnostic is not None:
        return diagnostic
    # Regix and Vallm use exit 1 both for findings and for runtime failures.
    # Accept that status only if a parsed report corroborates the failure.
    if code and not (code == 1 and tool in ("regix", "vallm")):
        return {"status": "failed", "exit_code": code}
    if code and not (work / report).stat().st_size:
        return {"status": "failed", "exit_code": code}
    result = metrics(tool, read(work / report), path, project)
    if code and not (result.get("errors") or result.get("syntax_error")):
        return {"status": "failed", "exit_code": code}
    return {"status": "observed", "metrics": result}


def _configured_cli(binary: str) -> bool:
    """Disallow shell syntax, extra arguments and project-relative executables."""
    path = Path(binary)
    return path.is_absolute() and path.name == "planfile" and path.is_file() and os.access(path, os.X_OK)


def collect(tool: str, binary: str | None, scope: Path, project: Path) -> dict:
    """Report availability, failure or measured results for a single tool."""
    path = target(tool, scope)
    if path is None:
        return {"status": "not_applicable"}
    if tool == "planfile" and "KORU_PLANFILE_CMD" in os.environ:
        # Only a single host-configured executable is eligible for the read-only adapter.
        binary = os.environ["KORU_PLANFILE_CMD"]
        if not _configured_cli(binary):
            return {"status": "invalid_configuration", "setting": "KORU_PLANFILE_CMD"}
    if not binary:
        return {"status": "missing"}
    try:
        path = path.resolve(strict=True)
        path.relative_to(project)
        path.relative_to(scope)
        if tool == "planfile" and path != project:
            return {"status": "not_applicable"}
        args, report = command(tool, path)
        with tempfile.TemporaryDirectory(prefix="koru-check-") as directory:
            work = Path(directory)
            code = execute([str(Path(binary).resolve()), *args], work)
            return _result(tool, code, work, report, path, project)
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return {"status": "invalid_report"}
