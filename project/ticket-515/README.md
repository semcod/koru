# Ticket 515: Extend scoped Semcod checks and create deduplicated Planfile repair tickets

- **ID**: ticket-515
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION to continue the Semcod checks, standardize results, integrate Planfile repairs and request protected publication.

## Acceptance criteria

- [x] AC-01: Run scoped Testwins, Sumd, Mdflow and Planfile checks through the existing Semcod interfaces. Validate report provenance, scope and failure signals.
- [x] AC-02: Preview bounded repairs from direct checks only. Require explicit CLI apply, respect fleet admission, reuse Planfile deduplication and preserve quality failures.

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
| Estimated effort | 60 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->

## Verification

Add bounded Testwins configuration validation, SUMD validation, Mdflow document counts and Planfile executable-queue totals. Only explicit CLI apply with complete fresh checks can enter the normal scan admission and ticket path. Keep the queue inspection read-only in MCP. Tests passed for 443 cases and 12 subtests. Exercised 13 analyzers on local projects, verified 38 registry round trips against four standards, and confirmed one creation and one duplicate in an isolated Planfile store with sync disabled. Regix found zero errors and zero warnings in src/koru/semcod_slm.
