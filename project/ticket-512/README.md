# Ticket 512: Run Semcod quality checks and ground Koru scan in local models up to 8B

- **ID**: ticket-512
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION for Semcod project validation and Koru integration with local models up to 8B. Implement the scan and request protected publication.

The governed test runner revealed that scan_todo excludes the selected project itself when an ancestor is a worktree or cache. Include the relative-path fix in this scanner and retain nested exclusions.

## Acceptance criteria

- [x] AC-01: Report read-only local Semcod findings, available tools and execution failures.
- [x] AC-02: Enforce the parameter cap, evidence bounds and local-only inference.
- [x] AC-03: Exercise Koru scan on a real project with small models and retain regression tests.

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
| Estimated effort | 57 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->

## Integration and validation

Use `koru scan --project . --path src --semcod-checks --slm qwen3:4b --format json`.
Use `--semcod-tool` repeatedly for a subset. Run Vallm against one file and Pyqual against a directory containing pyqual.yaml.
Use `--semcod-artifacts` with these switches for existing quality reports. Other tools can supply `--semcod-evidence report.json` with the following counter format.

```json
{"schema":"koru.semcod-evidence/v1","results":[{"tool":"testwins","checks":3,"issues":1}]}
```

The optional local model selects an existing recommendation. Its input contains only categories, numeric counters and indices. Model failure preserves the measurements. Exit 2 indicates incomplete coverage or unavailable inference. Exit 1 indicates a complete scan with gate failures. Exit 0 means no gate failure was observed among applicable checks. Inspect observations for skipped tools. Test discovery does not execute tests.

The targeted regression suite passed 340 tests plus 12 subtests. The nine direct adapters were exercised across a source directory, a single file and a configuration example. Two installed 4B models chose the same confirmed failures on identical measurements. An installed model advertised as 8B exceeded the verified parameter limit and was rejected before inference. Regix found zero errors and nine warnings in the new package.
