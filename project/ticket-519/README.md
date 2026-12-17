# Ticket 519: Align Semcod operation choice in nlp2koru with the shared registry

- **ID**: ticket-519
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-17

## Goal and scope

Task PLF-017 (R06) of the ApiFit rollout. Compared `koruapi.semcod_protocol`,
`koru.semcod_tools`, `koru.semcod_slm.collect` and `nlp2koru`. Confirmed differences:

- `nlp2koru` turned `sprawdz regix` (a read check in the registry) into
  `ENSURE --install`, and every other Semcod phrase into `STATUS`.
- `bottlenecks` was missing from the catalog.
- The hints for `mdflow` and `metrun` named commands their CLIs no longer have.

No second registry is added. `nlp2koru` without `koruapi` installed behaves as before.

SESSION_EXECUTION_AUTHORIZATION: User asked to take the rollout tasks one after another.

## Acceptance criteria

- [x] AC-01: Every registry phrase in Polish and English is refused by nlp2koru with its semcod operation; an unaccented check never becomes ENSURE --install.
- [x] AC-02: Planfile, Diagit and Bottlenecks share one identity in all projections and cover a missing command, a refusal and an unknown schema without starting a process.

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
| Estimated effort | 61 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->

## Evidence

| Measure (195 phrases, 39 tools, 5 rounds) | Before | After |
| --- | --- | --- |
| Semcod phrases given another meaning by `nlp2koru` | 191 of 191 | 0 of 195 |
| of these, turned into `ENSURE --install` | 13 | 0 |
| Control phrases kept | 5 of 5 | 5 of 5 |
| `to_dsl` p50 / p95 | 0.016 / 0.026 ms | 0.007 / 0.010 ms |
| `koru api ask` (native) p50 / p95 | 0.158 / 0.275 ms | 0.165 / 0.257 ms |
| Processes started | 0 | 0 |

No model takes part in this path, so the offline mode is the only mode measured.
Rollback: revert the ticket commit.
