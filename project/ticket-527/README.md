# Ticket 527: Add canonical poa.process/v1 .governance/poa.json and errors/** ownership for koru

- **ID**: ticket-527
- **Owner**: agent:antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-23

## Goal and scope

Add the canonical `poa.process/v1` contract at `.governance/poa.json` to clear `GOV-POA-MISSING`, and add `errors/**` to `governance.ownedPaths` in `.governance/manifest.json` for `wellmanifest/logs` adoption.

## Acceptance criteria

- [x] AC-01: `.governance/poa.json` and `errors/**` ownership added and verified via `standard_pack_check`, `standard_pack_projection_check`, `governance-check`, and `pytest`.
