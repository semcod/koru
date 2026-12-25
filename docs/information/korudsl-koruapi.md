---
{"schema":"wellmanifest.docs/document/v1","id":"korudsl-koruapi","kind":"information","version":3,"title":"korudsl and koruapi public integration surfaces","status":"accepted","owner":"semcod/koru","created":"2026-12-10","updated":"2026-12-16","review_after":"2027-06-10","source_revision":"35cc748312200d7cb94bf4d8e3f7f05c0c6663ab","affected_repositories":["semcod/koru"],"evidence":["https://github.com/semcod/koru/blob/main/scripts/public_api_inventory.py","https://github.com/semcod/koru/blob/35cc748312200d7cb94bf4d8e3f7f05c0c6663ab/tests/test_semcod_protocols.py"],"scope":"repository"}
---

# korudsl and koruapi public integration surfaces

<!-- docs:section purpose -->
The Koru wheel ships two integration packages. Use `korudsl` for bidirectional
scenario translation and `koruapi` for CLI, HTTP, MCP and dashboard integrations.

<!-- docs:section scope -->
This reference covers the public integration commands, Semcod protocol
contracts and dashboard entry points. Run the inventory for a complete list
of symbols. The core Koru package has its own documentation.

<!-- docs:section evidence -->
Use the machine-readable inventory to check for drift in the documented modules.

```bash
python3 scripts/public_api_inventory.py --package koruapi --package korudsl
python3 scripts/public_api_inventory.py --package koruapi --package korudsl \
  --check docs/information/korudsl-koruapi.md --fail-on-drift
```

The audit lists public symbols missing from this document and names with no
matching definition. It lists modules outside the reference separately.

<!-- docs:section content -->
### korudsl — bidirectional scenario DSL

| Direction | CLI |
|-----------|-----|
| DSL → library JSON | `koru dsl to-library scenario.dsl` |
| library → DSL | `koru dsl to-dsl library.json` |
| Round-trip | `koru dsl roundtrip scenario.dsl` |

### koruapi — catalog and invoke

```bash
koru api list
koru api invoke scan.apply --method dry_run --body '{}'
koru api invoke dsl.to_library --body '{"dsl":"GOAL: t\nSET x=1\n"}'
```

### koruapi — HTTP integration API (port 8790)

```bash
koru api --project . http          # alias: koru api serve
curl http://127.0.0.1:8790/api/v1/integrations
```

### koruapi — dashboard, MCP and local hub

| Legacy | koruapi CLI | Port |
|--------|-------------|------|
| `koru serve` | `koru api dashboard` | 8765 |
| `koru mcp-serve` | `koru api mcp` | stdio |
| `koru local-serve` | `koru api local` | 18766 |

The legacy commands remain as shims that delegate to `koruapi`.

### Semcod communication contract

Koru exposes one adapter per catalog entry. Use the same tool identifier for
the CLI integration `semcod.regix`, the MCP tool `"koru_semcod_regix"`, the DSL
entity `"regix"` and the process URI `proc://semcod/regix`. The current catalog
contains 38 entries. Discover the installed version before choosing an action.

```bash
export KORU_ACTIVITY_LOG=0
koru api invoke semcod --method schema
koru api invoke semcod --body '{"query":"opisz regix"}'
koru api invoke semcod --body '{"uri":"proc://semcod/regix","payload":{"action":"check","path":"src"}}'
koru api invoke semcod.testwins --body '{"action":"evidence","evidence":{"checks":3,"issues":1}}'
```

The environment setting keeps human activity output out of JSON on stdout.
Inspect `$.success`, `$.errors`, `$.data.result` and `$.meta.traceId` even when the CLI
process exits successfully. A failed gate preserves its measurements.
`data.gateway.receipt` carries a per-call URN and outcome. A receipt for an
inventory lookup or supplied evidence describes that operation only.

| Action | Available to | Interpretation |
| --- | --- | --- |
| `"describe"` (default) | Every entry | Discover the installation signal and input schema. No analyzer runs. |
| `"evidence"` | Every entry | Review caller-reported integer counters. Require at least one check and a nonnegative issue count. |
| `"check"` | Regix, Code2LLM, Code2Logic, Redup, Testless, TestQL, Docval, Vallm, Pyqual, Testwins, SUMD, Mdflow and Planfile | Run the registered local analyzer. Require an applicable scope and a working executable. |

Paths are relative to the project selected by the host. Use a single file for
Vallm, a folder containing `pyqual.yaml` for Pyqual and a documentation folder
or its parent for Docval. TestQL discovers patterns. Running a GUI or API suite
is a separate operation. The adapter exposes no deployment or cleanup action.

Start the stdio transport with `koru mcp-serve --project .` or the loopback HTTP
service with `koru api --project . http`. Set `KORU_PROJECT_ROOT` explicitly
for an MCP host that inherits an existing project setting. Clients can list
the tools with `tools/list` and call `"koru_semcod_regix"` with
`{"action":"check","path":"src"}`. The shared `"koru_semcod"` tool accepts
`{"query":"opisz regix"}`. For failures, inspect MCP `result.isError` and the JSON
result in the text content.

| HTTP interface | Request |
| --- | --- |
| `GET /api/v1/schema` | Discover API, MCP, REST and deployment registry definitions. |
| `POST /api/v1/query` | `{"query":"describe regix"}` or `{"query":"sprawdź regix"}` |
| `POST /api/v1/dsl` | `{"entity":"regix","operation":"query","arguments":{"action":"describe"}}` |
| `POST /api/v1/dsl` | `{"uri":"proc://semcod/regix","payload":{"action":"check","path":"src"}}` |
| `POST /api/v1/invoke` | `{"integration_id":"semcod.regix","body":{"action":"describe"}}` |

Polish and English phrases use exact normalized matches. Unknown or compound
requests fail validation. To prioritize measurements locally, the host may set
`KORU_SEMCOD_SLM=qwen3:4b`. Add `"prioritize":true` to an evidence or check
request. The existing Ollama selector verifies a maximum of 8 billion parameters
and receives numeric metrics and predefined categories. A missing model or
unsupported command does not produce a successful check.

The exported Dockuri registry is a disabled, expiring discovery snapshot.
It cannot grant execution authority or provide durable replay. The adapters
belong to Koru. Clients can connect to the shared Koru server for all 38 tools.

#### Scoped validation and Planfile repairs

| Analyzer | Input | Result |
| --- | --- | --- |
| Testwins | YAML file or directory with `configs/audit.yaml` | Validates the audit configuration without launching a browser. |
| SUMD | Markdown file or directory with `SUMD.md` | Counts known document validation errors. A malformed validator response makes the measurement incomplete. |
| Mdflow | Markdown file or directory with `README.md` | Counts headings, code blocks and links. Generated Markdown stays in scratch storage. |
| Planfile | Project root with `.planfile/config.yaml` | Reads all sprints through `executable-queue` and returns aggregate counts. No ticket bodies are returned. |

Use an installed Planfile CLI with `executable-queue` support. If the project
environment shadows a compatible executable, set `KORU_PLANFILE_CMD` on the
host to its absolute path ending in `/planfile`, without arguments. The
adapter reports `"unsupported_version"` for an unrecognized queue command.
A count of blocked tickets describes queue state and does not fail the scan.

Preview proposals in the target checkout. Use the same options on the write
command after reviewing the output.

```bash
koru scan --semcod-tool mdflow --path README.md --format json
koru scan --semcod-tool planfile --format json
koru scan --semcod-tool regix --path src --limit 1 --format json
```

Adding `--apply` to an explicit local scan can create tickets and trigger
the project's configured tracker synchronization. Use `KORU_PLANFILE_SYNC=0`
for local-only creation. MCP, HTTP and the generic Semcod integration expose
read-only checks. Ticket creation is available through the scan CLI.

```bash
KORU_PLANFILE_SYNC=0 koru scan --semcod-tool regix --path src --limit 1 --format json --apply
```

Only complete scans of fresh local observations can write. Imported reports
and artifact scans cannot be applied. Confirmed errors take priority over
warnings. An optional `--slm qwen3:4b` selection ranks findings of equal
priority. Koru applies the limit before duplicate detection. A repeated
finding for the same tool, category and scope can therefore consume the
limit without creating a ticket. Fleet admission can block creation or
restrict the batch to one ticket.

Inspect `$.planfile.suggestions`, `$.planfile.applied`,
`$.planfile.skipped_as_duplicate` and `$.planfile.skipped_create_failed`.
A successful write preserves the original quality result. Exit code 1 means
a quality gate failed. Code 2 indicates incomplete coverage, invalid input,
denied admission or a failed write. A complete scan without failed gates
returns 0. Creating a ticket does not execute the repair.

#### Coverage and verification

On 2026-12-16 the local source survey matched 35 of the 38 catalog entries to
checkouts. It found no standalone checkout for Protogate, Sumr or Ticket2DSL.
Searches for MCP handlers and HTTP server declarations left native server
support unconfirmed in Costs, Docval, Gitev, Goal, Mdflow, Metrun, Prefact,
Projan, Regix and Testless. A process URI, a client or a documentation
example alone cannot confirm a running server. Check a native server with
`tools/list` and a read-only `tools/call` before relying on it.

For all 38 Koru adapters, verify that `"describe"` and `"evidence"` return
`"executed":false`. Only the 13 analyzers listed above accept `"check"`.
For the remaining 25 entries the caller supplies the counters. Keep the
original report alongside its receipt. To extend execution coverage, first
define the allowed command and scope, parse a real result, test failures
and confirm that MCP, HTTP and CLI agree on the result.

The same survey validated the following upstream revisions. Test counts
cover the contract suites at the recorded revisions. They do not measure
repository governance or deployment readiness.

| Wellmanifest repository | Revision | Tests passed | What Koru consumes |
| --- | --- | ---: | --- |
| [mcp](https://github.com/wellmanifest/mcp/tree/14a2cd5a12913b8d9b6e738c23c43c7faddfb9ef) | 14a2cd5 | 10 | Operation registry and admission fields |
| [nl-api-llm](https://github.com/wellmanifest/nl-api-llm/tree/c5df291ec3c5be64bc5d064b5bb10fadf529200c) | c5df291 | 28 | API registry and binding round trips |
| [nl-dsl-llm](https://github.com/wellmanifest/nl-dsl-llm/tree/1887ff25964d0def06115dd9a91a69078801c37b) | 1887ff2 | 47 | DSL command and result, HTTP and MCP contracts |
| [nl-uri-dsl-llm](https://github.com/wellmanifest/nl-uri-dsl-llm/tree/f00fa94374d701fa8a11121615130853c68a8233) | f00fa94 | 58 | Process URI and MCP gateway receipt |

At revision c5df291 the API registry JSON Schema accepts extra endpoint
fields. Validate nested MCP bindings with the registry loader as well.
After exporting a registry, compare binding names and schemas before using
it in another process.

| Module | Public surface |
| --- | --- |
| `koruapi/semcod_protocol.py` | `arguments()`, `phrases()`, `definition()`, `endpoint()`, `contracts()`, `openapi_paths()` derive declarations from the catalog. |
| `koruapi/semcod_execute.py` | `resolve()`, `measure()`, `dispatch()` interpret and validate requests and return DSL results. |
| `koruapi/semcod_adapters.py` | `specs()`, `invoke_semcod()`, `wrap_call()`, `http()` bind these results to each transport. |

To verify the installed schemas, point `WELLMANIFEST_STANDARDS_ROOT` at a
checkout containing `mcp`, `nl-api-llm`, `nl-dsl-llm` and `nl-uri-dsl-llm`
and run `tests/test_semcod_protocols.py` with pytest and jsonschema. Without
the checkout, the test validates the embedded schemas, required fields and
transport bindings offline.

### Dashboard module split

| Module | Public surface |
|--------|----------------|
| `koruapi/dashboard_serve.py` | `ServeConfig`, `serve()`, `start_serve_background()`, `bind_serve_server()`, `build_server()`, `read_serve_endpoint()`, `write_serve_endpoint_file()` — owns the serve lifecycle and the shared bound-dashboard summary. |
| `koruapi/dashboard_serve_utils.py` | Port-locking helpers, the bind retry loop (`_bind_fixed_port` / `_bind_auto_port`), `serve_endpoint_path(project)` for the `.planfile/.koru/serve-endpoint.json` location, the JSON I/O around it, and `DashboardHTTPServer` — a ThreadingHTTPServer whose handler threads are daemons and whose `server_close()` never waits for them, so a live SSE stream or keep-alive request cannot stall shutdown. |
| `koruapi/dashboard_routes.py` | `build_dashboard_handler(config)` — the request handler with one method per `GET`/`POST` route (`/api/dashboard`, `/api/context`, `/api/topology`, `/api/runtime-context`, `/api/handoff`, `/api/tickets/*`). |
| `koruapi/dashboard_template.html` | Single-file HTML/CSS/JS for the operator dashboard, read at first `GET /`. |

### Integration ids (sample)

`context.build`, `doctor.run`, `scan.apply`, `queue.loop`, `gate.regix`,
`autopilot.status`, `autopilot.drive`, `planfile.tickets`, `mcp.list_tickets`,
`mcp.run_ticket`, `dsl.to_library`, `dsl.to_dsl`, `dsl.roundtrip`, `topology.read`

<!-- docs:section limitations -->
The inventory lists 44 modules with public symbols outside this reference.
The dashboard uses the standard library's `http.server.BaseHTTPRequestHandler`
and `socketserver.BaseServer.serve_forever`. The legacy document at
`docs/korudsl-koruapi.md` remains frozen while links migrate here.

<!-- docs:section next_actions -->
Retire the legacy `docs/korudsl-koruapi.md` and repoint the remaining links from
the root `README.md` (a governance workstream change). Document further
`koruapi` modules incrementally, using the audit to prove each step. Re-run the
drift audit before each release so the documented surface cannot silently rot.

