# Ticket 525: Record released IDE plugin versions

- **ID**: ticket-525
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-23

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION: the owner approved a ticket and PR for these
three files. The plugin build raised Antigravity to 0.2.18 and Windsurf to
0.2.14, but the result stayed uncommitted in the primary checkout, where it
stopped Willman from planning work. This ticket records those values.

## Acceptance criteria

- [x] AC-01: Both recorded build digests match the current plugin sources.
- [x] AC-02: Package versions match the versions koruide expects.
- [x] AC-03: `governance-check.sh` passes.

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
| Estimated effort | 54 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
