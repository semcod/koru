# Error Catalog — semcod/koru

Consumer error catalog required by the `wellmanifest/logs` standard for `semcod/koru`.

## Bundled Logs Contract Reference

- Bundled contract: `src/koru/data/wellmanifest-logs-contract-v0.3.json` (`wellmanifest.logs/contract-bundle/v1`, diagnostic `LOGS-VALIDATION-001`).

## Operational Error Surface

Operational failures across the `koru` CLI and autonomous ticket, scan, patch, and governance pipelines under `src/koru/` currently surface through structured JSON diagnostics, standard Python exceptions, subprocess exit status checks, and `LOGS-VALIDATION-001` contract validation rather than consumer-specific `errors/{CODE}.md` error codes.

## Emitted Structured Error Codes

| Code | Runbook | Summary |
| --- | --- | --- |

## Runbook Registration Rule

Per `wellmanifest/logs`, whenever `src/koru/` introduces a custom structured error code `{CODE}`, register it in the table above with a corresponding `errors/{CODE}.md` runbook.
