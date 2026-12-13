# Ticket 505: Reduce apply_autopilot_drive_outcome complexity

- **ID**: ticket-505
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-13

## Goal and scope

Reduce `apply_autopilot_drive_outcome` CC from 15 to at most 14 without changing
outcomes, diagnostics or idempotency.

## Acceptance criteria

- [ ] AC-01: CC probe passes at max 14.
- [ ] AC-02: autonomous cycle tests remain green.
