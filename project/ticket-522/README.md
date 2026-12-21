# Ticket 522: Enforce explicit GitEv queue admission and transport refusal precedence

- **ID**: ticket-522
- **Owner**: antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Workstream**: application

## Goal and scope

Implement Planfile `PLF-26010` in `semcod/koru`: enforce fail-closed typed snapshot-bound GitEv health-refactor admission and pre-claim transport refusal precedence across `runner.py`, `runners.py`, and `gitev_route.py`.

## Acceptance criteria

- [x] AC-01: Refuse generic `provider=gitev`, deploy/fix/docs/feature requests, legacy SDK records, and interrupted bundles without claim, block, mutation, or SubLLM fallback.
- [x] AC-02: Enforce transport refusal before completion-contract checks for both complete and incomplete contracts, preserving central SubLLM routing for normal tickets.
- [x] AC-03: Verify 50 round-trips (17/17 admitted, 0/33 refused), OneDev subset, ruff, and `governance-check.sh --base main`.
