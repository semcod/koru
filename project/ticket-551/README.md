# Ticket 551: Load pure-stdlib heuristic_plan fallback in coru cli_plan

- **ID**: ticket-551
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-26

## Goal and scope

Replaces superseded PR #839 (which reused already-merged `ticket-549`).

In clean CI (`coru CI/package-tests`, runs `52003216239`, `52005083904`, `52005437820`), `pip install -e ./packages/coru pytest` installs zero third-party deps from `dsl2koru` (`jsonschema`, `protobuf`). Importing `nlp2coru.heuristic` executes `nlp2koru/__init__.py` -> `apply.py` -> `dsl2koru.bus` and fails with `ImportError`, causing all 4 `test_heuristic_plan_*` tests to fall back to `Plan(action="status")`.

Fix: add `_load_stdlib_heuristic_plan(repo_root)` fallback in `packages/coru/src/coru/cli_plan.py`, loading the pure-stdlib `uri2koru.uri`, `uri2koru.nlp2uri`, and `nlp2koru.to_dsl` modules directly without executing package `__init__` files, and restoring `sys.modules` in `finally:`.

## Acceptance criteria

- [x] AC-01: All 4 `test_heuristic_plan_*` cases pass under `python3 -S` without leaking modules into `sys.modules`, and governance check passes with 0 errors.
