"""Contract tests for scripts/public_api_inventory.py (ticket-499 / REF-087-07)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "public_api_inventory.py"


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )


def test_inventory_is_deterministic() -> None:
    first, second = _run("--package", "korudsl"), _run("--package", "korudsl")

    assert first.returncode == 0, first.stderr
    assert first.stdout == second.stdout
    document = json.loads(first.stdout)
    assert document["schema"] == "koru.public-api-inventory/v1"
    assert document["summary"]["packages"] == 1
    assert document["summary"]["publicSymbols"] >= 1


def test_inventory_lists_only_public_module_level_symbols() -> None:
    document = json.loads(_run("--package", "korudsl").stdout)

    symbols = [
        symbol
        for module in document["packages"]["korudsl"]["modules"].values()
        for symbol in module["public"]
    ]
    assert symbols
    assert not [symbol for symbol in symbols if symbol["name"].startswith("_")]
    assert {symbol["kind"] for symbol in symbols} <= {"function", "class"}
    for module in document["packages"]["korudsl"]["modules"].values():
        names = [symbol["name"] for symbol in module["public"]]
        assert names == sorted(names)


def test_audit_reports_drift_without_editing_the_document() -> None:
    document_path = REPO / "docs" / "korudsl-koruapi.md"
    before = document_path.read_bytes()

    result = _run(
        "--package",
        "koruapi",
        "--package",
        "korudsl",
        "--check",
        "docs/korudsl-koruapi.md",
    )

    assert result.returncode == 0, result.stderr
    audit = json.loads(result.stdout)
    assert audit["schema"] == "koru.public-api-inventory/v1.audit"
    assert audit["referencedModules"]
    for key in (
        "documentedButMissingFromSource",
        "documentedButNotModuleLevel",
        "implementedButUndocumented",
    ):
        assert audit[key] == sorted(audit[key])
    assert document_path.read_bytes() == before


def test_fail_on_drift_exits_one_when_a_documented_symbol_is_absent(tmp_path) -> None:
    document = tmp_path / "reference.md"
    document.write_text("`SymbolThatNoModuleDefines`\n", encoding="utf-8")

    result = _run(
        "--package", "korudsl", "--check", str(document), "--fail-on-drift"
    )

    assert result.returncode == 1
    audit = json.loads(result.stdout)
    assert audit["inSync"] is False
    assert "SymbolThatNoModuleDefines" in audit["documentedButMissingFromSource"]



def test_unknown_package_fails_closed() -> None:
    result = _run("--package", "no_such_package")

    assert result.returncode == 2
    assert "unknown package" in result.stderr
    assert result.stdout == ""


def test_missing_source_root_fails_closed() -> None:
    result = _run("--source-root", "missing-source-root")

    assert result.returncode == 2
    payload = json.loads(result.stderr)
    assert "source root not found" in payload["error"]


def test_text_format_is_not_json_and_keeps_field_names() -> None:
    result = _run("--package", "korudsl", "--format", "text")

    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("schema: koru.public-api-inventory/v1")
    assert "packages: 1 modules:" in result.stdout


def test_audit_captures_bare_call_and_signature_documentation(tmp_path) -> None:
    """Regression: `serve()` and `build_dashboard_handler(config)` are documented."""

    document = tmp_path / "reference.md"
    document.write_text(
        "| Module | Surface |\n"
        "| --- | --- |\n"
        "| `koruapi/dashboard_serve.py` | `ServeConfig`, `serve()`, "
        "`bind_serve_server(host, port)` |\n"
        "| `koruapi/dashboard_routes.py` | `build_dashboard_handler(config)` |\n",
        encoding="utf-8",
    )

    result = _run(
        "--package",
        "koruapi",
        "--check",
        str(document),
    )

    assert result.returncode == 0, result.stderr
    audit = json.loads(result.stdout)
    undocumented = set(audit["implementedButUndocumented"])
    for documented_name in ("serve", "bind_serve_server", "build_dashboard_handler"):
        assert documented_name not in undocumented, documented_name
    assert audit["referencedModules"]
    assert audit["documentedCount"] >= 4

