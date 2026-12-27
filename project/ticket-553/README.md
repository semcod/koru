# Ticket 553: Remove an unchanged staging worktree that holds a seeded ignored file

- **ID**: ticket-553
- **Owner**: agent:claude
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-27

## Goal and scope

Koru copies the files a patch will touch into a fresh staging worktree. When such
a file is ignored by Git, the later emptiness check saw that copy as output and
kept the tree. `semcod/prefact` collected 662 identical worktrees this way
(about 1.3 million files), which made `monag` and the lane start time out.

An ignored seed that still has its seeded content no longer keeps the tree. A
changed seed, any other ignored output, and every tracked or untracked change
still do. Worktrees left by earlier runs are not touched.

## Authorization

`SESSION_EXECUTION_AUTHORIZATION`: the owner asked on 2026-12-27 to create and
carry out tickets for problems that recurred in the last 12 hours.

## Acceptance criteria

- [x] AC-01: A staging worktree with only an unchanged ignored seed is removed.
- [x] AC-02: A changed seed or any other ignored output keeps the worktree.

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
