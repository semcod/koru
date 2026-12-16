# Ticket 513: Expose Semcod through shared MCP API and bilingual URI contracts

- **ID**: ticket-513
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION for the communication standard, library fixes, protocol validation and independent publication.

## Acceptance criteria

- [x] AC-01: Generate shared MCP, API and process URI operations for every registered Semcod tool and route deterministic Polish and English commands.
- [x] AC-02: Validate all tool inputs and project boundaries, distinguish observed measurements from reported evidence and refuse unsupported execution.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 76/100 |
| Complexity | L |
| Estimated effort | 108 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->

## Verification

Generate one Koru adapter per catalog entry from a shared definition. Support scoped checks for nine analyzers, report summaries for the whole catalog, and an opt-in host-selected local model. Preserve nested failures. Keep Dockuri enrollment explicitly disabled in discovery exports. Run koru api invoke semcod --method schema for the contracts. Targeted tests passed (417 tests and 12 subtests), including live schema checks with WELLMANIFEST_STANDARDS_ROOT. Tested 38 registry round trips, stdio and HTTP dispatch, and all nine analyzers on applicable inputs. Regix reported zero errors and one maintainability warning on the new modules.
