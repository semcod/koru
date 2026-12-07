# Ticket 494: Align drifted execution plan, quality gate, context, and sandbox tests with main contracts

- **ID**: ticket-494
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-07

## Goal and scope

Align five drifted application test suites on `main` (`tests/test_queued_execution_steps.py`, `tests/test_quality_gate_results.py`, `tests/test_llm_context.py`, `tests/test_cursor_llm.py`, `tests/test_queue_verification_sandbox.py`) with accepted production contracts without modifying production code or weakening guards.

## Acceptance criteria

- [x] AC-01: Update the 5 drifted test suites to match current `main` contracts so pytest (including related suites and the 4 OneDev local-verify suites) and Ruff pass with zero errors.
- [x] AC-02: Native governance checks (`./project/governance-check.sh`) pass cleanly and exact-head publication completes through independent verification.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 56 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
