# Ticket 549: Add packages/uri2koru/src to coru cli_plan sibling_src_dirs

- **ID**: ticket-549
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-26

## Goal and scope

After `ticket-548` added `packages/nlp2koru/src`, clean CI (`coru CI/package-tests`, run `52003216239`) still failed all 4 `test_heuristic_plan_*` tests because `nlp2koru.to_dsl` imports `from uri2koru.nlp2uri import best_uri` (`ModuleNotFoundError: No module named 'uri2koru'`).

Fix: add `repo_root / "packages" / "uri2koru" / "src"` to `sibling_src_dirs` in `packages/coru/src/coru/cli_plan.py`.

## Acceptance criteria

- [x] AC-01: All 4 `test_heuristic_plan_*` tests pass with non-`coru` sibling packages stripped from `sys.path`, and governance check passes with 0 errors.
