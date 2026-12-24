# Ticket 534: Validate UriBench authority envelope and forbid record schema override

- **ID**: ticket-534
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-24

## Goal and scope

Addresses `semcod/koru/bench-adopt-01` from `Scope-Ecosystem-r6.0-full`:

1. Validate the canonical `wellmanifest.uribench/recommend-response/v1` envelope
   (`schema`, `authority == "recommendation_only_not_execution_grant"`,
   `grants_execution_authority is False`, `anomaly` and `recommendation` shapes)
   before routing; fail closed on reachable servers returning malformed or
   invalid-authority responses.
2. Forbid `schema`, `authority`, and `grants_execution_authority` overrides in
   `record_execution_to_uribench`, require `ticket_id`, `paradigm`, and
   `verdict`, and enforce canonical values in the outbound payload.
3. Remove hardcoded machine-local `DEFAULT_URIBENCH_ROOT`; resolve only an
   explicit `uribench_root` argument or `URIBENCH_ROOT` env var and return `None`
   when unset/inaccessible.

## Acceptance criteria

- [x] AC-01: Invalid `schema`, `authority`, or `grants_execution_authority: true`
  recommendation responses raise `URIBENCH_INVALID_ENVELOPE` instead of being routed.
- [x] AC-02: `record_execution_to_uribench` rejects `schema`, `authority`, and
  `grants_execution_authority` overrides and missing required fields before sending.
- [x] AC-03: Unset `URIBENCH_ROOT` fails closed (`None`) without touching any hardcoded local path.
- [x] AC-04: `tests/test_uribench_routing.py`, `tests/test_benchmark_router.py`, and
  `./project/governance-check.sh --actor agent` pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
