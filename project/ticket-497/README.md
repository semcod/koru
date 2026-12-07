# Ticket 497: Run full CI workflow with uv sync --frozen --extra quality

- **ID**: ticket-497
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-07

## Goal and scope

Switch `.github/workflows/ci.yml` from `pip install -e ".[dev]"` + ad-hoc `pip install import-linter` to `uv lock --check --no-sources` and `uv sync --frozen --extra quality` so the full CI matrix includes `uv` and locked `[dependency-groups] dev` (`protobuf`) dependencies matching `uv.lock`.

## Acceptance criteria

- [x] AC-01: `.github/workflows/ci.yml` parses cleanly as YAML, `uv lock --check --no-sources` passes, and `test_distribution_namespace_ownership.py`, `test_namespace_pair_conformance.py`, and OneDev `local-verify` suites pass.
- [x] AC-02: `./project/governance-check.sh` and `wellman check` both pass with 0 errors, and publication completes independently.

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
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
