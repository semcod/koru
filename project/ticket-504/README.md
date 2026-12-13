# Ticket 504: Reduce AdmissionClient._call complexity

- **ID**: ticket-504
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-13

## Goal and scope

Reduce `AdmissionClient._call` CC from 16 to at most 15 without changing
validation, TLS, redirect, proxy or error behaviour.

## Acceptance criteria

- [ ] AC-01: CC probe passes at max 15.
- [ ] AC-02: admission/autonomy tests remain green.
