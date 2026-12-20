# Ticket 520: Route bounded Python refactoring requests to GitEv planning

- **ID**: ticket-520
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-20

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user’s continuation of the GitEv,
Koru and Willman routing investigation. Select a local GitEv plan for explicit
single-file Python refactors. Keep model dispatch, application and publication
under the existing controller. No remote effects requested.

## Acceptance criteria

- [x] AC-01: Recognize bounded Python requests and the Willman health template.
- [x] AC-02: Keep unrelated mentions, mixed changes and unsafe paths out of automatic setup.
- [x] AC-03: Verify a real plan with the existing slice reader and detect input drift.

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

## Willman handoff

For the continuation with Willman ticket 665, the controller needs the same
non-writing health selector in dry runs and a narrower plan for one approved
function. A behavior retry uses fixed guidance in the pinned prompt. Do not
copy raw queue lessons into model messages.

## Local verification

Use the Koru virtual environment with the checkout's src, packages/*/src
and GitEv's semcod/gitev and semcod/uriops on PYTHONPATH. The NLP, Semcod
contract and slice reader suites passed 325 tests. Replaying two synthetic
Willman tickets produced one verified slice each, stable after SQLite restart.

The controller can call plan_health_ticket(ticket, root, bundle, tests=...)
after admission or apply_nl("Uprość clamp w calc.py", project=root,
gitev_bundle=bundle) with a fresh private destination. Retain the returned
pin for prepare_slice. A planned receipt does not mark the task complete.

## Projan follow-up

The operator continued the integration investigation after observing that eight
Polish and English single-function paraphrases were rejected or mapped to status.
Accept those bounded forms and preserve the original mixed-task refusals.
Both NLP entry points accept an optional `gitev_tests` tuple for the selected
test files, passed through the existing GitEv plan validator. The controller
still supplies the project and private bundle directory.
Exact requests to run known Semcod tools, including Projan, now require a
registered operation and its arguments instead of starting Koru automation.

Local validation covered 340 tests across NLP, the Semcod contract and GitEv
slice verification. Both NLP clients accepted all 17 single-function prompts
and rejected GitEv selection for all 33 unrelated or mixed requests.
