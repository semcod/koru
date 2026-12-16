# Ticket 516: Document scoped Semcod quality checks and repair ticket workflow

- **ID**: ticket-516
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION to continue the Semcod checks, standardize results, integrate Planfile repairs and request protected publication.

## Acceptance criteria

- [x] AC-01: Document the four new scoped readers, Planfile version requirements and the distinction between checks and reported results.
- [x] AC-02: Verify metadata, inventory, the thirteen analyzer contracts and read-only previews with isolated apply and deduplication.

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

## Verification

Describe 13 direct analyzers, the remaining 25 evidence-only adapters, supported inputs, Planfile compatibility and opt-in writes. Verified all three read-only examples with the installed CLI, real duplicate handling with external sync disabled in an isolated store, Semcod and public API tests, and the documentation inventory with --fail-on-drift.
