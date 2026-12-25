# Ticket 533: Require controller admission for governed queue patches

- **ID**: ticket-533
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-24

## Goal and scope

Successor of ticket-529: the same source and test changes, written by Coding
Agent for issue #737 (PLF-24626) and never published, because its repository
test gate was wrong (ticket-530, ticket-532) and its lease had been released.

The patch queue accepted an environment flag, an intent file or a local lease
file as permission to write in a governed repository. It now requires the
controller's authenticated answer for the exact repository, ticket, worktree,
branch, owner, scope and fencing cursor. Commit hooks always run.

Effect on operators: without `KORU_WRITER_ADMISSION_PROFILE` and
`KORU_WRITER_ADMISSION_PROFILE_SHA256` the queue refuses patches in governed
repositories. Installations running from this checkout change at merge; lanes on
pinned runtimes need a profile before their next upgrade.

SESSION_EXECUTION_AUTHORIZATION: on 2026-12-24 the owner, told of this effect,
approved archiving ticket-529 and publishing the change under a new ticket.

## Acceptance criteria

- [x] AC-01: Environment flags, intent files and local lease files no longer admit a writer.
- [x] AC-02: A missing, unavailable or mismatched controller answer is refused with a structured reason.
- [x] AC-03: A failing commit hook prevents the commit and promotion.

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
| Estimated effort | 60 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
