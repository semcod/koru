# Ticket 537: Accept only bound benchmark results as routing evidence

- **ID**: ticket-537
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-25

## Goal and scope

Part of `bench-adopt-01`: accept a UriBench benchmark result as routing evidence only
when it is bound to the expected conditions and model. Also stop treating an unknown
cost as zero.

## Acceptance criteria

- [ ] AC-01: Only an eligible result for the expected conditions and model becomes verified evidence, and an unknown cost never wins over an equal known one.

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
