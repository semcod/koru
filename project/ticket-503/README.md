# Ticket 503: adopt the wellmanifest baseline files that fleet adoption cannot write on main

- **ID**: ticket-503
- **Owner**: agent:claude
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-11

## Goal and scope

Add the baseline declarations that fleet adoption could not write on `main`
(`.governance/local-ci-publication.json`, `.governance/standard-requirements.json`), prepared by `agent:antigravity` and idle since 2026-12-11.

Set `coordination.idleTakeover.idleMinutes` from 15 to 10. The owner asked for this
on 2026-12-12, permanently. The matching default is wellmanifest/new-project#755; an
upgrade of the standard keeps the value set here.

## Acceptance criteria

- [x] AC-01: The manifest carries 10 minutes and the governance gate passes.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
