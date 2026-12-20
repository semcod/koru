# Ticket 521: Preserve explicit repair inputs with compatible Planfile

- **ID**: ticket-521
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-20

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user’s continuation of the GitEv and Projan integration. Planfile 0.1.123 loses explicit provider and completion inputs. Require the verified 0.1.129 minimum and keep the lock consistent.

## Acceptance criteria

- [x] AC-01: Update and verify the dependency lock for both supported Python versions.
- [x] AC-02: Verify real SDK round trips and provider rejection with the compatible release.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 40/100 |
| Complexity | M |
| Estimated effort | 43 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->


## Local validation

uv resolved 241 packages with Planfile 0.1.129 and its new transitive
subactor-procache 0.1.0 dependency. All other dependency package records
are unchanged. Offline lock checks passed with Python 3.12 and 3.13.
A fresh Python 3.12 environment synced from the lock with the planfile
extra and passed dependency compatibility checks.

Ten real SDK round trips retained provider, model, completion contract,
verification profile and context fields. The shell/OpenCode analytical
and refactoring examples stopped before central preflight and left their
tickets unchanged. All model calls were replaced by failure sentinels.
The standard explicit shell-provider suite has 21 passing tests and two
existing failures where the examples omit the required completion
contract. The same failures were reproduced with the compatible release
in the prior isolated guest.

The generic GitEv provider name still reaches the central queue route.
The separate queue change is blocked by ticket-446's reserved paths and
uncommitted OpenCode adapter. Its exact scope and test evidence are
preserved in the local recovery outbox.
