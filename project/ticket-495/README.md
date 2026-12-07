# Ticket 495: Pin test Dockerfiles without pip and stub optional monag in test_cli_summary

- **ID**: ticket-495
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-07

## Goal and scope

Digest-pin `tests/docker/Dockerfile.{ubuntu,fedora,alpine}` without `pip install` (installing `python3-rich` / `py3-rich` via OS packages), register them in `DOCKERFILES` inside `tests/test_docker_supply_chain.py`, and stub optional `monag.summary` via `sys.modules` in `tests/test_cli_summary.py`.

## Acceptance criteria

- [x] AC-01: `tests/test_docker_supply_chain.py`, `tests/test_cli_summary.py`, the OneDev `local-verify` pytest suites, and `ruff check` pass with 0 errors.
- [x] AC-02: Native `./project/governance-check.sh` passes with 0 errors and 0 warnings and publication completes independently.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 56/100 |
| Complexity | L |
| Estimated effort | 64 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
