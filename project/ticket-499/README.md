# Ticket 499: Add a machine-readable public API inventory and drift audit

- **ID**: ticket-499
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-09

## Goal and scope

REF-087-07 asks for an audit of the current public API. `docs/korudsl-koruapi.md`
is a hand-maintained table last touched on 2026-05-22 and cannot answer what the
code exports today. This ticket adds an AST-only generator plus a drift audit so
the inventory is reproducible and the documentation gap becomes measurable.

Allowed implementation scope:
- `scripts/public_api_inventory.py` — read-only CLI (`--source-root`, `--package`, `--check`, `--fail-on-drift`, `-o`, `--format json|text`)
- `tests/test_public_api_inventory.py` — CLI contract tests

Non-goals: importing scanned packages (optional runtime dependencies must not
change the audit), editing documentation automatically, and assigning
stability levels without an authoritative source.

## Acceptance criteria

- [x] AC-01: The inventory is deterministic (same inputs → byte-identical JSON) and lists only module-level public functions/classes with their kind.
- [x] AC-02: Private names (`_`-prefixed) never appear in the public list; a literal `__all__` is reported when a module declares one.
- [x] AC-03: `--check` reports drift in both directions without touching the reference document: `documentedButMissingFromSource`, `documentedButNotModuleLevel`, `implementedButUndocumented` (scoped to modules the document references), plus `referencedModules` and `unreferencedModulesWithPublicSymbols`.
- [x] AC-04: Input errors fail closed with exit code 2 and a JSON `error` (unknown package, missing source root, missing document); `--fail-on-drift` exits 1 when drift is found.
- [x] AC-05: JSON goes to stdout (machine-parseable); `--format text` keeps the same field names.

## Audit result on this head (evidence, not a claim of full documentation)

```
schema: koru.public-api-inventory/v1.audit
packages: 2 modules: 50 publicSymbols: 213
documentedCount: 16  implementedCount: 227  inSync: false
referencedModules: koruapi/dashboard_routes.py, koruapi/dashboard_serve.py, koruapi/dashboard_serve_utils.py
implementedButUndocumented (7): DashboardHTTPServer, bind_serve_server, build_dashboard_handler,
  build_server, read_serve_endpoint, serve_endpoint_path, write_serve_endpoint_file
documentedButMissingFromSource (4): BaseHTTPRequestHandler, koru, koruide, serve_forever
unreferencedModulesWithPublicSymbols: 44
```

Interpretation: the reference document covers 3 modules and names 16 identifiers,
while the two packages export 213 module-level public symbols across 50 modules.
Updating `docs/korudsl-koruapi.md` belongs to the `integration` workstream (it
owns `docs/**`), so it is deliberately not changed here; this ticket delivers the
measurement and the fail-closed tool.

## Verification evidence

- `python3 -m pytest tests/test_public_api_inventory.py -q` — 7 passed
- `python3 scripts/public_api_inventory.py --package korudsl --format json` — valid inventory
- `./project/governance-check.sh` — `GOV-PASS: passed (0 errors, 0 warnings)`

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 60/100 |
| Complexity | M |
| Estimated effort | 51 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
