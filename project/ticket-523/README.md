# Ticket 523: Assign tillm run logs to the integration workstream

- **ID**: ticket-523
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-23

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION: the owner approved a ticket and PR that stop
tracking `.tillm/logs/latest.json`. Every `tillm` run rewrites this file, which
leaves the primary checkout dirty and makes Willman refuse to plan work here.

No workstream owns `.tillm/logs/**`, so the allocator refuses a ticket for it
(GOV-WORK-START-001). This ticket only assigns that path to `integration`,
like ticket-359 did for `plugins/**`. The removal follows in its own ticket.

## Acceptance criteria

- [x] AC-01: The scope validator accepts `.tillm/logs/latest.json` for integration tickets.
- [x] AC-02: `governance-check.sh` passes.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 56/100 |
| Complexity | M |
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
