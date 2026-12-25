"""Semcod measurements and opt-in Planfile repairs for the existing Koru command."""

from __future__ import annotations

import argparse
import json
import sys
from contextlib import nullcontext, redirect_stdout
from pathlib import Path

from . import DIRECT
from .audit import audit


def options(parser: argparse.ArgumentParser) -> None:
    """Register the optional check and model switches."""
    group = parser.add_argument_group("Semcod checks and local prioritization")
    group.add_argument(
        "--semcod-checks",
        action="store_true",
        help=(
            "Run applicable analyzers in isolation. Use --path for a source directory "
            "or a single file for vallm. Preview local repairs by default. Use --apply to create Planfile tasks "
            "with configured sync. Exit 1 for gate failures, 2 for incomplete measurement or failed writes."
        ),
    )
    group.add_argument(
        "--semcod-tool", choices=DIRECT, action="append", default=[], help="Select a direct analyzer. Repeat for more."
    )
    group.add_argument(
        "--semcod-evidence",
        type=Path,
        help=(
            "Read additional results instead of automatic discovery, e.g. "
            '{"schema":"koru.semcod-evidence/v1","results":[{"tool":"regix","checks":3,"issues":1}]}. '
            "Combine with --semcod-checks or --semcod-tool to also run checks."
        ),
    )
    group.add_argument(
        "--slm",
        metavar="MODEL",
        help=(
            "Prioritize observed findings with local Ollama (up to 8B), e.g. qwen3:4b. "
            "Only category names and numeric metrics enter the model."
        ),
    )


def _print_report(report: dict) -> None:
    """Render the evidence before the optional model preference."""
    print(f"Semcod scan ({report['status']}, {report['gate']})")
    for item in report["observations"]:
        print("-", item["tool"], item["source"], item["status"], json.dumps(item.get("metrics", {})))
        if item.get("setting"):
            print("  Check", item["setting"], item.get("requires", ""))
    for i, row in enumerate(report["suggestions"]):
        first = " [SLM priority]" if report["advisor"].get("first") == i else ""
        print(f"- {row['tool']}{first} — {row['title']}")
    print("Local SLM", json.dumps(report["advisor"]))
    tickets = report["planfile"]
    for row in tickets["suggestions"]:
        print("Planfile proposal", row["title"])
    for key in ("applied", "skipped_as_duplicate", "skipped_create_failed", "skipped"):
        if tickets[key]:
            print("Planfile", key, json.dumps(tickets[key]))


def _validate_options(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    """Restrict the write path to direct, explicit local checks."""
    if len(args.paths) > 1 or args.skip_pytest or args.source != "koru-scan":
        parser.error("Semcod checks require one scope and the default scan source")
    if args.limit is not None and args.limit < 0:
        parser.error("Expected a non-negative ticket limit")
    if args.apply and (
        any((args.semcod_evidence, args.semcod_artifacts)) or not any((args.semcod_checks, args.semcod_tool))
    ):
        parser.error("Use --apply only with explicit local checks and no imports or artifacts")
    if args.slm == "":
        parser.error("Expected a model name")


def run(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    """Validate scan options and distinguish incomplete scans from failed gates."""
    from .tickets import plan

    _validate_options(parser, args)
    scope = args.project / args.paths[0] if args.paths else args.project
    try:
        report = audit(
            args.project,
            scope,
            args.semcod_tool,
            args.semcod_artifacts,
            args.semcod_evidence,
            args.slm,
            include_checks=args.semcod_checks,
        )
        # Koru's existing ticket writer emits activity lines on stdout.
        with redirect_stdout(sys.stderr) if args.output_format == "json" else nullcontext():
            tickets = plan(args.project.resolve(), report, args.apply, args.limit)
        report["planfile"] = {**tickets.to_dict(), "apply_requested": args.apply}
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    if args.output_format == "json":
        print(json.dumps(report, indent=2))
    else:
        _print_report(report)
    if (
        report["status"] != "complete"
        or tickets.skipped_create_failed
        or (tickets.fleet_admission and not tickets.fleet_admission["admit_new"])
    ):
        return 2
    return int(report["gate"] == "failed")
