# Ticket 518: Repair a stale absolute koru MCP command instead of reporting it configured

- **ID**: ticket-518
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-17

## Goal and scope

Fix Planfile PLF-26007. `koru_mcp_configured()` reported the koru MCP server as
configured whenever an `mcpServers.koru` entry existed, even when its command
was a path that does not exist. `_maybe_upgrade_koru_command()` only rewrote a
bare `koru`. On this host 13 repositories had `.vscode/mcp.json` pointing at a
missing `/usr/local/bin/koru`, so the IDE MCP server stayed off while the
operator pipeline reported it as configured.

A command given as a path must now be an executable file. Otherwise the entry
is reported as not configured, with the command in the message, and
provisioning rewrites it to the resolved `koru`. A bare `koru` keeps its
meaning, because the IDE resolves it with its own PATH.

## Acceptance criteria

- [x] AC-01: A missing or non-executable command path is reported as not configured and repaired by provisioning, while a working path is left unchanged.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

## Verification

6 new tests in `tests/test_mcp_provision.py`. On the previous implementation 4 of
them fail: missing path, non-executable path, provisioning repair and
auto-provision repair. All 22 tests in the file pass with the fix. The related
selection `-k "mcp or operator_pipeline or provision"` passes, 109 tests, and
ruff is clean.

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
