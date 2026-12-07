# Ticket 493: Fix Ruff import order and line length in test_pytest_incidents.py to restore green main CI

- **ID**: ticket-493
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-07

## Goal and scope

Resolve the two Ruff lint errors (`I001` import sorting and `E501` line > 120 chars) in `tests/test_pytest_incidents.py` so `semcod/koru` `main` CI (`test (3.12)` / `test (3.13)`) returns green and clears the `main_branch_red` exclusion in `heyasa` `flowguard`.

## Acceptance criteria

- [x] AC-01: `ruff check src tests` exits `0` with zero lint errors.
- [x] AC-02: `tests/test_pytest_incidents.py` and OneDev-scoped `koru` tests pass without behavior change.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
