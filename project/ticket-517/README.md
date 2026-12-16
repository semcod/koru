# Ticket 517: Preview bilingual Semcod tool descriptions through ApiFit in koru api ask

- **ID**: ticket-517
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

Add a preview-only ask action using local Semcod contracts and the optional ApiFit library. Keep action, argv and tool identity constrained by Koru.

SESSION_EXECUTION_AUTHORIZATION: User requested further Semcod integrations of ApiFit for natural-language ask and regression checks.

## Acceptance criteria

- [x] AC-01: koru api ask returns inert Polish and English command previews from the current Semcod catalog via ApiFit or the native matcher when absent.
- [x] AC-02: Reject unknown, conflicting or executable requests and never dispatch a tool, shell or model. Existing API entry points remain compatible.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 68/100 |
| Complexity | L |
| Estimated effort | 71 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
