"""Local Semcod analyzers. Only the adapter chooses commands and arguments."""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import tempfile
from pathlib import Path

from . import command, target

MAX_BYTES = 16 * 1024 * 1024
TIMEOUT = 60


def read(path: Path) -> str:
    """Read a bounded UTF-8 report from a regular file."""
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("invalid or oversized report")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("oversized report")
    return raw.decode("utf-8")


def number(value: object) -> int:
    """Accept only non-negative integer counters within a fixed budget."""
    if type(value) is not int or not 0 <= value <= 1_000_000_000:
        raise ValueError("invalid metric")
    return value


def location(base: Path, raw: str, project: Path) -> str:
    """Keep reported source locations within the selected scope."""
    # Reports may use absolute paths. Resolve links before comparing either boundary.
    result = (base / raw).resolve().relative_to(project)
    if not (project / result).is_file() or not result.is_relative_to(base.relative_to(project)):
        raise ValueError("unknown source")
    return str(result)


def _regix(data: dict, path: Path, project: Path) -> dict:
    """Validate gate totals and retain up to 24 relevant source locations."""
    errors, warnings = number(data["errors"]), number(data["warnings"])
    violations = data["violations"]
    if not isinstance(violations, list) or len(violations) != errors + warnings:
        raise ValueError("Inconsistent gate report")
    result = {"errors": errors, "warnings": warnings}
    if sum(v["severity"] == "error" for v in violations) != errors:
        raise ValueError("Inconsistent error count")
    for key in ("docstring_coverage", "mi", "cc"):
        result[key] = sum(v["metric"] == key and v["severity"] == "error" for v in violations)
    result["locations"] = [
        {"file": location(path, v["file"], project), "metric": v["metric"]}
        for v in violations
        if v["severity"] == "error" and v.get("file") and v["metric"] in ("docstring_coverage", "mi", "cc")
    ][:24]
    return result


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


def _test_summary(tool: str, raw: str) -> dict:
    """Recognize the two supported console summaries."""
    if tool == "testless" and "No missing tests" in raw:
        return {"test_candidates": 0}
    pattern, key = (
        (r"Missing tests \((\d+)\)", "test_candidates")
        if tool == "testless"
        else (r"Test Patterns Found:\s*(\d+)", "test_patterns")
    )
    match = re.search(pattern, raw)
    if not match:
        raise ValueError("unrecognized report")
    return {key: number(int(match[1]))}


def metrics(tool: str, raw: str, path: Path, project: Path) -> dict:
    """Decode an analyzer result into local locations and numeric counters."""
    if tool == "pyqual":
        return {"config_valid": 1}
    if tool in ("testless", "testql"):
        return _test_summary(tool, raw)
    # Vallm may emit a human-readable banner before the JSON document.
    if tool == "vallm":
        raw = raw[raw.index("{") :]
    data = json.loads(raw)
    if tool == "regix":
        return _regix(data, path, project)
    if tool == "code2llm":
        return _code2llm(data, path, project)
    if tool == "code2logic":
        return {key: number(data["statistics"][key]) for key in ("files", "lines")}
    if tool == "redup":
        return _redup(data, path, project)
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
    env = {**os.environ, "AUTO_UPGRADE": "0", "NO_COLOR": "1", "PYTHONDONTWRITEBYTECODE": "1"}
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


def _result(tool: str, code: int, work: Path, report: str, path: Path, project: Path) -> dict:
    """Distinguish incomplete runs from analyzers with a nonzero finding status."""
    if code and (work / "stderr").exists():
        with (work / "stderr").open("rb") as stream:
            if b"ModuleNotFoundError:" in stream.read(8192):
                return {"status": "missing_dependency", "exit_code": code}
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


def collect(tool: str, binary: str | None, scope: Path, project: Path) -> dict:
    """Report availability, failure or measured results for a single tool."""
    path = target(tool, scope)
    if path is None:
        return {"status": "not_applicable"}
    if not binary:
        return {"status": "missing"}
    try:
        path = path.resolve(strict=True)
        path.relative_to(project)
        args, report = command(tool, path)
        with tempfile.TemporaryDirectory(prefix="koru-check-") as directory:
            work = Path(directory)
            code = execute([str(Path(binary).resolve()), *args], work)
            return _result(tool, code, work, report, path, project)
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return {"status": "invalid_report"}
