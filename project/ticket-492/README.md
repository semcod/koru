# Ticket 492: Adopt new-project 0.20.168 and enable idle takeover

- **ID**: ticket-492
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-02

## Goal and scope

Adopt published `wellmanifest/new-project` `0.20.168` (`b7d2de9ad8d1e993262d99cd92d89dfede23a116`) via `goal governance adopt --upgrade`, enable `coordination.idleTakeover` (`enabled: true`, `idleMinutes: 15`, `leaseMinutes: 120`) in `.governance/manifest.json`, and update `.governance/standard-pack-evidence/*.json` and `.governance/standard-adoption.json` with verified upstream CI receipts so stale claims (such as `ticket-487` / PR `#752`) can be handed off through `.governance/idle_takeover.py`.

## Acceptance criteria

- [x] AC-01: `standard_pack_check.py`, `standard_pack_projection_check.py`, `./project/governance-check.sh --base origin/main`, and `tests/test_wellmanifest_governance.py` pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
