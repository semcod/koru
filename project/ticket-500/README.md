# Ticket 500: Capture both documentation styles in the public API drift audit

- **ID**: ticket-500
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-09

## Goal and scope

Regression in the audit delivered by ticket-499 (#787). The documented-symbol
pattern only matched a bare `` `name` ``, so a reference that writes
`` `serve()` `` or `` `build_dashboard_handler(config)` `` was reported as
**undocumented** even though it is documented. On the real
`docs/korudsl-koruapi.md` this produced 7 false positives (for example
`bind_serve_server`, `build_server`, `read_serve_endpoint`).

Scope: one pattern in `scripts/public_api_inventory.py` plus a regression test.

## Acceptance criteria

- [x] AC-01: The audit captures bare, call-style (`name()`) and signature-style (`name(args)`) documentation.
- [x] AC-02: A call-style or signature-style mention is not reported as `implementedButUndocumented`.
- [x] AC-03: Genuinely undocumented public symbols are still reported.
- [x] AC-04: Real-document capture rises from 21 to 26 identifiers; `bind_serve_server` and `build_dashboard_handler` are no longer false positives.

## Verification evidence

- `python3 -m pytest tests/test_public_api_inventory.py -q` - **8 passed**
- `./project/governance-check.sh` - `GOV-PASS: passed (0 errors, 0 warnings)`
- Manual: `--check docs/korudsl-koruapi.md` now leaves only genuine gaps (`serve_endpoint_path`, `DashboardHTTPServer`).

## Not claimed

This does not update `docs/korudsl-koruapi.md`; documentation lives in the
`integration` workstream and remains a separate ticket.
