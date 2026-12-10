#!/usr/bin/env python3
"""Build a deterministic inventory of public API surfaces and audit documentation drift.

The inventory is produced with :mod:`ast` only: no package is imported, so optional
runtime dependencies and import-time side effects cannot change the result. A public
symbol is a module-level function, async function or class whose name does not start
with ``_``, plus the literal ``__all__`` declaration when a module has one.

``--check`` compares the inventory with the identifiers mentioned in a markdown
reference and reports drift in both directions: implemented but undocumented, and
documented but no longer found. Drift is a report only; this tool never edits the
documentation for you.
"""

from __future__ import annotations

import argparse
import ast
import builtins
import json
import re
import sys
from pathlib import Path

SCHEMA = "koru.public-api-inventory/v1"
DEFAULT_SOURCE_ROOT = "src"
# Documentation names a symbol bare (``serve``), with a call (``serve()``) or with
# its signature (``build_dashboard_handler(config)``); all three denote the same
# public name, so the audit must not report the call style as undocumented.
DOCUMENTED_SYMBOL = re.compile(r"`([A-Za-z_][A-Za-z0-9_]{1,63})(?:\([^`]*\))?`")
REFERENCED_MODULE = re.compile(r"((?:[A-Za-z0-9_]+/)+[A-Za-z0-9_.-]+\.py)")


class InventoryError(Exception):
    """Fail-closed input error reported as a JSON error and exit code 2."""


def _module_public_symbols(tree: ast.Module) -> list[dict[str, str]]:
    """Return sorted module-level public definitions with their kind."""

    symbols: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
            symbols.setdefault(node.name, "function")
        elif isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
            symbols.setdefault(node.name, "class")
    return [{"name": name, "kind": symbols[name]} for name in sorted(symbols)]


def _declared_all(tree: ast.Module) -> list[str] | None:
    """Return a literal ``__all__`` declaration, or ``None`` when absent/dynamic."""

    for node in tree.body:
        targets: list[ast.expr] = []
        value: ast.expr | None = None
        if isinstance(node, ast.Assign):
            targets, value = list(node.targets), node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        for target in targets:
            if isinstance(target, ast.Name) and target.id == "__all__":
                if isinstance(value, (ast.List, ast.Tuple)):
                    names = [
                        element.value
                        for element in value.elts
                        if isinstance(element, ast.Constant) and isinstance(element.value, str)
                    ]
                    return sorted(set(names))
                return None
    return None


def _package_directories(source_root: Path, packages: list[str]) -> list[Path]:
    """Resolve the package roots to inspect, failing closed on unknown names."""

    if packages:
        resolved = []
        for name in packages:
            candidate = source_root / name
            if not (candidate / "__init__.py").is_file():
                raise InventoryError(f"unknown package {name!r} under {source_root}")
            resolved.append(candidate)
        return sorted(resolved, key=lambda path: path.name)
    return sorted(
        (path for path in source_root.iterdir() if path.is_dir() and (path / "__init__.py").is_file()),
        key=lambda path: path.name,
    )


def build_inventory(source_root: Path, source_label: str, packages: list[str]) -> dict:
    """Return the deterministic inventory document."""

    resolved = _package_directories(source_root, packages)
    inventory: dict[str, dict] = {}
    totals = {"packages": 0, "modules": 0, "publicSymbols": 0}
    for package in resolved:
        modules: dict[str, dict] = {}
        for path in sorted(package.rglob("*.py"), key=lambda item: item.as_posix()):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            public = _module_public_symbols(tree)
            modules[path.relative_to(source_root).as_posix()] = {
                "public": public,
                "all": _declared_all(tree),
            }
            totals["modules"] += 1
            totals["publicSymbols"] += len(public)
        inventory[package.name] = {"modules": modules}
        totals["packages"] += 1
    return {
        "schema": SCHEMA,
        "sourceRoot": source_label,
        "packages": inventory,
        "summary": totals,
    }


def _inventory_names(inventory: dict) -> set[str]:
    """Flatten every public symbol name in the inventory."""

    names: set[str] = set()
    for package in inventory["packages"].values():
        for module in package["modules"].values():
            names.update(symbol["name"] for symbol in module["public"])
            if module["all"]:
                names.update(module["all"])
    return names


def audit_document(inventory: dict, document: Path, source_root: Path) -> dict:
    """Compare the inventory with the reference document, scoped to what it describes.

    ``documentedButMissingFromSource`` is the actionable signal: a name the document
    promises that no scanned module defines. Names that exist but are not module-level
    public definitions (methods, private helpers) are reported separately because a
    reference may legitimately describe members. ``implementedButUndocumented`` only
    counts public symbols from modules the document actually references.
    """

    if not document.is_file():
        raise InventoryError(f"reference document not found: {document}")
    text = document.read_text(encoding="utf-8")
    documented = {
        name
        for name in DOCUMENTED_SYMBOL.findall(text)
        if not name.isupper() and not hasattr(builtins, name)
    }
    package_names = set(inventory["packages"])
    module_names = {path.rsplit("/", 1)[-1][: -len(".py")] if path.endswith(".py") else path
                    for path in (p for pkg in inventory["packages"].values() for p in pkg["modules"])}
    documented -= package_names | module_names
    implemented = _inventory_names(inventory)

    module_paths = {
        path
        for package in inventory["packages"].values()
        for path in package["modules"]
    }
    public_by_module = {
        path: [symbol["name"] for symbol in payload["public"]]
        for package in inventory["packages"].values()
        for path, payload in package["modules"].items()
    }
    referenced = {path for path in REFERENCED_MODULE.findall(text) if path in module_paths}
    referenced_public: set[str] = set()
    all_source_names: set[str] = set()
    for path in sorted(module_paths):
        tree = ast.parse((source_root / path).read_text(encoding="utf-8"), filename=path)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                all_source_names.add(node.name)
        if path in referenced:
            referenced_public.update(public_by_module[path])

    missing_from_source = sorted(documented - all_source_names)
    not_module_level = sorted((documented & all_source_names) - implemented)
    undocumented = sorted(referenced_public - documented)
    unreferenced = sorted(
        path for path, symbols in public_by_module.items() if path not in referenced and symbols
    )
    return {
        "document": document.as_posix(),
        "documentedCount": len(documented),
        "implementedCount": len(implemented),
        "referencedModules": sorted(referenced),
        "unreferencedModulesWithPublicSymbols": unreferenced,
        "documentedButMissingFromSource": missing_from_source,
        "documentedButNotModuleLevel": not_module_level,
        "implementedButUndocumented": undocumented,
        "inSync": not missing_from_source and not undocumented,
    }



def render_text(document: dict) -> str:
    """Render the inventory or audit report for humans."""

    lines = [f"schema: {document.get('schema', '')}"]
    if "summary" in document:
        summary = document["summary"]
        lines.append(
            f"packages: {summary['packages']} modules: {summary['modules']} "
            f"publicSymbols: {summary['publicSymbols']}"
        )
        for package, payload in sorted(document["packages"].items()):
            lines.append(f"[{package}] {len(payload['modules'])} module(s)")
    if "document" in document:
        lines.append(f"document: {document['document']}")
        lines.append(f"inSync: {document['inSync']}")
        lines.append(f"referencedModules: {len(document['referencedModules'])}")
        lines.append(
            f"unreferencedModulesWithPublicSymbols: "
            f"{len(document['unreferencedModulesWithPublicSymbols'])}"
        )
        lines.append(f"documentedButMissingFromSource: {len(document['documentedButMissingFromSource'])}")
        lines.append(f"documentedButNotModuleLevel: {len(document['documentedButNotModuleLevel'])}")
        lines.append(f"implementedButUndocumented: {len(document['implementedButUndocumented'])}")
        for name in document["documentedButMissingFromSource"]:
            lines.append(f"  - missing: {name}")
        for name in document["implementedButUndocumented"]:
            lines.append(f"  - undocumented: {name}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", default=DEFAULT_SOURCE_ROOT, help="Directory holding the packages")
    parser.add_argument("--package", action="append", default=[], help="Package name to inspect; repeatable")
    parser.add_argument("--check", metavar="DOCUMENT", help="Audit this markdown reference for drift")
    parser.add_argument("--fail-on-drift", action="store_true", help="Exit 1 when --check finds drift")
    parser.add_argument("-o", "--output", type=Path, help="Write the document to this path")
    parser.add_argument("--format", choices=("json", "text"), default="json")
    args = parser.parse_args(argv)

    source_root = Path(args.source_root)
    if not source_root.is_dir():
        payload = {"schema": SCHEMA, "error": f"source root not found: {source_root}"}
        print(json.dumps(payload), file=sys.stderr)
        return 2

    try:
        inventory = build_inventory(source_root, args.source_root, args.package)
    except InventoryError as error:
        print(json.dumps({"schema": SCHEMA, "error": str(error)}), file=sys.stderr)
        return 2
    document: dict = inventory
    if args.check:
        try:
            audit = audit_document(inventory, Path(args.check), source_root)
        except InventoryError as error:
            print(json.dumps({"schema": SCHEMA, "error": str(error)}), file=sys.stderr)
            return 2
        document = {"schema": f"{SCHEMA}.audit", "inventory": inventory["summary"], **audit}

    rendered = (
        json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if args.format == "json"
        else render_text(document) + "\n"
    )
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    if args.check and args.fail_on_drift and not document.get("inSync", True):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

