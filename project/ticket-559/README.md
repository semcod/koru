# Ticket 559: Split the edit block fallback of the diff repair

- **ID**: ticket-559
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2027-01-01

## Goal and scope

`_apply_edit_subblocks_fallback` had a cyclomatic complexity of 64 (issue #855). It is now
split into small functions: one finds the edit blocks of a hunk, the others replace or
insert one block. The behaviour does not change.

## Acceptance criteria

- [x] AC-01: The function keeps its results and every function it was split into has a complexity of at most 8.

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
