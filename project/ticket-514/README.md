# Ticket 514: Document Semcod protocol contracts and verification in the Koru API reference

- **ID**: ticket-514
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION for the communication standard, library fixes, protocol validation and independent publication.

## Acceptance criteria

- [x] AC-01: Document each supported transport, command vocabulary, model settings and evidence limitations in the canonical API reference.
- [x] AC-02: Check index linkage, public API inventory, parsing examples and the 38 registered operations.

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

## Verification

Document 38 shared adapters, nine bounded analyzer commands and the limits of reported measurements. Verified all four CLI examples against Koru 398cf9e9, including two failing quality outcomes. The public API inventory passed with --fail-on-drift. Verified the documentation index, 63 Koru tests and 143 tests of the four upstream Wellmanifest contracts. Remaining native server coverage and schema limitations are listed in the reference.
