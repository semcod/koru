# Ticket 550: Credit Koru only on commits made by Koru

- **ID**: ticket-550
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-26

## Goal and scope

Koru installs a `prepare-commit-msg` hook that added Koru as co-author to every
commit in the repository, also to commits made by people and other agents. The
hook must credit Koru only on commits that Koru makes itself.

## Acceptance criteria

- [x] AC-01: A commit made by Koru has the co-author line exactly once.
- [x] AC-02: Any other commit keeps its message unchanged.
- [x] AC-03: Reinstalling replaces the old block and keeps foreign hook content.
- [x] AC-04: The hook has a versioned installer marker.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 64/100 |
| Complexity | L |
| Estimated effort | 69 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
