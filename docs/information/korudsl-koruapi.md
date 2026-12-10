---
{"schema":"wellmanifest.docs/document/v1","id":"korudsl-koruapi","kind":"information","version":1,"title":"korudsl and koruapi public integration surfaces","status":"accepted","owner":"semcod/koru","created":"2026-12-10","updated":"2026-12-10","review_after":"2027-06-10","source_revision":"9fb5fc4d99afb70ca577b84b0bf115e52e43a1c6","affected_repositories":["semcod/koru"],"evidence":["https://github.com/semcod/koru/blob/main/scripts/public_api_inventory.py"],"scope":"repository"}
---

# korudsl and koruapi public integration surfaces

<!-- docs:section purpose -->
This document is the maintained reference for the two integration packages that
ship in the same wheel as `koru`: `korudsl` (bidirectional scenario DSL) and
`koruapi` (every integration surface — CLI, HTTP, MCP, dashboard). It replaces
the pre-0.6 root-level document, which the documentation policy can no longer
accept because it carries no metadata and does not live under a declared kind
directory.

<!-- docs:section scope -->
Covered here: the surfaces a caller may rely on for `korudsl` and `koruapi`,
including the dashboard module split and its public entry points. Not covered
here: the full symbol inventory (that is generated, see evidence) and the 44
`koruapi` modules that no reference has documented yet. The `koru` package itself
is documented elsewhere in this repository.

<!-- docs:section evidence -->
The machine-readable inventory is authoritative for symbol coverage:

```bash
python3 scripts/public_api_inventory.py --package koruapi --package korudsl
python3 scripts/public_api_inventory.py --package koruapi --package korudsl \
  --check docs/information/korudsl-koruapi.md
```

The audit separates three states: public symbols in the modules referenced here
that this document does not mention (expected to stay empty); names mentioned here
that no scanned module defines, such as standard-library members or sibling wheel
packages; and modules with public symbols that no reference covers yet.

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
koru api http --project .          # alias: koru api serve
curl http://127.0.0.1:8790/api/v1/integrations
```

### koruapi — dashboard, MCP and local hub

| Legacy | koruapi CLI | Port |
|--------|-------------|------|
| `koru serve` | `koru api dashboard` | 8765 |
| `koru mcp-serve` | `koru api mcp` | stdio |
| `koru local-serve` | `koru api local` | 18766 |

The legacy commands remain as shims that delegate to `koruapi`.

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
The 44 `koruapi` modules with public symbols that this reference does not cover
remain undocumented; the inventory lists them and measures the gap. Names such as
`BaseHTTPRequestHandler` or `serve_forever` appear here as recognised terminology
but are defined by the standard library, not by these packages. The pre-0.6
document at `docs/korudsl-koruapi.md` is still present and still served by links
that have not migrated yet; it is frozen because the policy gate rejects edits to
it.

<!-- docs:section next_actions -->
Retire the legacy `docs/korudsl-koruapi.md` and repoint the remaining links from
the root `README.md` (a governance workstream change). Document further
`koruapi` modules incrementally, using the audit to prove each step. Re-run the
drift audit before each release so the documented surface cannot silently rot.

