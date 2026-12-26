# Ticket 549: Add packages/uri2koru/src to coru cli_plan sibling_src_dirs

- **ID**: ticket-549
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-26

## Goal and scope

In clean CI (`coru CI/package-tests`, runs `52003216239` and `52005083904`), `pip install -e ./packages/coru pytest` installs zero third-party deps from `dsl2koru` (`jsonschema`, `protobuf`). Importing `nlp2coru.heuristic` executes `nlp2koru/__init__.py` -> `apply.py` -> `dsl2koru.bus` and fails with `ImportError`, making all 4 `test_heuristic_plan_*` tests fall back to `Plan(action="status")`.

Fix in `packages/coru/src/coru/cli_plan.py`:
1. Add `repo_root / "packages" / "uri2koru" / "src"` to `sibling_src_dirs`.
2. When `from nlp2coru.heuristic import heuristic_plan` still raises `ImportError`, fall back to `_load_stdlib_heuristic_plan(repo_root)`, which loads the pure-stdlib `uri2koru.uri`, `uri2koru.nlp2uri`, and `nlp2koru.to_dsl` modules directly without running package `__init__` files, while restoring `sys.modules` in `finally:`.

## Acceptance criteria

- [x] AC-01: All 4 `test_heuristic_plan_*` calls succeed via `cli_plan._import_heuristic_plan_fn()` under `python3 -S` (zero `site-packages` / third-party deps), and governance check passes with 0 errors.
