# Ticket 540: Unblock the Koru main CI at the lint step

- **ID**: ticket-540
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-25

## Goal and scope

The main CI has stopped at Ruff since 2026-12-13 because of one line that is too long.
That hid the results of the import and test steps.

## Acceptance criteria

- [ ] AC-01: python -m ruff check src tests passes on the branch and the registry test keeps its assertions.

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
