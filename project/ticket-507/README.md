# Ticket 507: Integrate quality-first uribench SSOT anomaly routing in benchmark router

- **ID**: ticket-507
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-13

## Goal and scope

Integrate continuous quality-first UriBench SSOT anomaly classification, paradigm selection, quality-first ranking (`quality > cost > speed`), fail-closed environment halts, and verified execution recording into Koru's benchmark router.

## Acceptance criteria

- [x] AC-01: `rank_candidates` prioritizes highest `quality_score` under `objective="quality_first"`, using cost strictly as secondary tie-breaker.
- [x] AC-02: `uribench_client` queries loopback UriBench HTTP SSOT (`URIBENCH_URL`) or local package fallback and refuses non-loopback URLs.
- [x] AC-03: `resolve_task_route` enriches `Decision` with `anomaly_class`, `paradigm`, `escalation_chain`, and halts fail-closed on `environment_or_tool_unevaluable`.
- [x] AC-04: Tests (`test_uribench_routing.py`, `test_benchmark_router.py`, `test_benchmark_daily.py`) and `./project/governance-check.sh` pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 60/100 |
| Complexity | L |
| Estimated effort | 63 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
