# Ticket 545: Fix UnboundLocalError in nlpshim export_trace and missing TYPE_CHECKING import in SupervisorService

- **ID**: ticket-545
- **Owner**: agent:antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-26

## Goal and scope

Fix both remaining `F821` findings in `semcod/koru`:
1. `packages/nlpshim/src/nlpshim/conversation_test_api.py:71`: remove premature `del conversation_id` which raised `UnboundLocalError` on line 74 whenever `payload.get("conversationId")` was empty.
2. `packages/coru/src/coru/supervisor/service.py:32`: add `if TYPE_CHECKING: from coru.supervisor.http_server import SupervisorHTTPServer` while keeping the lazy runtime import on line 96 unchanged.

`SESSION_EXECUTION_AUTHORIZATION`: Autonomous continuation (`"kontynuuj"`) performing verified `F821` bug fixes in `semcod/koru`. Protected publication only.

## Acceptance criteria

- [x] AC-01: `ruff check --select F821` passes across the repository with 0 errors (2 -> 0).
- [x] AC-02: `export_trace("conv-test-1")` returns `conversationId == "conv-test-1"` without raising `UnboundLocalError`, `pytest` supervisor tests pass, and `./project/governance-check.sh --no-cache` / `--actor ci` pass.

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
