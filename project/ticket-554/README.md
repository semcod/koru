# Ticket 554: Do not create TODO tickets for files that Git ignores

- **ID**: ticket-554
- **Owner**: agent:claude
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-27

## Goal and scope

`koru scan` created 1460 tickets in `semcod/prefact` between 2026-12-13 and
2026-12-21 of the form "Resolve N TODO/FIXME markers in .algitex/backups/...".
These are ignored backup copies of third-party packages, so no commit could ever
resolve them, and every attempt left a staging worktree behind (ticket-553).

The scan result now leaves out files that Git ignores.

## Authorization

`SESSION_EXECUTION_AUTHORIZATION`: the owner asked on 2026-12-27 to create and
carry out tickets for problems that recurred in the last 12 hours.

## Acceptance criteria

- [x] AC-01: Files that Git ignores get no TODO ticket.
- [x] AC-02: A project without Git is scanned as before.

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
| Estimated effort | 51 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
