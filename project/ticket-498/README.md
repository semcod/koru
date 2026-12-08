# Ticket 498: Expose --version flag in koru-wup-testql CLI (#785)

- **ID**: ticket-498
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-08

## Goal and scope

Expose `-V` / `--version` introspection in `koru-wup-testql` (`src/koru/wup_testql_compat.py`) before delegating via `os.execvp`, and cover it with unit and subprocess tests in `tests/test_wup_testql_compat.py` to resolve `PYTHON-DIST-002` (closes #785).

## Acceptance criteria

- [x] AC-01: `koru-wup-testql --version` and `-V` exit `0` and print `koru-wup-testql <version>` without invoking `os.execvp`.
- [x] AC-02: `tests/test_wup_testql_compat.py` and `ruff` pass; `PYTHON-DIST-002` on `koru-wup-testql` is resolved and `./project/governance-check.sh` passes.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
