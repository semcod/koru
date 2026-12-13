# Ticket 506: Align Koru's locked Goal dependency with 2.2.11 (GITHUB-745)

- **ID**: ticket-506
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-13

## Goal and scope

Align Koru's automation dependency declarations and lock with the released Goal 2.2.11, replacing the remaining 2.2.0 requirements.

## Acceptance criteria

- [x] AC-01: All three `goal>=2.2.0` declarations become `>=2.2.11`; `uv.lock` resolves Goal 2.2.11 with the published artifact hashes.
- [x] AC-02: `uv lock --check --no-sources` passes, the frozen dev environment installs Goal 2.2.11, and the OneDev subset remains green.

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
