# Ticket 496: Remove leaked KORU_GOVERNED_WORKTREE_OK mutation in promotion and fix CI-only test assumptions

- **ID**: ticket-496
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-07

## Goal and scope

Remove the dead `os.environ["KORU_GOVERNED_WORKTREE_OK"] = "1"` process-wide leak from `src/koru/queue/transaction/promotion.py`, add a regression test in `tests/test_queue_governed_patch_admission.py`, exclude `.planfile/` in `tests/test_ticket_command_batch.py` fixture repos, and match `planfile_lifecycle_command` `ticket` arguments cleanly in `tests/test_execution_lease_watcher.py`.

## Acceptance criteria

- [x] AC-01: All admission, retention, batch sync, lease watcher, OneDev `local-verify` tests, and `ruff check` pass with zero errors (including clean `XDG_CONFIG_HOME`).
- [x] AC-02: Native `./project/governance-check.sh` passes with 0 errors and 0 warnings and independent Validator publication succeeds.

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
