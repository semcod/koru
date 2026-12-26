# Ticket 552: Fix final two clean-CI coru package tests in cli_readiness and cli_diagnose

- **ID**: ticket-552
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-26

## Goal and scope

In `coru CI/package-tests` run `52009427304` (PR #841), 172/174 tests passed; only 2 failed when `koru` and `koruide` were not installed:
1. `test_auto_readiness_gate_restarts_stale_daemon`: `ide_detection.terminal_host_kind()` fell back to `"system"` without `koruide`, even when `_terminal_shell_context()` returned `terminal_integrated=True`. Fixed in `packages/coru/src/coru/cli_readiness.py` (`if terminal_integrated and terminal_kind == "system": terminal_kind = "integrated"`).
2. `test_attempt_plugin_self_heal_retries_until_status_ok`: when `_import_koru_readiness_module()` returned `None`, the fallback loop bypassed `_repair_reload_ide()` / `_repair_connect_plugin()` and spawned `python -m koru.cli`. Fixed in `packages/coru/src/coru/cli_diagnose.py` by trying `_repair_reload_ide` and `_repair_connect_plugin` first and only falling back to `_run_koru_lane` when `.ok` is false.

## Acceptance criteria

- [x] AC-01: All 174 `packages/coru/tests` tests pass with `koru` and `koruide` imports blocked, and governance check passes with 0 errors.
