# Ticket 532: Run npm verify with the project Python environment

- **ID**: ticket-532
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-24

## Goal and scope

`npm run verify` (ticket-530) used the `python3` found in `PATH`. Coding Agent
runs it from a linked worktree without an activated environment, so the first
run after the merge (PLF-39896, issue #726) ended with exit code 4:
`ModuleNotFoundError: No module named 'gillm'`. It had been checked only with
the project environment on `PATH`.

Use `KORU_PYTHON`, then `.venv` of the primary checkout, then `python3`.

SESSION_EXECUTION_AUTHORIZATION: on 2026-12-23 the owner approved running the
Koru task through Willman again; this repairs what stopped it.

## Acceptance criteria

- [x] AC-01: The gate passes with the service `PATH` and no activated environment.
- [x] AC-02: Without a project environment, `python3` from `PATH` is used.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 44/100 |
| Complexity | M |
| Estimated effort | 48 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
