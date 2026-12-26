# Ticket 547: Resolve coru.cli patch targets in cli_reexec helpers

- **ID**: ticket-547
- **Owner**: agent:antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-26

## Goal and scope

After extracting `packages/coru/src/coru/cli_reexec.py` from `coru.cli`, internal helper calls inside `cli_reexec` still called module-local symbols instead of the `coru.cli` facade. As a result, `monkeypatch.setattr(coru_cli, "_project_venv_python", ...)` and `monkeypatch.setattr(coru_cli, "_repo_root", ...)` were ignored:
- 3 `test_maybe_reexec_*` tests failed in CI (and silently called `os.execve` to replace the local `pytest` process with `coru status`, exiting `0` at test #34).

Adding a tiny `_facade(name, default)` lookup via `sys.modules.get("coru.cli")` restores the documented facade contract without circular imports.

## Acceptance criteria

- [x] AC-01: Internal calls in `cli_reexec.py` resolve through `coru.cli` when loaded, with module-local defaults otherwise.
- [x] AC-02: All `reexec` tests and `packages/coru/tests` complete cleanly without replacing the `pytest` process, and governance check passes with 0 errors.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
