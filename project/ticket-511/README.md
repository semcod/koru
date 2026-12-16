# Ticket 511: Bridge verified GitEv slice jobs into Koru repair run facts

- **ID**: ticket-511
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the continuation request for small-model refactoring with GitEv and Koru. Deliver only the declared paths, verify and request independent review.

## Acceptance criteria

- [x] AC-01: Record only verified GitEv slice metadata through Koru repair run facts.
- [x] AC-02: Load one request on demand and reject wrong runs, scope changes, input drift and untrusted paths.
- [x] AC-03: Exercise the existing broker and the live GitEv integration without modifying the separate CLI pilot.

## Integration

Call `koru.repair_runs.gitev_slm.prepare_slice(store, run.id, bundle=bundle, pin=pin, urn=urn)` with the plan pin from the controller. Only the returned `messages` belong in the coding request. Repeat verification on every retry. A live test with the GitEv ticket-049 reader covers a SQLite restart and reference-file drift. The combined repair and PR-profile suites passed 293 tests and 33 subtests.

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
