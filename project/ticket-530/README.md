# Ticket 530: Declare the repository test gate as npm verify

- **ID**: ticket-530
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-23

## Goal and scope

The root `package.json` belongs to the editor plugin workspace, so tools that
detect the test gate ran `npm test`. That compiles the plugins, needs their
dependencies installed, and does not test the Python code. On 2026-12-23 it
ended a finished Coding Agent change (issue #737) with exit code 127.

Declare `verify`, which such tools prefer: the four test files of the protected
verification, plus the test files changed on the branch.

SESSION_EXECUTION_AUTHORIZATION: on 2026-12-23 the owner approved running the
Koru task through Willman again; this repairs what stopped it.

## Acceptance criteria

- [x] AC-01: `npm run verify` runs the protected Python tests.
- [x] AC-02: Test files changed on the branch are added.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 44/100 |
| Complexity | M |
| Estimated effort | 48 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
