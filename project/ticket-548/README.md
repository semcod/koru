# Ticket 548: Add packages/nlp2koru/src to coru cli_plan sibling_src_dirs

- **ID**: ticket-548
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-26

## Goal and scope

In `semcod/koru` `coru CI/package-tests` (run `52001459294` / `52001659063`), all 4 `test_heuristic_plan_*` tests failed returning `'status'`. `packages/nlp2coru/src/nlp2coru/heuristic.py` re-exports from `nlp2koru.to_dsl`, but `packages/coru/src/coru/cli_plan.py`'s `sibling_src_dirs` omitted `repo_root / "packages" / "nlp2koru" / "src"`.

Fix: add `repo_root / "packages" / "nlp2koru" / "src"` to `sibling_src_dirs` in `_import_heuristic_plan_fn()`.

## Acceptance criteria

- [x] AC-01: All `test_heuristic_plan_*` tests pass without `nlp2koru` pre-installed, and governance check passes with 0 errors.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
