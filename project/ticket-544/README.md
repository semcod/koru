# Ticket 544: Verify the Ollama warmup and loaded model before local benchmark prompts

- **ID**: ticket-544
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-26

## Goal and scope

Guard the local benchmark in bench-adopt-01 (PLF-26012) against a substituted
or unconfirmed Ollama model. Check the warmup reply and loaded process before
sending any case. Keep the existing unavailable exit and the separate scoring
step. This closes only the runner's identity check.

SESSION_EXECUTION_AUTHORIZATION covers the operator's request to implement and
supervise project continuity through Reactor. This ticket covers the Koru
benchmark script, offline regression tests and protected publication. It grants
no model execution, independent evaluation, routing, queue or service changes.

## Acceptance criteria

- [x] AC-01: Require an exact local installation, a completed load for the requested model and a matching loaded digest, context and CPU placement before chat.
- [x] AC-02: Stop on missing, inconsistent or ambiguous identity without publishing answers or continuing to another case.
- [x] AC-03: Exercise refusal and valid cold and warm runs with synthetic responses only.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 51 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
