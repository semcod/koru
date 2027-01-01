# Ticket 558: Compare plugin versions of one editor when no IDE is selected

- **ID**: ticket-558
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2027-01-01

## Goal and scope

When no editor was detected, self-control compared the installed plugin of one editor
(Antigravity 0.2.18) with the source version of another (VS Code 0.2.13). No repair can
settle that, so the operator pipeline kept creating "Koru self-control" tickets.

With `ide=auto` both versions now belong to the editor of the connected plugin. Without
a connected plugin they stay empty. Checks for a selected editor do not change.

## Acceptance criteria

- [x] AC-01: Without a detected editor there is no version comparison; with a connected plugin both versions belong to its editor.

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
