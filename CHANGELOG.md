# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.459] - 2026-08-06

### Fixed
- ``koru ide doctor`` skips ``trustedPublishers.missing`` when classic Cursor
  exthost already activated the Koru VSIX (state.vscdb may lack ``semcod`` while
  the extension still loads from ``--extensions-dir``).

## [0.1.458] - 2026-08-06

### Fixed
- ``koru ide doctor --ide cursor`` prefers classic Cursor ``--user-data-dir`` when
  known (``CURSOR_CLASSIC_USER_DATA_DIR`` / ``KORU_CURSOR_USER_DATA_DIR``,
  ``.koru/config.json`` ``ides.cursor.user_data_dir``, or existing
  ``/tmp/cursor-classic-c2004-userdata``) so ``extension.not_activated`` is not
  false-negative against Agents/glass logs under ``~/.config/Cursor``.

## [0.1.457] - 2026-08-06

### Fixed
- ``koru autopilot drive/status`` no longer treats Taskfile ``KORU_AUTOPILOT_INSTANCE=auto``
  as the bare ``koru-autopilot.sock`` lane when ``--ide`` selects a concrete IDE
  (parity with ``koru ide doctor``).

## 0.1.455

- fix(doctor): sync koru-autopilot-vscode package-lock root version to 0.2.13 (clears lock_version_mismatch WARN)

## [0.1.438] - 2026-07-29

### Fixed
- Fix ruff-sorted-imports issues (ticket-92db80b0)

## [Unreleased]

### Documentation

- Split [command execution](docs/SERVICE/COMMAND_EXECUTION.md), [CI gates](docs/SERVICE/CI_COMPLETION_GATES.md) and [post-run verification](docs/SERVICE/POST_RUN_VERIFICATION.md) into compact guides; correct timeout and persistence details while preserving legacy links.

### Added
- **todo2code → planfile → ticket2dsl** idle chain: useful code-change plans
  become human-review planfile tickets by default; explicitly contracted LLM
  tickets use patch mode, hygiene archives junk paths, direct source patches
  are quarantined for the manifest transaction, and ticket2dsl work units are
  refreshed. CLI:
  `koru ide discover-todo2code`, `koru ide ticket2dsl`,
  `koru ide code-change-autonomy`.
- Path usefulness filter shared by koru and todo2code (rejects venv,
  site-packages, binaries, analysis dumps, globs, governance and participant
  files).

### Security
- todo2code discovery now includes deterministic `project/ticket-*`
  communication without allowing it to become an autonomous patch target.
- Removed todo2code patch self-approval; automatic execution requires a named
  target-project capability contract and always enters Koru's manifest path.
- Docker projects fail closed unless `koru.yaml` declares the Compose service
  and container commands used by the todo2code verification gate.

### Fixed
- Git no longer tracks ``.tillm/logs/latest.json``, which every ``tillm`` run rewrote,
  so running ``tillm`` leaves the checkout clean (ticket-524)
- The dev environment now installs Starlette's preferred `httpx2` test-client
  transport, and legacy injector bridge tests explicitly assert their expected
  deprecation warnings instead of leaking five warnings into every full run.
- Runtime readiness now treats a missing project-local virtualenv as aligned,
  avoiding a false warning for Node-only and other non-Python queue projects;
  installed Koru identity/version checks remain independent.
- Idle autonomous cycles now report the empty queue as information on the
  first occurrence and suppress repeated operator guidance, quick-action audit
  commands, unused control-route diagnostics, and human decision narration
  while the idle streak remains unchanged. Structured cycle summaries and the
  durable decision trace continue to be emitted.
- `cycle_trace` no longer depends on import order: cycle-only runtime helpers
  are late-bound and type-only dependencies stay behind `TYPE_CHECKING`,
  removing the `cycle_trace → cycle_finalize → cycle_trace` import loop.
- A plain skipped cycle with an idle queue and no waiting ticket is now
  persisted as `idle_no_ticket` instead of the misleading `unknown` decision.
- Autonomous shutdown now treats repeated SIGTERM delivery as idempotent, so
  a wrapper-forwarded second signal cannot interrupt cleanup and force systemd
  to wait for `TimeoutStopSec` before killing the process.
- Queue executor failures now increment Planfile's persisted attempt counter,
  reopen the ticket while `execution.max_attempts` has budget, and block only
  after the final allowed attempt. Failed lifecycle transitions fail closed.
- The typed Planfile lifecycle gateway now supports `ticket fail` and
  `ticket ready`, with a CLI compatibility path for published Planfile 0.1.117.

### Added
- The TestQL bridge now delegates scenario resolution and batch execution to
  the public `testql.verification` contract from TestQL 1.2.62. Successful
  responses include the versioned result schema plus canonical request/result
  hashes, and Koru no longer imports private TestQL runner symbols.
- The env2llm registry bridge now consumes the public, typed service factory
  from env2llm 0.1.14 and includes its canonical service descriptor plus
  request/descriptor hashes in every successful response. Service construction
  and caching are no longer duplicated inside Koru.
- Failed autonomous shell drives now append a deduplicated
  `[KORU-SHELL-DRIVE] provider-exhausted` note to the active ticket when every
  provider in the fallback queue is out of limits/credits; the ticket remains
  open and the same remediation is printed in the live loop log.
- Subactor repair template ships **`executor.kind=llm`** and **`inputs.llm_model`**
  (defaults from `LLM_MODEL` env). `acceptance_criteria` mirrors verify command
  for planfile import. Queue **`hydrate_subactor_repair_ticket`** restores
  stripped patch policy; verify also reads `acceptance_criteria` and
  `execution.max_attempts` maps to patch retry budget.
- Subactor `development_defect` **repair ticket template** (`subactor-development-repair`):
  packaged YAML under `templates/planfile/`, loader in `koru.queue.ticket_templates`,
  docs in `docs/subactor-development-repair-template.md`, regression test
  `tests/test_subactor_repair_ticket_template.py`. Policy: `patch_mode`, branch
  promotion, worktree, `max_patch_attempts=2`, local `node --test` verify — no
  Plesk/DNS/`--apply`.
- Queue patch tickets may set `inputs.max_patch_attempts` (overrides
  `KORU_QUEUE_PATCH_RETRIES` for mechanical diff retries).

### Changed
- Project tracking now keeps only active checkboxes in `TODO.md`; completed
  roadmap work and the 50 resolved prefact findings from the 2026-07-18
  snapshot are recorded here instead of being mixed into the backlog, and
  their exact duplicate entries were removed from the active generated slice.
- Completed stages inside still-open roadmap initiatives are now progress
  notes rather than completed tasks, making the remaining acceptance work
  explicit.
- Historical changelog fragments now use explicit development/supplemental
  headings instead of duplicating the current `Unreleased` or canonical
  release headings; their original content and recorded dates are preserved.

### Completed roadmap work
- Established the ADR-005 isolated-worktree transaction, durable manifest and
  evidence bundle, capability contracts, single-use Ed25519 grant identifiers,
  Subactor development-defect template, provider fallback audit notes, and the
  controlled `STARTER-597`/`STARTER-598` self-improvement path.
- Completed P0-1 mutation/capability inventory and P0-4 end-to-end evidence
  binding, including proposal, manifest, verification, authorization, version,
  and execution-binding hashes.
- Completed VOL-2 and DEP-7 by moving test-only shadow packages out of the
  production namespace and enforcing the boundary in wheel/import checks.
- Completed DEP-0's validated dependency-boundary inventory and DEP-3's typed,
  bounded Gillm actuator integration.

## [0.1.460] - 2026-08-10

### Docs
- Update README.md

## [0.1.459] - 2026-08-10

### Other
- Update package-lock.json

## [0.1.456] - 2026-08-06

### Docs
- Update README.md

## [0.1.454] - 2026-08-06

### Fixed
- ``koru ide doctor --fix`` no longer treats Taskfile ``KORU_AUTOPILOT_INSTANCE=auto``
  as the bare ``koru-autopilot.sock`` lane when a concrete IDE is selected.

## [0.1.453] - 2026-08-06

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.452] - 2026-08-06

### Fixed
- Skip code2llm CC scan tickets for SCREAMING_SNAKE constants, Node
  ``__dirname``/``__filename``, and common test-runner hooks (``describe``/``it``).

## [0.1.451] - 2026-08-06

### Docs
- Update README.md

### Test
- Update tests/test_scan.py

## [0.1.450] - 2026-08-06

### Docs
- Update README.md

### Test
- Update tests/test_scan.py

## [0.1.449] - 2026-08-06

### Docs
- Update README.md

## [0.1.448] - 2026-08-05

### Docs
- Update README.md

### Test
- Update tests/test_doctor.py

### Other
- Update package-lock.json
- Update uv.lock

## [0.1.447] - 2026-08-03

### Docs
- Update README.md

### Test
- Update tests/test_doctor.py

## [0.1.446] - 2026-08-03

### Docs
- Update README.md

### Test
- Update tests/conftest.py
- Update tests/test_agents.py
- Update tests/test_autonomous_runtime.py
- Update tests/test_autonomous_startup.py
- Update tests/test_init.py

## [0.1.445] - 2026-08-03

### Docs
- Update README.md

### Other
- Update packages/koruide/src/koruide/plugin_version.py
- Update plugins/koru-autopilot-cursor/package.json

## [0.1.444] - 2026-08-01

### Docs
- Update README.md

## [0.1.443] - 2026-08-01

### Docs
- Update .intent-t2c-test/runs/20260730T182618Z-3f358da5/CODE_CHANGE.review.md
- Update .intent-t2c-test/runs/20260730T182618Z-3f358da5/team-summary.md
- Update .intent/runs/20260730T182849Z-49aa7e70/CODE_CHANGE.review.md
- Update .intent/runs/20260730T182849Z-49aa7e70/team-summary.md
- Update .intent/runs/20260730T183137Z-91a5afa3/CODE_CHANGE.review.md
- Update .intent/runs/20260730T183137Z-91a5afa3/team-summary.md
- Update CHANGELOG.md
- Update README.md
- Update docs/project-discovery-strategy.md
- Update docs/semcod-ticket-sources.md
- ... and 5 more files

### Test
- Update tests/test_code_change_autonomy.py
- Update tests/test_code_change_usefulness.py
- Update tests/test_llm_context.py
- Update tests/test_semcod_tools.py
- Update tests/test_ticket2dsl.py
- Update tests/test_ticket_hygiene.py
- Update tests/test_todo2code_autonomous_gate.py
- Update tests/test_todo2code_discovery.py

### Other
- Update .intent-t2c-test/latest.json
- Update .intent-t2c-test/runs/20260730T182618Z-3f358da5/CODE_CHANGE.review.json
- Update .intent-t2c-test/runs/20260730T182618Z-3f358da5/ast.intent.jsonl
- Update .intent-t2c-test/runs/20260730T182618Z-3f358da5/changelog.intent.jsonl
- Update .intent-t2c-test/runs/20260730T182618Z-3f358da5/code-change-plans.json
- Update .intent-t2c-test/runs/20260730T182618Z-3f358da5/code-change-source-patches.json
- Update .intent-t2c-test/runs/20260730T182618Z-3f358da5/communication.intent.jsonl
- Update .intent-t2c-test/runs/20260730T182618Z-3f358da5/configuration.intent.jsonl
- Update .intent-t2c-test/runs/20260730T182618Z-3f358da5/diagnostics.json
- Update .intent-t2c-test/runs/20260730T182618Z-3f358da5/document.intent.jsonl
- ... and 39 more files

## [0.1.442] - 2026-07-30

### Docs
- Update README.md

### Test
- Update tests/test_agent_availability.py
- Update tests/test_autonomous_cycle_drive_outcome.py

## [0.1.441] - 2026-07-30

### Docs
- Update README.md

### Test
- Update tests/conftest.py
- Update tests/test_agent_availability.py
- Update tests/test_agents.py
- Update tests/test_autonomous_cycle_drive_outcome.py
- Update tests/test_autonomous_cycle_events.py
- Update tests/test_autonomous_runtime.py
- Update tests/test_cli.py
- Update tests/test_cycle_orchestrator.py

## [0.1.440] - 2026-07-30

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_operator_reload.py
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_ide_reload.py
- Update tests/test_sync_plugin_version_script.py

### Other
- Update .gitignore
- Update packages/koruide/src/koruide/plugin_installer.py
- Update scripts/sync-plugin-version.py
- Update scripts/sync-vscode-plugin-version.py
- Update src/koru/assets/koru-autopilot-vscode/koru-autopilot-0.2.13.vsix

## [0.1.439] - 2026-07-30

### Docs
- Update CHANGELOG.md
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_qoder_ide_support.py

### Other
- Update app.doql.less
- Update planfile.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- ... and 8 more files

## [0.1.438] - 2026-07-22

### Docs
- Update README.md
- Update docs/IDE_PROTOCOL.md
- Update docs/architecture/autonomy-mutation-inventory.yaml
- Update docs/architecture/dependency-boundary-inventory.yaml
- Update docs/boundary-refactoring-proposal.md
- Update docs/interfaces/koru-interface-registry.yaml
- Update packages/koruide/README.md

### Test
- Update tests/test_docs_ide_control_surfaces.py

### Other
- Update .planfile/sprints/current.yaml
- Update package-lock.json
- Update packages/koruide/pyproject.toml
- Update packages/koruide/src/koruide/__init__.py
- Update packages/koruide/src/koruide/audit.py
- Update packages/koruide/src/koruide/chat_history.py
- Update packages/koruide/src/koruide/client.py
- Update packages/koruide/src/koruide/command_catalog.py
- Update packages/koruide/src/koruide/command_catalog_store.py
- Update packages/koruide/src/koruide/command_picker.py
- ... and 47 more files

## [0.1.437] - 2026-07-21

### Docs
- Update CHANGELOG.md
- Update README.md
- Update TODO.md
- Update docs/README.md
- Update docs/architecture/dependency-boundary-inventory.yaml
- Update docs/planfile-execution-gateway.md
- Update docs/subactor-development-repair-template.md

### Test
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_autonomous_readiness.py
- Update tests/test_autonomous_runtime.py
- Update tests/test_autopilot_route_cli.py
- Update tests/test_cycle_trace.py
- Update tests/test_decision_trace.py
- Update tests/test_healing_webhook_split.py
- Update tests/test_koruide_bridges.py
- Update tests/test_planfile_queue.py
- Update tests/test_planfile_sdk.py

### Other
- Update VERSION
- Update package-lock.json
- Update uv.lock

## [0.1.435] - 2026-07-20

### Docs
- Update CHANGELOG.md
- Update README.md
- Update TODO.md
- Update docs/architecture/dependency-boundary-inventory.yaml

### Test
- Update tests/test_deps_autorepair.py
- Update tests/test_package_deduplication.py
- Update tests/test_testql_bridge.py

### Other
- Update app.doql.less
- Update uv.lock

## [0.1.434] - 2026-07-19

### Docs
- Update CHANGELOG.md
- Update README.md
- Update TODO.md
- Update docs/architecture/dependency-boundary-inventory.yaml

### Test
- Update tests/fakes/env2llm/service/__init__.py
- Update tests/fakes/env2llm/service/factory.py
- Update tests/test_deps_autorepair.py
- Update tests/test_env2llm_registry.py
- Update tests/test_package_deduplication.py

### Other
- Update app.doql.less
- Update uv.lock

## [0.1.433] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update docs/architecture/dependency-boundary-inventory.yaml
- Update docs/architecture/volume-reduction-plan.yaml
- Update docs/docker-e2e-testing.md

### Test
- Update tests/test_gillm_ide_client.py
- Update tests/test_gillm_recovery_degradation_contract.py
- Update tests/test_package_deduplication.py
- Update tests/test_pyproject_metadata.py

### Other
- Update app.doql.less
- Update uv.lock

## [0.1.432] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update docs/architecture/dependency-boundary-inventory.yaml
- Update docs/architecture/volume-reduction-plan.yaml
- Update docs/plans/capture-providers-refactor.md

### Test
- Update tests/test_dependency_boundary_inventory.py
- Update tests/test_koruvision_capture.py
- Update tests/test_observe_providers_cli.py
- Update tests/test_provider_browser_upload.py
- Update tests/test_provider_obs.py
- Update tests/test_vision_provider_mime.py

## [0.1.431] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update docs/architecture/dependency-boundary-inventory.yaml
- Update docs/architecture/volume-reduction-plan.yaml

### Test
- Update tests/test_deps_autorepair.py
- Update tests/test_pyproject_metadata.py

## [0.1.430] - 2026-07-19

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_dependency_boundary_inventory.py
- Update tests/test_vdisplay_coordinate_contract.py

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- Update project/mermaid.export
- ... and 4 more files

## [0.1.429] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update docs/architecture/dependency-boundary-inventory.yaml
- Update docs/architecture/volume-reduction-plan.yaml

### Test
- Update tests/test_dependency_boundary_inventory.py
- Update tests/test_deps_autorepair.py
- Update tests/test_pyproject_metadata.py

### Other
- Update uv.lock

## [0.1.428] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update docs/architecture/dependency-boundary-inventory.yaml
- Update docs/architecture/volume-reduction-plan.yaml

### Test
- Update tests/test_dependency_boundary_inventory.py
- Update tests/test_deps_autorepair.py
- Update tests/test_distribution_namespace_ownership.py
- Update tests/test_pyproject_metadata.py
- Update tests/test_queue_contracts.py
- Update tests/test_queue_evidence.py

## [0.1.427] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_koruvision_capture.py
- Update tests/test_queue_evidence.py

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- Update project/mermaid.export
- ... and 3 more files

## [0.1.426] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_koruvision_capture.py
- Update tests/test_observe_providers_cli.py
- Update tests/test_proposal_envelope.py
- Update tests/test_provider_obs.py
- Update tests/test_provider_portal_screencast.py

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- Update project/mermaid.export
- ... and 3 more files

## [0.1.425] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update docs/architecture/dependency-boundary-inventory.yaml
- Update docs/architecture/volume-reduction-plan.yaml

### Test
- Update tests/test_dependency_boundary_inventory.py
- Update tests/test_deps_autorepair.py
- Update tests/test_distribution_namespace_ownership.py
- Update tests/test_koruvision_capture.py
- Update tests/test_observe_providers_cli.py
- Update tests/test_provider_portal_screencast.py
- Update tests/test_pyproject_metadata.py
- Update tests/test_screencast_session.py

### Other
- Update uv.lock

## [0.1.424] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update docs/architecture/dependency-boundary-inventory.yaml
- Update docs/docker-e2e-testing.md

### Test
- Update tests/test_dependency_boundary_inventory.py
- Update tests/test_deps_autorepair.py
- Update tests/test_volume_reduction_plan.py

### Other
- Update uv.lock

## [0.1.423] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update docs/architecture/autonomy-mutation-inventory.yaml
- Update docs/architecture/dependency-boundary-inventory.yaml
- Update docs/architecture/volume-reduction-plan.yaml
- Update docs/planfile-execution-gateway.md

### Test
- Update tests/fakes/env2llm/__init__.py
- Update tests/fakes/env2llm/integrators/__init__.py
- Update tests/fakes/env2llm/integrators/_service_factory.py
- Update tests/fakes/env2llm/probes/testql.py
- Update tests/fakes/env2llm/service/__init__.py
- Update tests/fakes/env2llm/service/registry_service.py
- Update tests/fakes/imgl/__init__.py
- Update tests/fakes/imgl/autodiag.py
- Update tests/fakes/imgl/freshness.py
- Update tests/fakes/nlp2imgl/__init__.py
- ... and 6 more files

### Other
- Update uv.lock

## [0.1.422] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update docs/architecture/dependency-boundary-inventory.yaml
- Update docs/architecture/volume-reduction-plan.yaml
- Update docs/package-extraction-plan.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_serve.py
- Update tests/test_volume_reduction_plan.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- ... and 6 more files

## [0.1.421] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update docs/README.md
- Update docs/architecture/dependency-boundary-inventory.yaml

### Test
- Update tests/test_proposal_envelope.py
- Update tests/test_queue_evidence.py
- Update tests/test_queue_transaction_phases.py

## [0.1.420] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update docs/architecture/dependency-boundary-inventory.yaml

### Test
- Update tests/test_dependency_boundary_inventory.py
- Update tests/test_queue_evidence.py

### Other
- Update schemas/dependency-boundary-inventory.schema.json

## [0.1.419] - 2026-07-19

### Docs
- Update README.md

## [0.1.418] - 2026-07-19

### Docs
- Update README.md
- Update TODO.md
- Update docs/architecture/adr/001-canonical-namespaces.md
- Update docs/architecture/adr/README.md
- Update docs/architecture/autonomy-mutation-inventory.yaml
- Update docs/proposal-envelope.md

### Test
- Update tests/test_autonomy_mutation_inventory.py
- Update tests/test_patch_result_public_api.py
- Update tests/test_planfile_queue.py
- Update tests/test_proposal_envelope.py

### Other
- Update schemas/autonomy-mutation-inventory.schema.json
- Update src/koru/data/proposal-envelope-v1.schema.json

## [0.1.417] - 2026-07-19

### Docs
- Update CHANGELOG.md
- Update README.md

### Test
- Update tests/test_autonomous_cycle_drive_outcome.py
- Update tests/test_shell_drive_finalize.py

### Other
- Update uv.lock

## [0.1.416] - 2026-07-19

### Docs
- Update README.md
- Update docs/llm-provider-configuration.md

### Test
- Update tests/test_shell_drive_finalize.py

### Other
- Update uv.lock

## [0.1.415] - 2026-07-19

### Docs
- Update README.md
- Update docs/llm-provider-configuration.md

### Test
- Update tests/test_shell_drive_finalize.py

### Other
- Update uv.lock

## [0.1.414] - 2026-07-18

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- Update project/mermaid.export
- ... and 3 more files

## [0.1.413] - 2026-07-18

### Docs
- Update README.md

### Test
- Update tests/test_repair_run_store.py

### Other
- Update src/koru/repair_runs/migrations/002_used_grants.sql

## [0.1.412] - 2026-07-18

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_repair_router.py

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- Update project/mermaid.export
- ... and 3 more files

## [0.1.411] - 2026-07-18

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_fleet_bootstrap.py
- Update tests/test_init.py
- Update tests/test_repair_model_router.py
- Update tests/test_subactor_bridge_e2e.py

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- ... and 6 more files

## [0.1.410] - 2026-07-18

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_queue_journal.py

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- Update project/mermaid.export
- ... and 5 more files

## [0.1.409] - 2026-07-18

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- ... and 4 more files

## [0.1.408] - 2026-07-18

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_queue_transaction_phases.py

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- ... and 6 more files

## [0.1.400] - 2026-07-17

### Added
- ``koru fleet bootstrap`` (alias ``koru fleet init``): discover sibling git
  projects under a parent workspace folder and ensure each has ``.planfile/``
  + ``.planfile/.koru/policy.yaml`` so ``koru fleet ls`` / ``koru fleet up``
  can see them. Flags: ``--dry-run``, ``--umbrella``, ``--include`` /
  ``--exclude`` globs, ``--depth``, ``--allow-non-git``. Soft-ensure path
  writes **only** a missing policy stub when planfile tickets already exist
  — never requires ``--force`` for fleet coverage (fixes the ticket-clobber
  failure mode documented under 0.1.399). ``--force`` remains available but
  off by default and warned. Module: ``koru/fleet_bootstrap.py``; docs:
  [`docs/koru-fleet.md`](docs/koru-fleet.md). Tests:
  ``tests/test_fleet_bootstrap.py``.

## [0.1.399] - 2026-07-17

### Improved
- MCP planfile tools accept ``project`` / ``project_dir`` / ``cwd`` aliases for ``project_root`` (avoids KeyError when agents pass the natural name).
- ``koru_list_tickets`` returns ``counts``, ``queue_status``, and ``suggested_actions`` when the filtered queue is idle; supports ``status=waiting_input``.
- ``koru_propose_edits`` adds ``workflow_hints`` (≤80-line patch budget / oversized split guidance) for large tickets.

## [0.1.395] - 2026-07-17

### Fixed
- Fix import-optimization issues (ticket-4603a223)
- Fix import-dependencies issues (ticket-df205f37)
- Fix import-optimization issues (ticket-1e0b52b4)
- Fix import-dependencies issues (ticket-44036f4e)
- Fix ast-unused-imports issues (ticket-66d233d7)
- Fix string-concat-fstring issues (ticket-abcf75e9)
- Fix import-optimization issues (ticket-0e0675a1)
- Fix ast-unused-imports issues (ticket-6ca25b81)
- Fix ast-sorted-imports issues (ticket-2003a5f3)
- Fix ast-string-concat issues (ticket-713b73d3)
- Fix string-concat-fstring issues (ticket-8446f655)
- Fix import-dependencies issues (ticket-ab162c0f)
- Fix import-optimization issues (ticket-bc985376)
- Fix ast-unused-imports issues (ticket-6a8a2589)
- Fix ast-sorted-imports issues (ticket-ed1fa3d3)
- Fix ast-string-concat issues (ticket-c2439955)
- Fix string-concat-fstring issues (ticket-7155728d)
- Fix import-dependencies issues (ticket-5b806dd2)
- Fix import-optimization issues (ticket-40aae4d6)
- Fix ast-unused-imports issues (ticket-94baf3cd)
- Fix import-dependencies issues (ticket-b9ce56ee)
- Fix import-optimization issues (ticket-5ea53f67)
- Fix ast-unused-imports issues (ticket-ac7ca43e)
- Fix string-concat-fstring issues (ticket-93166df5)
- Fix import-dependencies issues (ticket-b694bc4d)
- Fix import-optimization issues (ticket-2af63376)
- Fix import-dependencies issues (ticket-ed34fdb6)
- Fix import-optimization issues (ticket-293a7ecd)
- Fix ast-unused-imports issues (ticket-f608585d)
- Fix ast-duplicate-imports issues (ticket-ccbc71dd)
- Fix ast-wildcard-imports issues (ticket-66868c69)
- Fix unimport-duplicate-imports issues (ticket-f4350ab8)
- Fix unimport-star-imports issues (ticket-1917a5ea)
- Fix importchecker-duplicate-imports issues (ticket-80f191a3)
- Fix import-dependencies issues (ticket-746ac2d6)
- Fix ast-unused-imports issues (ticket-7156e8f4)
- Fix ast-sorted-imports issues (ticket-1862e086)
- Fix import-dependencies issues (ticket-abf07aa7)
- Fix import-optimization issues (ticket-05c02cb0)
- Fix ast-unused-imports issues (ticket-6f21b911)
- Fix ast-sorted-imports issues (ticket-dc66c3a2)
- Fix string-concat-fstring issues (ticket-4b853675)
- Fix unused-imports issues (ticket-b09dc4af)
- Fix string-formatting issues (ticket-f76a82d7)
- Fix import-dependencies issues (ticket-25f959fa)
- Fix import-optimization issues (ticket-783c4248)
- Fix ast-unused-imports issues (ticket-006b41b0)
- Fix ast-duplicate-imports issues (ticket-d3baaf53)
- Fix ast-wildcard-imports issues (ticket-038758b7)
- Fix unimport-duplicate-imports issues (ticket-85850fba)
- Fix unimport-star-imports issues (ticket-f0609993)
- Fix importchecker-duplicate-imports issues (ticket-d3ec7cc9)
- Fix import-dependencies issues (ticket-8afa9d13)
- Fix import-optimization issues (ticket-dddd889b)
- Fix ast-unused-imports issues (ticket-868d1f1f)
- Fix ast-sorted-imports issues (ticket-b40c574d)
- Fix ast-string-concat issues (ticket-f9136c7e)
- Fix string-concat-fstring issues (ticket-46b911c3)
- Fix unused-imports issues (ticket-6f04c0af)
- Fix import-dependencies issues (ticket-2b692356)
- Fix import-optimization issues (ticket-2191a359)
- Fix ast-unused-imports issues (ticket-1dbcce41)
- Fix ast-unused-imports issues (ticket-250ab82b)
- Fix unused-imports issues (ticket-aa9532e9)
- Fix import-dependencies issues (ticket-94367989)
- Fix import-optimization issues (ticket-b7e3cc45)
- Fix ast-unused-imports issues (ticket-5028cefc)
- Fix import-dependencies issues (ticket-9fa60b38)
- Fix import-optimization issues (ticket-97776831)
- Fix ast-unused-imports issues (ticket-7e2aa429)
- Fix ast-sorted-imports issues (ticket-70aaab1a)
- Fix string-concat-fstring issues (ticket-69fb928f)
- Fix import-dependencies issues (ticket-5eac066d)
- Fix import-optimization issues (ticket-914927ab)
- Fix ast-unused-imports issues (ticket-ccba79ab)
- Fix ast-sorted-imports issues (ticket-4b6180ca)
- Fix import-dependencies issues (ticket-a7a79afb)
- Fix import-optimization issues (ticket-b61c694b)
- Fix ast-unused-imports issues (ticket-da1c08d5)
- Fix ast-sorted-imports issues (ticket-aa3efda4)
- Fix ast-print-statements issues (ticket-4a2eeef5)
- Fix ruff-print-statements issues (ticket-dd9e31cd)
- Fix ruff-sorted-imports issues (ticket-1c546e89)
- Fix import-dependencies issues (ticket-68210ed0)
- Fix import-optimization issues (ticket-eff4f2f3)
- Fix ast-unused-imports issues (ticket-21a5e622)
- Fix ast-sorted-imports issues (ticket-445d7189)
- Fix ast-print-statements issues (ticket-81428cd8)
- Fix ruff-print-statements issues (ticket-30f65748)
- Fix import-dependencies issues (ticket-0707b1cd)
- Fix import-optimization issues (ticket-6df48be4)
- Fix ast-sorted-imports issues (ticket-f9655854)

## Historical development notes before 0.1.407

### Added
- Project-aware IDE proposal: koru now proposes the IDE/agent lane from the
  project's own config markers (`.claude`/`CLAUDE.md` → claude-code,
  `.cursor` → cursor, `.windsurf` → windsurf, `.aider.conf.yml` → aider,
  `.gemini` → gemini-cli). `recommend_agent_for_project()` prefers a hinted
  available lane over the generic preference order, the public
  `propose_ide_for_project()` persists the decision to
  `.planfile/.koru/ide-proposal.json`, and `koru autonomous up --ide auto`
  uses the proposal instead of the first shell client found on PATH
  (explicit `--ide` / `KORU_TILLM_CLIENT` still override).
- Drive prompts now carry an explicit "Git discipline" contract (stage only
  your own files by path, commit new files together with the code that
  imports them, never `git add -A`/`git commit -a`, descriptive messages) —
  appended wherever the Planfile handoff block is (ticket, fallback,
  escalation and ide_work prompts).
- Post-drive guard against swept-up operator work: the pre-drive snapshot now
  records the dirty/untracked *paths*, and after a drive the cycle compares
  the drive's commit range against them. When an agent commit absorbed files
  that were already modified before the drive, the loop prints a warning and
  emits `DriveCommitAbsorbedForeignChanges` with the absorbed paths.
- Machine-wide kill-switch: `koru off [--reason]` / `koru on` / `koru status
  [--json]`. A single marker (`~/.config/koru/killswitch`, or
  `KORU_GLOBAL_DISABLE=1`) silences koru across every repository on the host:
  the CLI refuses agent subcommands (exit 3, diagnostic commands stay usable),
  a running autonomous loop stops cleanly at the next cycle boundary
  (`AutonomousStopped` with `reason=global_killswitch`), the
  `prepare-commit-msg` co-author hook stays silent (checked in pure shell),
  and the shipped systemd user units gain
  `ConditionPathExists=!%h/.config/koru/killswitch` so `systemctl start`
  becomes a no-op while disabled. `koru on|off|status` never re-exec into a
  project venv (older venvs predate the subcommands), and the kill-switch
  guard runs in the invoking install *before* any project-venv re-exec, so
  stale project installs are covered too.

### Fixed
- `koru autonomous up --replace-existing` no longer SIGTERMs externally
  managed `wup watch` processes when the run was started with an explicit
  `--no-wup-watch`: the replace sweep includes WUP watchers only when this
  run will manage WUP itself. Previously an external watcher (e.g. its own
  systemd unit with `Restart=on-failure`) was killed ~1 s after koru started
  and never came back.
- `koru --init --force` (`materialize_to_planfile` in `bootstrap.py`)
  silently overwrote an existing `.planfile/sprints/<sprint>.yaml` with a
  fresh scaffold — every ticket, done or open, gone the instant the write
  landed, with zero backup. Projects that gitignore `.planfile/` entirely
  (a common, deliberate choice — it's local runtime state, not shared team
  state) had no recovery path at all. Reproduced live 2026-07-06: restoring
  fleet-wide koru coverage required `--init --force` on 3 projects to add
  the missing `.planfile/.koru/policy.yaml` marker; this destroyed 30 real,
  non-scaffold tickets in one of them (`.planfile` gitignored there), only
  partially recoverable by hand from conversation history — the other two
  projects had `.planfile/sprints/` git-tracked and were fully recovered via
  `git checkout`. Fixed by writing a timestamped backup
  (`<sprint>.yaml.bak-<unix-ts>`) of the previous sprint file immediately
  before the destructive overwrite, surfaced in both `ImportReport.summary()`
  and `InitReport.summary()` ("sprint backup: ... (previous tickets)").
  `.planfile/sprints/*.bak-*` added to the auto-managed `.gitignore` block
  so the backup doesn't pollute git status for projects that *do* track
  `.planfile/sprints/`. Verified: 4 new tests
  (`tests/test_bootstrap.py::test_overwrite_backs_up_previous_sprint`,
  `test_first_write_creates_no_backup`,
  `tests/test_init.py::test_re_init_with_force_backs_up_previous_sprint`,
  plus the pre-existing force/overwrite tests still pass unchanged — 47
  across both files total).

### Added
- `koru fleet up` / `koru fleet ls` (`koru/cli_fleet.py`): a supervisor that
  discovers every project with a koru LLM-agent policy
  (`.planfile/.koru/policy.yaml`) under a workspace root and runs one
  supervised `koru autonomous up --project <p> --replace-existing` child
  process per project — a single broker-style service (like an MQTT broker
  managing many topics) instead of one hand-configured systemd unit per
  project. Restarts a project's child after `--restart-backoff-seconds` if
  it exits, and periodically re-discovers newly `koru --init`-ed projects
  (`--rescan-interval-seconds`) without needing a restart. Process-level
  isolation is deliberate — one project's crash/resource use can't take
  down another's loop. 17 new tests (`tests/test_cli_fleet.py`), plus a
  live smoke test (2 synthetic projects, verified child spawn + clean
  SIGTERM shutdown of both). Docs + mermaid/ASCII architecture diagrams +
  deployable systemd unit: [`docs/koru-fleet.md`](docs/koru-fleet.md),
  [`examples/systemd/koru-fleet.service.example`](examples/systemd/koru-fleet.service.example).

### Fixed
- **`_command_project()` (`autonomy/operator/operator_processes.py`)
  resolved a relative `--project` argument (almost always `.` — the common
  invocation shown by `koru --doctor`'s own recovery hint,
  `koru autonomous up --project . --replace-existing`) against the
  *checking* process's own current directory instead of the *target*
  process's.** Two completely unrelated `koru autonomous up` instances for
  different projects, each started with `--project .` from their own
  directory, could resolve to the *same* absolute path whenever the
  checking process's cwd happened to equal the other instance's original
  cwd — `--replace-existing` would then kill a perfectly healthy, unrelated
  project's autonomous loop, believing it was "the same project already
  running." Reproduced live in this session by a `koru fleet up` child for
  a synthetic test project killing an unrelated, hours-old, real
  `koru autonomous up --project . --replace-existing` instance for a
  different project. This is a strong candidate for at least some of the
  autonomous loop's observed unreliability ("why doesn't it stay running")
  — any two relatively-invoked instances anywhere on the machine were at
  risk, not just deliberately-concurrent ones. Fixed by resolving the
  relative path against that process's own cwd (`_process_cwd(pid)`,
  already computed by the caller for exactly this purpose) instead of the
  checking process's `Path.cwd()`. Verified with 11 new tests
  (`tests/test_operator_processes_project_matching.py`) — including a
  direct reproduction of the two-unrelated-instances scenario — plus the 3
  existing `--replace-existing`/existing-process tests in
  `tests/test_autonomous.py` still pass. This function had zero prior test
  coverage.
- `shell_drive_finalize.finalize_shell_drive_ticket` always ran `ticket done`
  + `queue.post_run_verify` unconditionally, even when the same ticket had
  already been resolved (done/canceled) by a concurrent actor — a human, or
  another koru/agent session working the same planfile queue — while this
  lane's own vendor-CLI drive (`claude -p ...`, can take minutes) was still
  in flight. If that redundant verify run then hit *any* unrelated failure
  (env drift, a transient kill, a slow-suite timeout), the finalize path
  reopened a ticket that was already correctly finished, producing the
  confusing "verify FAILED → reopened" churn observed live in this session:
  the autonomous shell-drive loop and a concurrently-working Claude Code
  session both had `STARTER-576` open at once. Added
  `_ticket_already_resolved()` — a cheap `planfile ticket show` status check
  before touching the ticket at all — so an already-done/canceled ticket is
  left alone instead of being re-verified and potentially reopened.
  Best-effort: any lookup failure (timeout, bad JSON, non-zero exit) is
  treated as "not resolved" so the existing done+verify path still runs
  unchanged in the common case.
  Verified: `tests/test_shell_drive_finalize.py` — 2 new tests (skips
  done+verify when already done; proceeds normally when still open) plus 4
  existing tests updated for the new `ticket show` call now issued first.
  All 11 pass.

### Added
- Test coverage for `koru.autonomy.cycle.cycle_post_drive` (20 tests:
  `_drive_effect_payload`, `_submitted_but_no_effect`,
  `_snapshot_before_drive`, `_post_drive_ticket_id`, `_update_drive_count`,
  `_emit_drive_effect_if_needed`, `_maybe_emit_llm_evaluation` (including
  exception-swallowing behavior), `_maybe_emit_improved_prompt` gating) and
  `koru.autonomy.cycle.cycle_orchestrator` (11 tests: `_drive_result_
  autopilot_status`'s full branch coverage — idle/waiting-ticket-closed
  decision kinds, ok/manual-focus/submit-unverified/plain-failure reply
  shapes — and `_plugin_gate_recovery_key`'s dedup-key construction).
  Both modules previously had zero dedicated tests despite being critical
  to the autonomous drive loop. The heavier IDE-plugin-reconnect machinery
  in `cycle_orchestrator` (`_plugin_gate_status`, `_attempt_plugin_gate_
  recovery`, `_handle_autopilot_phase`) is intentionally not covered here —
  it requires deep mocking of live IDE/plugin client state with low
  confidence the mocks reflect real plugin behavior; left for follow-up
  with real integration fixtures rather than mocked ones that would give
  false confidence.

## [0.1.407] - 2026-07-18

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.406] - 2026-07-18

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_planfile_queue.py

### Other
- Update package-lock.json
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- ... and 4 more files

## [0.1.405] - 2026-07-18

### Docs
- Update README.md

## [0.1.404] - 2026-07-18

### Docs
- Update README.md

### Test
- Update tests/test_planfile_queue.py

## [0.1.403] - 2026-07-18

### Docs
- Update README.md
- Update SUMD.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_planfile_queue.py

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- ... and 5 more files

## [0.1.402] - 2026-07-18

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_planfile_queue.py

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- Update project/mermaid.export
- ... and 3 more files

## [0.1.401] - 2026-07-18

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_planfile_queue.py

### Other
- Update app.doql.less
- Update package-lock.json
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- ... and 8 more files

## [0.1.398] - 2026-07-17

### Docs
- Update README.md
- Update docs/README.md
- Update docs/docker-e2e-testing.md
- Update docs/pipeline-design.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/e2e/README.md

### Other
- Update Taskfile.yml
- Update examples/docker/koru-e2e.Dockerfile
- Update packages/coru/src/coru/cli.py
- Update packages/coru/src/coru/cli_dispatch.py
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- ... and 7 more files

## [0.1.397] - 2026-07-17

### Docs
- Update README.md
- Update docs/pipeline-design.md
- Update project/README.md
- Update project/context.md

### Other
- Update packages/coru/src/coru/cli.py
- Update packages/coru/src/coru/cli_lane.py
- Update packages/coru/src/coru/cli_reexec.py
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- ... and 6 more files

## [0.1.396] - 2026-07-17

### Docs
- Update CHANGELOG.md
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/pipeline-design.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_vdisplay_env_session.py

### Other
- Update app.doql.less
- Update packages/coru/src/coru/cli.py
- Update planfile.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 8 more files

## Supplemental historical notes for 0.1.395 (2026-07-17, part 1)

### Docs
- Update README.md
- Update docs/README.md
- Update docs/pipeline-design.md
- Update docs/plans/observation-mesh-plan.md
- Update project/README.md
- Update project/context.md

### Other
- Update plugins/koru-autopilot-shared/src/bridge-paste.ts
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- ... and 4 more files

## [0.1.394] - 2026-07-16

### Docs
- Update CHANGELOG.md
- Update README.md

## [0.1.393] - 2026-07-16

### Docs
- Update README.md

## [0.1.392] - 2026-07-16

### Docs
- Update README.md

### Other
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/sprints/current.yaml
- Update package-lock.json
- Update uv.lock
- Update wup.yaml

## [0.1.391] - 2026-07-06

### Docs
- Update README.md

### Other
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-cursor/package.json
- Update plugins/koru-autopilot-windsurf/package.json
- Update uv.lock
- Update wup.yaml

## [0.1.390] - 2026-07-06

### Docs
- Update CHANGELOG.md
- Update README.md

### Test
- Update tests/test_bootstrap.py
- Update tests/test_init.py

### Other
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/sprints/current.yaml
- Update wup.yaml

## [0.1.389] - 2026-07-06

### Docs
- Update README.md

## [0.1.10] - 2026-07-05

### Fixed
- Fix unused-imports issues (ticket-7379859a)
- Fix string-concat issues (ticket-706f74be)
- Fix wildcard-imports issues (ticket-e4076af4)
- Fix unused-imports issues (ticket-c58b5f6e)
- Fix wildcard-imports issues (ticket-db32be2c)
- Fix wildcard-imports issues (ticket-15fa8a9f)
- Fix unused-imports issues (ticket-a0a11851)
- Fix wildcard-imports issues (ticket-7e65702d)
- Fix unused-imports issues (ticket-51c747ff)
- Fix unused-imports issues (ticket-2739fb0a)
- Fix wildcard-imports issues (ticket-81357646)
- Fix unused-imports issues (ticket-294c3529)
- Fix string-concat issues (ticket-f70f5ba2)
- Fix unused-imports issues (ticket-73e7a543)
- Fix string-concat issues (ticket-e49d0d05)
- Fix unused-imports issues (ticket-7925a9fa)
- Fix string-concat issues (ticket-c0c50856)
- Fix unused-imports issues (ticket-8c747b8c)

## Historical development notes before 0.1.388

### Added
- **One-question onboarding** — `koru auto` on a fresh project asks a single
  strategy question and auto-picks a sensible leaf ticket; budget configurable
  via `KORU_ONBOARDING_MAX_QUESTIONS` (`0` none, `all` full interview).
  `run_wizard(max_questions=…)` in `koru.wizard`.
- **Shell-lane autonomy** — `--ide auto` on editor-less hosts auto-selects the
  first vendor CLI on PATH (`KORU_AUTO_SHELL_CLIENT=0` opts out); shell-client
  tokens abort loudly when tillm is unavailable instead of silently driving an
  editor lane; cross-lane rescue routes a failed tillm drive through the GUI
  chain when an editor is running (`shell_client_rescued_from` marker).
- **Doctor `lane_dependencies` probe** — verifies the selected lane's deps
  (tillm + client CLI for shell lanes, gillm for GUI fallbacks); the
  `planfile_binary` probe now actually executes a pinned `KORU_PLANFILE_CMD`.
- **tillm as core dependency** (`tillm>=0.1.35`) + registry contract tests
  (`tests/test_tillm_registry_contract.py`) guarding `--ide` choices and
  offline fallback token lists against registry drift (added `cline`).
- Dashboard lane picker lists detected vendor CLIs (`· CLI` entries) next to
  editors; PATH-fallback shell-agent detection when tillm is missing.

### Fixed
- **`KORU_PLANFILE_CMD` fallback** — a pinned command whose environment lacks
  the planfile module no longer kills every queue tick: warn-once + automatic
  fallback to auto-resolution (c2004 field incident).
- gillm imports in `koru.agent_backend_runtime` and `koruide` degrade softly
  on hosts without gillm (actuation returns `ok=False` instead of an import
  crash).
- `packages/coru` CLI split regressions repaired (19 red tests → green):
  restored `_repo_root()` call graph, readiness gate ordering, `apply_nl`
  fallback to the plan chain.

### Changed
- **Module splits (MI gates)** — `autopilot/cli_snapshot` → `cli_snapshot_lines`;
  `autonomous_loop_runner` (1245 L, MI 4.9) → 4 `autonomous_loop_*` modules +
  facade (MI 33–55); `autonomous_cycle` (1519 L, MI 5.8) → 4 `autonomy/cycle_*`
  modules + 717-line facade (MI 32.9); dsl2coru `grammar.py` deduplicated
  (−310 lines) and `bus.dispatch` CC 14→9. Zero functions above CC 15
  repo-wide after four vdisplay_client refactor waves (peak was CC 84).
- IDE identity maps consolidated into `koruide` (`ide_binary_candidates`,
  `ide_window_name`); `KNOWN_IDES` now covers jetbrains/antigravity.
  Migration plan status: `docs/boundary-refactoring-proposal.md`.

### Added
- **imgl vision integration** — vision-guided UI fallback for Koru:
  `koru/integrations/imgl_client.py` (nlp2imgl / rest2imgl :8219),
  `ImglDesktopBackend`, `try_imgl_gui_fallback()` in autonomous drive chain,
  MCP `koru_imgl_execute` + `transport=imgl` on `koru_desktop_uri_handle`,
  dsl2coru verbs `UI_CAPTURE` / `UI_TYPE` / `UI_KEY` / `UI_CLICK` / `UI_NL`,
  `imgl_command()` in `koru.control.v1`. Docs: [`docs/imgl-integration.md`](./docs/imgl-integration.md).
  Env: `KORU_IMGL_FALLBACK`, `KORU_IMGL_DESKTOP`, `KORU_IMGL_REST_URL`.
- **`coru calibration`** — end-to-end plugin probe for a lane: optional
  testql desktop/bridge prefight, socket alignment via `koru ide doctor
  --fix --gc-sockets`, then `koru autopilot drive --require-plugin` with
  strict focus/paste/submit verification. Works from an integrated IDE
  terminal. Flags: `--skip-desktop`, `--skip-bridge`, `--skip-fix`,
  `--probe-prompt`. Templates: `testql-scenarios/{ide}-desktop-calibration.oql`,
  `testql-scenarios/cli-coru_calibration.testql.toon.yaml`. Docs:
  [`packages/coru/README.md`](./packages/coru/README.md),
  [`docs/autopilot-quickstart.md`](./docs/autopilot-quickstart.md).
- **Koru Drive DSL — transparent per-step integration trace.** Every
  autopilot drive now emits one human-readable `[DSL]` line per
  integration step plus a final `[DSL] #999 act=drive` outcome line.
  The DSL is generated by `DriveOrchestrator.operation_trace_dsl()` /
  `drive_outcome_dsl()` from the structured `operation_trace` the
  plugin already sends with every ack, and is logged both by the
  daemon and by the CLI (via `koru.activity_log.activity("DSL", ...)`).
  Format: `#NNN act=<op> intent="..." route=<route>[:cmd] ok=<true|false|ambiguous> [reason="..."]`.
  The relayed ack envelope carries `drive_dsl: string[]` and
  `drive_dsl_outcome: string`. Docs: [`docs/koru-drive-dsl.md`](./docs/koru-drive-dsl.md).
- **Capture providers (Phase 0+1):** `koruvision/providers/` plugin layout with
  ranked auto-detection (`detector.py`), MSS / portal screenshot / grim /
  CLI tools, and **`portal_screencast`** (xdg-desktop-portal ScreenCast +
  `gst-launch-1.0 pipewiresrc`). `capture.py` delegates to the detector;
  `/api/mesh/diagnostics` lists provider availability.
- **`koru observe providers` CLI (Phase 2):** `list`, `test [NAME]`, `reset`;
  grid `/api/mesh/diagnostics` adds `ranked_providers`.
- **Cross-OS capture smoke (Docker):** `docker/capture/` plus
  `tests/test_docker_capture.py` (gated by `KORU_DOCKER_TESTS=1`).
- **`.env` auto-load:** `python -m koru` / the `koru` console script load
  `<cwd>/.env` (and `.env.local`) on startup via `koru.dotenv_loader.load_dotenv`
  — existing env vars always win.
- **System-config dashboard tab:** `/api/env-config` GET/POST + **Environment
  (.env)** panel under System config (inline edit of well-known `KORU_*` knobs).

### Fixed
- **CLI drive timeout extended from 8 s → 45 s** (`KORU_AUTOPILOT_DRIVE_TIMEOUT_SECONDS`).
  Late daemon-side `[DSL]` lines still render after a CLI timeout.
- **STARTER-276 — code2llm no longer flags per-IDE plugin folders as
  duplicates.** `DEFAULT_EXCLUDES` now includes `plugins`; regression tests in
  `tests/test_code2llm_discovery.py`.
- **`scrot` 1.x refuses to overwrite** an existing file — `command_candidates`
  passes `--overwrite`; `run_png_command` unlinks the placeholder first.

### Removed
- **Dead capture orchestrators** in `koruvision/capture_mss.py` and module
  `koruvision/capture_fallback.py` (replaced by `koruvision.providers.detector`).

### Changed
- **Dashboard refactor:** handlers → `dashboard_routes.py`, bind helpers →
  `dashboard_serve_utils.py`, HTML → `dashboard_template.html`. See
  [`docs/korudsl-koruapi.md`](./docs/korudsl-koruapi.md),
  [`docs/plans/observation-mesh-plan.md`](./docs/plans/observation-mesh-plan.md).
- **30 s capture floor:** `normalize_capture_interval` clamps below
  `MIN_CAPTURE_INTERVAL_SECONDS = 30` (`KORU_VISION_INTERVAL`, project config).
- **Documentation index:** [`docs/README.md`](./docs/README.md) lists all
  guides; top-level [`README.md`](./README.md) Documentation section links into
  `docs/*` by topic.

## [0.1.388] - 2026-07-05

### Docs
- Update README.md

### Other
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/sprints/current.yaml
- Update packages/coru/src/coru/cli.py

## [0.1.387] - 2026-07-05

### Docs
- Update README.md

### Other
- Update .planfile/sprints/current.yaml
- Update packages/.coru/events/dsl.events.pb

## [0.1.386] - 2026-07-05

### Docs
- Update README.md

### Test
- Update tests/test_nxdo_discovery.py

## [0.1.385] - 2026-07-04

### Docs
- Update CHANGELOG.md
- Update README.md

### Other
- Update VERSION
- Update package-lock.json
- Update uv.lock

## [0.1.384] - 2026-07-04

### Docs
- Update README.md

## [0.1.383] - 2026-07-04

### Docs
- Update README.md

## [0.1.382] - 2026-07-04

### Docs
- Update README.md

## [0.1.381] - 2026-07-04

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.380] - 2026-07-04

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.379] - 2026-07-04

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.378] - 2026-07-04

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.377] - 2026-07-04

### Docs
- Update README.md

## [0.1.376] - 2026-07-04

### Docs
- Update README.md

## [0.1.375] - 2026-07-04

### Docs
- Update README.md

## [0.1.374] - 2026-07-04

### Docs
- Update README.md

## [0.1.373] - 2026-07-04

### Docs
- Update README.md

### Other
- Update ui.vql.json

## [0.1.372] - 2026-07-04

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.371] - 2026-07-04

### Docs
- Update README.md

## [0.1.370] - 2026-07-04

### Docs
- Update README.md

## [0.1.369] - 2026-07-04

### Docs
- Update README.md

## [0.1.368] - 2026-07-04

### Docs
- Update README.md

### Other
- Update VERSION
- Update uv.lock

## [0.1.366] - 2026-07-03

### Docs
- Update README.md
- Update code2llm_output/README.md
- Update code2llm_output/context.md

### Other
- Update code2llm_output/analysis.toon.yaml

## [0.1.365] - 2026-07-03

### Docs
- Update README.md
- Update docs/boundary-refactoring-proposal.md

### Test
- Update tests/test_ide_map_consolidation.py

### Other
- Update .planfile/sprints/current.yaml
- Update uv.lock

## [0.1.364] - 2026-07-03

### Docs
- Update README.md
- Update docs/boundary-refactoring-proposal.md

### Test
- Update tests/conftest.py
- Update tests/test_autonomous_cycle_chat_activity_analyzer.py
- Update tests/test_autonomous_cycle_chat_activity_config.py
- Update tests/test_autonomous_cycle_chat_activity_text.py
- Update tests/test_autonomous_cycle_chat_activity_tickets.py
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_cli_direct_drive.py
- Update tests/test_autopilot_commands_shutdown.py
- Update tests/test_autopilot_commands_status.py
- Update tests/test_autopilot_daemon.py
- ... and 27 more files

### Other
- Update uv.lock

## [0.1.363] - 2026-07-03

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_imgl_integration.py
- Update tests/test_observability_dsl.py
- Update tests/test_observation_mesh_e2e.py
- Update tests/test_operator_pipeline.py
- Update tests/test_photo_vql_drive.py

## [0.1.362] - 2026-07-03

### Docs
- Update README.md

### Test
- Update tests/test_autonomous_cycle_drive_retry.py
- Update tests/test_plugin_router.py

### Other
- Update .koru/project.json
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/sprints/current.yaml
- Update .planfile/sprints/current.yaml.lock
- Update .tillm/logs/drive-20260702.jsonl
- Update .tillm/logs/drive-20260703.jsonl
- Update .tillm/logs/latest.json
- Update plugins/koru-autopilot-vscode/package.json

## [0.1.361] - 2026-07-02

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_ide_doctor_cli.py

### Other
- Update plugins/koru-autopilot-cursor/package.json

## [0.1.360] - 2026-07-02

### Docs
- Update README.md

### Test
- Update tests/test_cli.py

## [0.1.359] - 2026-07-02

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_parser_detection.py
- Update tests/test_cli.py
- Update tests/test_command_picker.py

### Other
- Update plugins/koru-autopilot-cursor/package.json
- Update plugins/koru-autopilot-cursor/src/bridge-submit-focus.test.ts
- Update plugins/koru-autopilot-cursor/src/ides/cursor.test.ts
- Update plugins/koru-autopilot-cursor/src/ides/cursor.ts
- Update plugins/koru-autopilot-shared/src/bridge-focus-strategy.ts
- Update plugins/koru-autopilot-shared/src/bridge-helpers.ts

## [0.1.358] - 2026-07-02

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_startup.py
- Update tests/test_planfile_queue.py

### Other
- Update VERSION
- Update package-lock.json
- Update uv.lock

## [0.1.357] - 2026-07-02

### Fixed
- Planfile CLI prefers project ``.venv/bin/python`` over the active interpreter
  (fixes lock/timeouts when ``koru -a`` runs from conda base).
- Operator checklist is short when the autopilot plugin is already connected.

## [0.1.356] - 2026-07-02

### Fixed
- `--no-operator-pipeline` no longer prints the full IDE operator checklist.
- Autonomous doctor/status/self-heal resolve the lane socket via project context.

### Added
- Top-level CLI aliases: `-a`, `-auto`, `--auto` → `koru auto`.
- `--max-iterations` rejects values below 1.

## [0.1.355] - 2026-07-02

### Fixed
- Autonomous status socket resolution, VSCodium `codium` binary detection, and
  `can_use_plugin_socket` semantics (plugin must be connected).

## [0.1.354] - 2026-07-02

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_plugin_installer.py

### Other
- Update package-lock.json
- Update plugins/koru-autopilot-shared/src/bridge-helpers.ts
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/ides/vscode.ts
- Update plugins/koru-autopilot-vscode/src/probe-ladder.test.ts
- Update plugins/koru-autopilot-vscodium/package.json
- Update plugins/koru-autopilot-vscodium/src/ides/vscodium.test.ts
- Update plugins/koru-autopilot-vscodium/src/ides/vscodium.ts
- Update scripts/write-ide-plugin-tests.py
- ... and 2 more files

## [0.1.353] - 2026-07-02

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py

## [0.1.352] - 2026-07-02

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py

### Other
- Update uv.lock

## [0.1.351] - 2026-07-02

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autopilot_daemon_cli.py
- Update tests/test_command_picker.py
- Update tests/test_ide_work.py
- Update tests/test_planfile_queue.py

### Other
- Update plugins/koru-autopilot-shared/src/bridge-helpers.ts
- Update plugins/koru-autopilot-vscodium/package.json
- Update plugins/koru-autopilot-vscodium/src/ides/vscodium.test.ts
- Update plugins/koru-autopilot-vscodium/src/ides/vscodium.ts

## [0.1.350] - 2026-06-29

### Docs
- Update README.md

### Test
- Update tests/conftest.py

### Other
- Update VERSION

## [0.1.348] - 2026-06-23

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_surface_capture_confirmation.py

### Other
- Update Makefile
- Update VERSION
- Update package-lock.json
- Update scripts/bump_version.py
- Update uv.lock

## [0.1.341] - 2026-06-23

### Docs
- Update README.md
- Update SUMR.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous_vdisplay_defaults.py
- Update tests/test_photo_vql_drive.py
- Update tests/test_photo_vql_orchestrator.py
- Update tests/test_vdisplay_agent_bootstrap.py

### Other
- Update package-lock.json
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 12 more files

## [0.1.340] - 2026-06-12

### Docs
- Update README.md
- Update SUMD.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_operator_unsupported_ide.py
- Update tests/test_autonomous_startup.py
- Update tests/test_autonomous_vdisplay_defaults.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_ide_client.py
- Update tests/test_jetbrains_surface_chat_target.py
- Update tests/test_operator_pipeline.py
- Update tests/test_photo_vql_drive.py
- Update tests/test_photo_vql_orchestrator.py
- ... and 2 more files

### Other
- Update .koru/project.json
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 11 more files

## [0.1.339] - 2026-06-12

### Docs
- Update README.md
- Update SUMD.md

### Test
- Update tests/test_autonomous_vdisplay_defaults.py
- Update tests/test_photo_vql_drive.py

### Other
- Update .koru/project.json
- Update project/logic.pl
- Update wup.yaml

## [0.1.338] - 2026-06-12

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/autopilot-quickstart.md
- Update docs/photo-vql-jetbrains-wayland.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous_readiness.py
- Update tests/test_autonomous_startup.py
- Update tests/test_autonomous_vdisplay_defaults.py
- Update tests/test_autopilot_cli_direct_drive.py
- Update tests/test_autopilot_commands_drive.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_doctor.py
- Update tests/test_drive_repair_policy.py
- Update tests/test_koruide_daemon_handlers_drive.py
- Update tests/test_photo_vql_drive.py
- ... and 2 more files

### Other
- Update .koru/project.json
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- ... and 15 more files

## [0.1.337] - 2026-06-12

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update .koru/project.json
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/sprints/current.yaml
- Update .zed/settings.json
- Update app.doql.less
- Update package-lock.json
- Update plugins/koru-autopilot-antigravity/package.json
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- ... and 18 more files

## [0.1.336] - 2026-06-12

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update code2llm_output/README.md
- Update code2llm_output/context.md
- Update docs/README.md
- Update docs/photo-vql-jetbrains-wayland.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous_cycle_config.py
- Update tests/test_autonomous_cycle_drive_outcome.py
- Update tests/test_autonomous_startup.py
- Update tests/test_autonomous_status_consumers.py
- Update tests/test_autonomous_submit_strategy.py
- Update tests/test_autonomy_config.py
- Update tests/test_autonomy_drive_result.py
- Update tests/test_autonomy_policy_engine.py
- Update tests/test_autopilot_status.py
- Update tests/test_cycle_trace.py
- ... and 6 more files

### Other
- Update .koru/project.json
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update code2llm_output/analysis.toon.yaml
- Update packages/coru/src/coru/cli.py
- Update packages/coru/src/coru/supervisor/cli.py
- Update packages/dsl2coru/src/dsl2coru/handlers/ui.py
- ... and 26 more files

## [0.1.335] - 2026-06-12

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- ... and 7 more files

## [0.1.334] - 2026-06-12

### Docs
- Update README.md
- Update docs/autonomy-ide-cursor.md
- Update docs/photo-vql-jetbrains-wayland.md

### Test
- Update testql-scenarios/vdisplay-photo-vql-drive.testql.toon.yaml
- Update tests/test_photo_vql_drive.py

## [0.1.333] - 2026-06-12

### Docs
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/README.md
- Update README.md
- Update docs/autonomy-ide-cursor.md

### Test
- Update testql-scenarios/vdisplay-photo-vql-drive.testql.toon.yaml
- Update tests/test_photo_vql_drive.py
- Update tests/test_vdisplay_control_fallback.py

### Other
- Update .gitignore
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/env.json
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/index.jsonl
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/index.pb
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/projections/backend_scores.json
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/projections/control_state.json
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/projections/map_health.json
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/session.json
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/steps/0001/command.dsl.txt
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/steps/0001/diagnostics.json
- ... and 15 more files

## [0.1.332] - 2026-06-11

### Docs
- Update README.md
- Update docs/autonomy-ide-cursor.md
- Update project/README.md
- Update project/context.md

### Other
- Update .vdisplay/2026-06-11-vql-metadata-analysis-previous-current.json
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- ... and 6 more files

## [0.1.331] - 2026-06-11

### Docs
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/README.md
- Update README.md
- Update docs/autonomy-ide-cursor.md

### Other
- Update .vdisplay/2026-06-11-vql-metadata-analysis-previous-current.json
- Update .vdisplay/koru-cont-dp1-1781195445.png
- Update .vdisplay/koru-cont-dp1-1781195445.png.context.json
- Update .vdisplay/koru-cont-dp1-1781195445.png.vql.json
- Update .vdisplay/llm-decision-2026-06-11.json
- Update .vdisplay/llm-raw.txt
- Update .vdisplay/llm-short-decision-2026-06-11.txt
- Update .vdisplay/vdisplay-auto-observe-auto-vision-find-cursor.png
- Update .vdisplay/vdisplay-auto-observe-auto-vision-find-cursor.png.context.json
- Update .vdisplay/vdisplay-auto-observe-auto-vision-find-cursor.png.vql.json
- ... and 3 more files

## [0.1.330] - 2026-06-11

### Docs
- Update README.md
- Update project/context.md

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- Update project/mermaid.export
- ... and 2 more files

## [0.1.329] - 2026-06-11

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update app.doql.less
- Update packages/coru/src/coru/cli.py
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 10 more files

## [0.1.328] - 2026-06-11

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Other
- Update packages/cli2coru/src/cli2coru/cli.py
- Update packages/cli2koru/src/cli2koru/cli.py
- Update packages/coru/src/coru/repair/pipeline.py
- Update packages/coru/src/coru/repair/projector.py
- Update packages/dsl2coru/src/dsl2coru/__init__.py
- Update packages/dsl2coru/src/dsl2coru/cli.py
- Update packages/dsl2coru/src/dsl2coru/parser.py
- Update packages/dsl2coru/src/dsl2coru/pb_codec.py
- Update packages/dsl2coru/src/dsl2coru/serializer.py
- Update packages/dsl2koru/src/dsl2koru/cli.py
- ... and 18 more files

## [0.1.327] - 2026-06-11

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_cli_direct_drive.py
- Update tests/test_deps_autorepair.py
- Update tests/test_vdisplay_control_fallback.py

### Other
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update TODO.lock
- Update app.doql.less
- Update packages/dsl2coru/src/dsl2coru/grammar.py
- Update packages/dsl2coru/src/dsl2coru/handlers/argv.py
- Update packages/dsl2koru/src/dsl2koru/grammar.py
- Update packages/dsl2koru/src/dsl2koru/pb_codec.py
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- ... and 17 more files

## [0.1.326] - 2026-06-10

### Docs
- Update README.md

### Other
- Update .koru/project.json
- Update wup.yaml

## [0.1.325] - 2026-06-10

### Docs
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/README.md
- Update README.md

### Test
- Update tests/test_autonomous_readiness.py
- Update tests/test_autonomous_runtime.py

### Other
- Update .koru/project.json
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/env.json
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/index.jsonl
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/index.pb
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/projections/backend_scores.json
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/projections/control_state.json
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/projections/map_health.json
- Update .vdisplay/2026-06-10T14-32-42Z__local__cli/session.json
- ... and 8 more files

## [0.1.324] - 2026-06-10

### Docs
- Update README.md

### Test
- Update tests/test_autonomous_startup.py

### Other
- Update .koru/project.json
- Update packages/coru/src/coru/cli.py
- Update packages/coru/tests/test_coru_cli.py
- Update wup.yaml

## [0.1.323] - 2026-06-10

### Docs
- Update README.md
- Update docs/imgl-integration.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_calibration_validator.py
- Update tests/test_imgl_integration.py
- Update tests/test_vdisplay_control_fallback.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update packages/coru/src/coru/cli.py
- Update packages/coru/src/coru/cli_calibration.py
- Update packages/coru/src/coru/ide_detection.py
- Update packages/coru/src/coru/repair/diagnostics.py
- Update packages/coru/src/coru/repair/pipeline.py
- Update packages/coru/tests/test_coru_cli.py
- Update packages/nlp2coru/src/nlp2coru/heuristic.py
- Update project/analysis.toon.yaml
- ... and 17 more files

## [0.1.322] - 2026-06-09

### Docs
- Update README.md
- Update code2llm_output/README.md
- Update code2llm_output/context.md

### Other
- Update .planfile/sprints/current.yaml

## [0.1.321] - 2026-06-09

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/desktop-uri-orchestration.md
- Update docs/imgl-integration.md
- Update packages/README.md

### Test
- Update tests/test_cli.py
- Update tests/test_imgl_integration.py

### Other
- Update .koru/project.json
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/sprints/current.yaml
- Update Makefile
- Update packages/dsl2coru/src/dsl2coru/bus.py
- Update packages/dsl2coru/src/dsl2coru/cli.py
- Update packages/dsl2coru/src/dsl2coru/grammar.py
- Update packages/dsl2coru/src/dsl2coru/handlers/__init__.py
- Update packages/dsl2coru/src/dsl2coru/handlers/ui.py
- ... and 10 more files

## [0.1.320] - 2026-06-08

### Docs
- Update README.md
- Update docs/README.md
- Update docs/agent-backends-architecture.md
- Update docs/agent-guide.md
- Update docs/ai-tool-support-roadmap-2026.md
- Update docs/cli-examples.md
- Update docs/llm-tools/README.md
- Update docs/llm-tools/cursor/README.md
- Update docs/planfile-llm-guide.md
- Update packages/nlpshim/README.md

### Test
- Update tests/test_agent_backend_runtime.py
- Update tests/test_agent_backends.py
- Update tests/test_agents.py
- Update tests/test_cli.py
- Update tests/test_llm_strategies.py
- Update tests/test_package_deduplication.py
- Update tests/test_runtime_insights.py
- Update tests/test_semcod_tools.py
- Update tests/test_tools.py

### Other
- Update .koru/project.json
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/sprints/current.yaml
- Update .tillm/logs/drive-20260608.jsonl
- Update .tillm/logs/latest.json
- Update app.doql.less
- Update check_dups.py
- Update package-lock.json
- Update uv.lock
- ... and 1 more files

## [0.1.319] - 2026-06-08

### Docs
- Update README.md
- Update packages/CONTROL_LAYER_PROMPT.template.md
- Update packages/README.md
- Update packages/cli2coru/README.md
- Update packages/cli2koru/README.md
- Update packages/dsl2coru/README.md
- Update packages/dsl2koru/README.md
- Update packages/mcp2coru/README.md
- Update packages/mcp2koru/README.md
- Update packages/nlp2coru/README.md
- ... and 5 more files

### Test
- Update test_openrouter_config.py
- Update test_openrouter_simple.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_command_picker.py
- Update tests/test_ide_adapters.py

### Other
- Update .coru/events/dsl.events.jsonl
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update lucy/go.mod
- Update lucy/go.sum
- Update package-lock.json
- Update packages/cli2coru/pyproject.toml
- Update packages/cli2coru/src/cli2coru/cli.py
- Update packages/cli2coru/src/cli2coru/shell.py
- ... and 148 more files

## [0.1.318] - 2026-06-07

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/README.md
- Update docs/agent-backends-architecture.md
- Update docs/desktop-uri-orchestration.md
- Update docs/ide-control-architecture.md
- Update docs/plans/nlp2uri-koruide-integration-refactor-plan.md
- Update docs/refactoring/REFACTORING_PLAN.md
- ... and 2 more files

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_nlp2uri_drive.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_cli.py
- Update tests/test_desktop_uri.py
- Update tests/test_ide_status_systemmap.py
- Update tests/test_install_manager.py
- Update tests/test_koruide_client.py
- Update tests/test_koruide_daemon_handlers_drive.py
- ... and 2 more files

### Other
- Update .koru/project.json
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update app.doql.less
- Update lucy/go.mod
- Update lucy/go.sum
- Update lucy/main.go
- Update lucy/placeholder_test.go
- Update lucy/src/main.rs
- Update packages/coru/src/coru/cli.py
- ... and 26 more files

## [0.1.317] - 2026-06-07

### Docs
- Update README.md

### Test
- Update tests/test_command_picker.py
- Update tests/test_environment_profile.py
- Update tests/test_ide_adapters.py

### Other
- Update .koru/project.json
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/sprints/current.yaml
- Update packages/coru/src/coru/cli.py
- Update packages/coru/src/coru/repair/pipeline.py
- Update packages/coru/tests/test_coru_cli.py
- Update plugins/koru-autopilot-antigravity/src/extension.ts
- Update plugins/koru-autopilot-cursor/package.json
- Update plugins/koru-autopilot-cursor/src/bridge-submit-focus.test.ts
- ... and 6 more files

## [0.1.316] - 2026-06-07

### Docs
- Update README.md

### Test
- Update tests/test_autonomous_readiness.py

### Other
- Update packages/coru/src/coru/cli.py
- Update packages/coru/tests/test_coru_cli.py

## [0.1.315] - 2026-06-07

### Docs
- Update CHANGELOG.md
- Update README.md
- Update TODO.md
- Update docs/README.md
- Update docs/autopilot-quickstart.md
- Update docs/koru-drive-dsl.md
- Update docs/llm-tools/testql/README.md
- Update docs/quickstart-10min.md
- Update packages/coru/README.md

### Test
- Update testql-scenarios/README.md
- Update testql-scenarios/antigravity-desktop-calibration.oql
- Update testql-scenarios/cli-coru_calibration.testql.toon.yaml
- Update testql-scenarios/cursor-desktop-calibration.oql
- Update testql-scenarios/vscode-desktop-calibration.oql
- Update testql-scenarios/windsurf-desktop-calibration.oql
- Update tests/test_autopilot_ide.py
- Update tests/test_ide_reload.py
- Update tests/test_operator_pipeline.py

### Other
- Update .koru/project.json
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update packages/coru/src/coru/cli.py
- Update packages/coru/src/coru/repair/pipeline.py
- Update packages/coru/tests/test_coru_cli.py
- Update plugins/koru-autopilot-antigravity/package.json
- Update plugins/koru-autopilot-cursor/package.json
- ... and 6 more files

## [0.1.314] - 2026-06-07

### Docs
- Update README.md
- Update docs/README.md
- Update docs/desktop-uri-orchestration.md
- Update examples/README.md
- Update examples/nlp2uri-testql-browser/README.md
- Update logs/run-20260606-230938.md
- Update packages/nlpshim/README.md

### Test
- Update testql-scenarios/conversations/send-invoice.testql.toon.yaml
- Update tests/test_calibration_validator.py
- Update tests/test_desktop_uri.py
- Update tests/test_env2llm_registry.py
- Update tests/test_koru_browser_stack.py
- Update tests/test_mcp_provision.py
- Update tests/test_mcp_server.py
- Update tests/test_mcp_server_split.py
- Update tests/test_nlp2oql_bridge.py
- Update tests/test_testql_bridge.py

### Other
- Update .koru/project.json
- Update .nlp2dsl/environment.doql.less
- Update .nlp2dsl/registry/environment.doql.less
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update examples/desktop/e2e-smoke.png
- Update examples/nlp2uri-testql-browser/.nlp2dsl/environment.doql.less
- Update examples/nlp2uri-testql-browser/.nlp2dsl/registry/environment.doql.less
- Update examples/nlp2uri-testql-browser/browser-dom.oql
- Update examples/nlp2uri-testql-browser/browser-dom.testql.toon.yaml
- ... and 22 more files

## [0.1.313] - 2026-06-06

### Docs
- Update README.md
- Update docs/planfile-execution-gateway.md
- Update packages/coru/README.md
- Update packages/nlpshim/README.md

### Test
- Update testql-scenarios/artifacts/mock-inbox/.gitkeep
- Update testql-scenarios/artifacts/mock-llm-replies.yaml
- Update testql-scenarios/conversations/send-invoice.testql.toon.yaml
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_pyproject_metadata.py

### Other
- Update packages/coru/src/coru/cli.py
- Update packages/coru/tests/test_coru_cli.py
- Update packages/nlpshim/src/nlpshim/__init__.py
- Update packages/nlpshim/src/nlpshim/conversation_client.py
- Update packages/nlpshim/src/nlpshim/conversation_test_api.py
- Update scripts/run_testql_conversations.py
- Update scripts/validate_testql_conversations.py

## [0.1.312] - 2026-06-04

### Docs
- Update README.md

### Test
- Update tests/test_autonomous_runtime.py
- Update tests/test_ide_adapters.py
- Update tests/test_ide_reload.py
- Update tests/test_install_manager.py
- Update tests/test_observability_dsl.py
- Update tests/test_pyproject_metadata.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-antigravity/src/ides/ide-strategy.ts
- Update plugins/koru-autopilot-antigravity/src/probe-ladder.test.ts
- Update plugins/koru-autopilot-cursor/package.json
- Update plugins/koru-autopilot-cursor/src/bridge-submit-focus.test.ts
- Update plugins/koru-autopilot-cursor/src/ides/cursor.test.ts
- Update plugins/koru-autopilot-cursor/src/ides/cursor.ts
- Update plugins/koru-autopilot-shared/src/bridge-fastpath.ts
- ... and 16 more files

## [0.1.311] - 2026-06-04

### Docs
- Update README.md

### Test
- Update tests/test_cli.py

## [0.1.310] - 2026-06-04

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/package-extraction-plan.md
- Update packages/coru/README.md
- Update packages/nlpshim/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/conftest.py
- Update tests/test_activity_log.py
- Update tests/test_autonomous_gillm_fallback.py
- Update tests/test_autonomous_runtime.py
- Update tests/test_autonomous_startup.py
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_cli_direct_drive.py
- Update tests/test_autopilot_config.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_plugin_installer.py
- ... and 11 more files

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update Makefile
- Update Taskfile.yml
- Update app.doql.less
- Update check_dups.py
- Update gillm_defs.txt
- Update package-lock.json
- Update packages/coru/src/coru/cli.py
- Update packages/coru/src/coru/ecosystem.py
- ... and 71 more files

## [0.1.309] - 2026-06-02

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/README.md
- Update docs/autopilot-quickstart.md
- Update docs/ide-isolation.md
- Update docs/package-extraction-plan.md
- Update packages/coru/README.md
- Update packages/koruenv/README.md
- ... and 2 more files

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_runtime.py
- Update tests/test_autonomous_startup.py
- Update tests/test_ide_doctor_cli.py
- Update tests/test_operator_pipeline.py
- Update tests/test_serve.py

### Other
- Update .cursor/settings.json
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update Makefile
- Update app.doql.less
- Update packages/coru/pyproject.toml
- Update packages/coru/src/coru/__init__.py
- Update packages/coru/src/coru/cli.py
- Update packages/coru/tests/test_coru_cli.py
- ... and 32 more files

## [0.1.308] - 2026-06-02

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous_scenarios.py
- Update tests/test_autonomy_policy_decision.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update .vscode/settings.json
- Update plugins/koru-autopilot-cursor/package.json
- Update plugins/koru-autopilot-shared/src/bridge-submit.ts
- Update plugins/koru-autopilot-vscodium/package.json
- Update plugins/koru-autopilot-windsurf/package.json
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- ... and 15 more files

## [0.1.307] - 2026-06-02

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- ... and 13 more files

## [0.1.306] - 2026-06-02

### Docs
- Update README.md

### Test
- Update tests/test_cli_shim_builders.py
- Update tests/test_env_flags.py
- Update tests/test_healing_webhook_split.py
- Update tests/test_mcp_server_split.py
- Update tests/test_scan_split.py
- Update tests/test_strategy_metadata_accessors.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update services/healing-webhook/app.py
- Update services/healing-webhook/app_bootstrap.py
- Update services/healing-webhook/app_command_routing.py
- Update wup.yaml

## [0.1.305] - 2026-06-01

### Docs
- Update README.md

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update wup.yaml

## [0.1.304] - 2026-06-01

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/flow.png
- ... and 4 more files

## [0.1.303] - 2026-06-01

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous_loop_runner.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update .planfile/sprints/current.yaml.lock
- Update plugins/koru-autopilot-vscode/package.json
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- ... and 8 more files

## [0.1.302] - 2026-06-01

### Docs
- Update README.md

## [0.1.301] - 2026-06-01

### Docs
- Update README.md

### Test
- Update tests/test_wizard_cli.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update Makefile
- Update scripts/koru-pytest.sh
- Update wup.yaml

## [0.1.300] - 2026-05-28

### Docs
- Update README.md

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-antigravity/package.json
- Update wup.yaml

## [0.1.299] - 2026-05-27

### Docs
- Update README.md

## [0.1.298] - 2026-05-27

### Docs
- Update README.md

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-vscodium/package.json
- Update wup.yaml

## [0.1.297] - 2026-05-27

### Docs
- Update README.md

### Test
- Update tests/test_autonomous_startup.py

## [0.1.296] - 2026-05-27

### Docs
- Update README.md

### Other
- Update .koru/project.json
- Update plugins/koru-autopilot-vscodium/src/ides/vscodium.test.ts
- Update plugins/koru-autopilot-vscodium/src/ides/vscodium.ts
- Update plugins/koru-autopilot-windsurf/package.json
- Update wup.yaml

## [0.1.295] - 2026-05-27

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update .koru/project.json
- Update app.doql.less
- Update plugins/koru-autopilot-antigravity/src/step-decisions.ts
- Update plugins/koru-autopilot-cursor/src/step-decisions.ts
- Update plugins/koru-autopilot-shared/src/autopilot-bridge.ts
- Update plugins/koru-autopilot-vscode/src/step-decisions.ts
- Update plugins/koru-autopilot-windsurf/src/step-decisions.ts
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- ... and 16 more files

## [0.1.294] - 2026-05-27

### Docs
- Update README.md

### Test
- Update tests/test_autonomous_operator.py
- Update tests/test_autonomous_plugin_runtime.py
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_cli.py
- Update tests/test_doctor.py
- Update tests/test_install_manager.py
- Update tests/test_observability_dsl.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-shared/src/bridge-focus-core.ts
- Update plugins/koru-autopilot-shared/src/bridge-network.ts
- Update plugins/koru-autopilot-shared/src/bridge-submit.ts
- Update plugins/koru-autopilot-vscodium/package.json
- Update plugins/koru-autopilot-vscodium/src/step-decisions.test.ts
- Update plugins/koru-autopilot-vscodium/src/step-decisions.ts
- Update scripts/planfile-sync-todo.py
- Update wup.yaml

## [0.1.293] - 2026-05-27

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Other
- Update .koru/project.json
- Update app.doql.less
- Update planfile.yaml
- Update plugins/koru-autopilot-vscodium/package.json
- Update project/logic.pl
- Update project/map.toon.yaml
- Update wup.yaml

## [0.1.292] - 2026-05-27

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md
- Update project/src/context.md
- Update project/src_part2/context.md
- Update project/src_part3/context.md
- Update project/src_part4/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_cycle_chat_activity_tickets.py
- Update tests/test_autonomous_cycle_events.py
- Update tests/test_autonomous_onboarding.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_cli.py
- Update tests/test_docker_ide_matrix.py
- Update tests/test_doctor.py
- Update tests/test_verification_cycle_integration.py
- Update tests/test_wizard_cli.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update package-lock.json
- Update plugins/koru-autopilot-antigravity/src/chat-history-watcher.ts
- Update plugins/koru-autopilot-antigravity/src/cursor-bubble-adapter.ts
- Update plugins/koru-autopilot-antigravity/src/vscode-chat-session-adapter.ts
- Update plugins/koru-autopilot-cursor/src/chat-history-watcher.ts
- Update plugins/koru-autopilot-cursor/src/cursor-bubble-adapter.ts
- Update plugins/koru-autopilot-cursor/src/vscode-chat-session-adapter.ts
- ... and 56 more files

## [0.1.291] - 2026-05-26

### Docs
- Update README.md

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-shared/src/autopilot-bridge.ts
- Update uv.lock
- Update wup.yaml

## [0.1.290] - 2026-05-26

### Docs
- Update README.md

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.289] - 2026-05-26

### Docs
- Update README.md
- Update docs/IDE_PROTOCOL.md
- Update docs/koru-drive-dsl.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_commands_drive.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_protocol.py
- Update tests/test_cli.py
- Update tests/test_code2llm_discovery.py
- Update tests/test_cycle_trace.py
- Update tests/test_decision_trace.py
- ... and 9 more files

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-antigravity/package.json
- Update plugins/koru-autopilot-antigravity/src/extension.ts
- Update plugins/koru-autopilot-cursor/package.json
- Update plugins/koru-autopilot-shared/src/autopilot-bridge.ts
- Update plugins/koru-autopilot-shared/src/bridge-base-class.ts
- Update plugins/koru-autopilot-shared/src/bridge-config.ts
- Update plugins/koru-autopilot-shared/src/bridge-focus.ts
- ... and 27 more files

## [0.1.288] - 2026-05-26

### Docs
- Update .tmp/code2llm-plugins/README.md
- Update .tmp/code2llm-plugins/context.md
- Update README.md
- Update docs/autopilot-daemon-runtime.md

### Test
- Update tests/test_autonomous_daemon_metadata.py
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_autopilot_commands_status.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_command_picker.py
- Update tests/test_koruide_daemon_handlers_hello.py
- Update tests/test_plugin_router.py

### Other
- Update .koru/project.json
- Update .tmp/code2llm-plugins/analysis.toon.yaml
- Update .tmp/code2llm-plugins/calls.mmd
- Update .tmp/code2llm-plugins/calls.png
- Update .tmp/code2llm-plugins/calls.toon.yaml
- Update .tmp/code2llm-plugins/calls.yaml
- Update .tmp/code2llm-plugins/compact_flow.mmd
- Update .tmp/code2llm-plugins/compact_flow.png
- Update .tmp/code2llm-plugins/evolution.toon.yaml
- Update .tmp/code2llm-plugins/flow.mmd
- ... and 19 more files

## Supplemental historical notes for 0.1.288 (2026-05-26, part 1)

### Docs
- Update .tmp/code2llm-plugins/README.md
- Update .tmp/code2llm-plugins/context.md
- Update README.md
- Update docs/autopilot-daemon-runtime.md

### Test
- Update tests/test_autonomous_daemon_metadata.py
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_autopilot_commands_status.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_command_picker.py
- Update tests/test_koruide_daemon_handlers_hello.py
- Update tests/test_plugin_router.py

### Other
- Update .koru/project.json
- Update .tmp/code2llm-plugins/analysis.toon.yaml
- Update .tmp/code2llm-plugins/calls.mmd
- Update .tmp/code2llm-plugins/calls.png
- Update .tmp/code2llm-plugins/calls.toon.yaml
- Update .tmp/code2llm-plugins/calls.yaml
- Update .tmp/code2llm-plugins/compact_flow.mmd
- Update .tmp/code2llm-plugins/compact_flow.png
- Update .tmp/code2llm-plugins/evolution.toon.yaml
- Update .tmp/code2llm-plugins/flow.mmd
- ... and 19 more files

## [0.1.287] - 2026-05-26

### Docs
- Update README.md
- Update docs/README.md
- Update docs/adr/adr-auto-002-autonomous-decision-llm.md
- Update docs/project-discovery-strategy.md
- Update docs/semcod-ticket-sources.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_autonomy_strategy.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_docker_ide_matrix.py
- Update tests/test_scan.py
- Update tests/test_scan_phase.py

### Other
- Update .gitignore
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update koru.yaml
- Update plugins/koru-autopilot-antigravity/src/extension.ts
- Update plugins/koru-autopilot-antigravity/src/probe-ladder.ts
- Update plugins/koru-autopilot-cursor/src/extension.ts
- Update plugins/koru-autopilot-cursor/src/probe-ladder.ts
- Update plugins/koru-autopilot-shared/src/autopilot-bridge.ts
- Update plugins/koru-autopilot-shared/src/bridge-base.ts
- ... and 12 more files

## [0.1.286] - 2026-05-26

### Docs
- Update README.md
- Update docs/README.md
- Update docs/adr/adr-auto-002-autonomous-decision-llm.md
- Update docs/project-discovery-strategy.md
- Update docs/semcod-ticket-sources.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_autonomy_strategy.py
- Update tests/test_docker_ide_matrix.py
- Update tests/test_scan.py
- Update tests/test_scan_phase.py

### Other
- Update .gitignore
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update koru.yaml
- Update plugins/koru-autopilot-antigravity/src/extension.ts
- Update plugins/koru-autopilot-antigravity/src/probe-ladder.ts
- Update plugins/koru-autopilot-cursor/src/extension.ts
- Update plugins/koru-autopilot-cursor/src/probe-ladder.ts
- Update plugins/koru-autopilot-shared/src/autopilot-bridge.ts
- Update plugins/koru-autopilot-shared/src/bridge-base.ts
- ... and 13 more files

## [0.1.285] - 2026-05-25

### Docs
- Update README.md
- Update code2llm_output/README.md
- Update code2llm_output/context.md

### Test
- Update tests/conftest.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update code2llm_output/analysis.toon.yaml
- Update code2llm_output/batch_1/analysis.toon.yaml
- Update code2llm_output/evolution.toon.yaml
- Update code2llm_output/map.toon.yaml
- Update code2llm_output/scripts_services/analysis.toon.yaml
- Update code2llm_output/src/analysis.toon.yaml
- Update code2llm_output/src_part2/analysis.toon.yaml
- Update code2llm_output/src_part3/analysis.toon.yaml
- ... and 10 more files

## [0.1.284] - 2026-05-25

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/adr/adr-auto-002-autonomous-decision-llm.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_planning_llm.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update plugins/koru-autopilot-vscodium/package.json
- Update plugins/koru-autopilot-vscodium/src/extension.ts
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- ... and 16 more files

## [0.1.283] - 2026-05-25

### Docs
- Update README.md
- Update code2llm_output/README.md
- Update code2llm_output/context.md
- Update docs/adr/adr-auto-002-autonomous-decision-llm.md

### Test
- Update tests/test_drive_orchestrator.py
- Update tests/test_planning_llm.py
- Update tests/test_plugin_router.py

### Other
- Update .koru/project.json
- Update code2llm_output/analysis.toon.yaml
- Update code2llm_output/evolution.toon.yaml
- Update code2llm_output/map.toon.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.282] - 2026-05-25

### Docs
- Update README.md
- Update code2llm_output/README.md
- Update code2llm_output/context.md
- Update docs/adr/adr-auto-002-autonomous-decision-llm.md

### Test
- Update tests/conftest.py
- Update tests/test_autonomous.py
- Update tests/test_cli.py
- Update tests/test_command_catalog_store.py
- Update tests/test_docker_ide_matrix.py
- Update tests/test_verification_cycle_integration.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update code2llm_output/analysis.toon.yaml
- Update code2llm_output/batch_1/analysis.toon.yaml
- Update code2llm_output/evolution.toon.yaml
- Update code2llm_output/map.toon.yaml
- Update code2llm_output/src/analysis.toon.yaml
- Update code2llm_output/src_part2/analysis.toon.yaml
- Update code2llm_output/src_part3/analysis.toon.yaml
- Update code2llm_output/src_part4/analysis.toon.yaml
- ... and 16 more files

## [0.1.281] - 2026-05-25

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md

### Test
- Update tests/test_autonomous_runtime.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_doctor.py
- Update tests/test_doctor_facade.py
- Update tests/test_ide_client_contract.py
- Update tests/test_koruide_client.py
- Update tests/test_koruide_daemon_handlers_console_log.py
- Update tests/test_mcp_server.py
- Update tests/test_strategy_prompt.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update package-lock.json
- Update plugins/koru-autopilot-antigravity/src/command-catalog.test.ts
- Update plugins/koru-autopilot-cursor/src/command-catalog.test.ts
- Update plugins/koru-autopilot-shared/src/bridge-helpers.ts
- Update plugins/koru-autopilot-shared/src/index.ts
- Update plugins/koru-autopilot-shared/src/types.ts
- Update plugins/koru-autopilot-vscode/out/extension.js
- ... and 14 more files

## [0.1.280] - 2026-05-25

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Test
- Update tests/test_autonomous_operator_reload.py
- Update tests/test_cli.py
- Update tests/test_ide_reload.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update project/logic.pl
- Update project/map.toon.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.279] - 2026-05-25

### Docs
- Update README.md
- Update docs/refactoring/REFACTORING_PLAN.md
- Update plugins/koru-autopilot-cursor/CHANGELOG.md
- Update project/src/context.md
- Update project/src_part2/context.md
- Update project/src_part3/context.md
- Update project/src_part4/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_autonomy_strategy.py
- Update tests/test_cli.py
- Update tests/test_init.py
- Update tests/test_koruide_daemon_handlers_ack.py
- Update tests/test_semcod_tools.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update koru.yaml
- Update plugins/koru-autopilot-cursor/package.json
- Update plugins/koru-autopilot-cursor/src/extension.ts
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- ... and 12 more files

## [0.1.278] - 2026-05-25

### Docs
- Update README.md
- Update plugins/koru-autopilot-cursor/CHANGELOG.md

### Test
- Update tests/test_autonomous_cycle_config.py
- Update tests/test_autonomous_operator.py
- Update tests/test_autonomous_runtime.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_deployment_events.py
- Update tests/test_ide_doctor_cli.py
- Update tests/test_install_checks.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update .planfile/sprints/current.yaml.lock
- Update plugins/koru-autopilot-cursor/package.json
- Update plugins/koru-autopilot-cursor/src/extension.ts
- Update uv.lock
- Update wup.yaml

## [0.1.277] - 2026-05-25

### Docs
- Update README.md
- Update plugins/koru-autopilot-cursor/CHANGELOG.md

### Test
- Update tests/test_autonomous_operator.py
- Update tests/test_ide_doctor_cli.py
- Update tests/test_install_checks.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-cursor/package.json
- Update plugins/koru-autopilot-cursor/src/extension.ts
- Update uv.lock
- Update wup.yaml

## [0.1.276] - 2026-05-25

### Docs
- Update README.md

### Test
- Update tests/test_autonomous_startup.py
- Update tests/test_observability_dsl.py

### Other
- Update .koru/project.json
- Update uv.lock
- Update wup.yaml

## [0.1.275] - 2026-05-25

### Docs
- Update README.md

### Test
- Update tests/test_observability_dsl.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.274] - 2026-05-25

### Docs
- Update README.md

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update wup.yaml

## [0.1.273] - 2026-05-25

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_cycle_chat_activity_tickets.py
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_observability_dsl.py

### Other
- Update .koru/project.json
- Update wup.yaml

## [0.1.272] - 2026-05-25

### Docs
- Update README.md
- Update plugins/koru-autopilot-vscode/CHANGELOG.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_cycle_drive_retry.py
- Update tests/test_autonomous_operator_reload.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update plugins/koru-autopilot-vscode/src/ides/cursor.test.ts
- Update plugins/koru-autopilot-vscode/src/ides/cursor.ts
- Update plugins/koru-autopilot-vscode/src/ides/ide-strategy.ts
- ... and 4 more files

## [0.1.271] - 2026-05-25

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/interfaces/koru-interface-registry.yaml
- Update plugins/koru-autopilot-vscode/CHANGELOG.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_autonomous_operator.py
- Update tests/test_autonomous_redrive_cooldown.py
- Update tests/test_autonomous_startup.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_cli.py
- Update tests/test_decision_trace.py
- Update tests/test_ide_reload.py
- ... and 4 more files

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update Makefile
- Update app.doql.less
- Update assert
- Update koru.yaml
- Update planfile.yaml
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- ... and 32 more files

## [0.1.270] - 2026-05-25

### Docs
- Update README.md

### Test
- Update tests/test_interface_registry.py
- Update tests/test_koruide_client.py
- Update tests/test_serve.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update wup.yaml

## [0.1.269] - 2026-05-25

### Docs
- Update README.md

### Test
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_decision_trace.py
- Update tests/test_ide_adapters.py
- Update tests/test_planfile_queue.py
- Update tests/test_scan.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.268] - 2026-05-25

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Test
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_koruide_client.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update duplication.toon
- Update project/logic.pl
- Update project/map.toon.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.267] - 2026-05-25

### Docs
- Update README.md
- Update code2llm_output/README.md
- Update code2llm_output/context.md
- Update plugins/koru-autopilot-vscode/CHANGELOG.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update code2llm_output/analysis.toon.yaml
- Update code2llm_output/batch_1/analysis.toon.yaml
- Update code2llm_output/evolution.toon.yaml
- Update code2llm_output/map.toon.yaml
- Update code2llm_output/src/analysis.toon.yaml
- Update code2llm_output/src_part2/analysis.toon.yaml
- Update code2llm_output/src_part3/analysis.toon.yaml
- Update code2llm_output/src_part4/analysis.toon.yaml
- ... and 25 more files

## [0.1.266] - 2026-05-25

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Test
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_serve.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update project/logic.pl
- Update project/map.toon.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.265] - 2026-05-25

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_activity_log.py
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_ide_work.py
- Update tests/test_scan.py
- Update tests/test_serve.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update koru.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- ... and 14 more files

## [0.1.264] - 2026-05-25

### Docs
- Update README.md

### Test
- Update tests/test_ide_reload.py
- Update tests/test_operator_pipeline.py

### Other
- Update .koru/project.json
- Update uv.lock
- Update wup.yaml

## [0.1.263] - 2026-05-25

### Docs
- Update README.md
- Update code2llm_output/README.md
- Update code2llm_output/context.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_loop_runner.py

### Other
- Update .coverage_data/coverage.json
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update .pretest.yml
- Update code2llm_output/analysis.toon.yaml
- Update code2llm_output/batch_1/analysis.toon.yaml
- Update code2llm_output/evolution.toon.yaml
- Update code2llm_output/map.toon.yaml
- Update code2llm_output/src/analysis.toon.yaml
- ... and 30 more files

## [0.1.262] - 2026-05-24

### Docs
- Update README.md
- Update plugins/koru-autopilot-vscode/CHANGELOG.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_loop_runner.py
- Update tests/test_docker_ide_matrix.py
- Update tests/test_drive_orchestrator.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update .pretest.yml
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update plugins/koru-autopilot-vscode/src/ides/cursor.test.ts
- ... and 20 more files

## [0.1.261] - 2026-05-24

### Docs
- Update README.md
- Update docs/llm-tools/README.md
- Update docs/project-discovery-strategy.md
- Update plugins/koru-autopilot-vscode/CHANGELOG.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous_redrive_cooldown.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_plugin_router.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update Makefile
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update project/analysis.toon.yaml
- ... and 19 more files

## [0.1.260] - 2026-05-24

### Docs
- Update README.md
- Update plugins/koru-autopilot-vscode/CHANGELOG.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_docker_ide_matrix.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update scripts/docker-ide-matrix-entrypoint.sh
- Update uv.lock
- ... and 1 more files

## [0.1.259] - 2026-05-24

### Docs
- Update README.md

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.258] - 2026-05-24

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_cli.py
- Update tests/test_drive_orchestrator.py

### Other
- Update .koru/project.json
- Update .planfile/.store.lock
- Update .planfile/config.yaml
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update uv.lock
- Update wup.yaml

## [0.1.257] - 2026-05-24

### Docs
- Update README.md
- Update plugins/koru-autopilot-vscode/CHANGELOG.md

### Test
- Update tests/ides/__init__.py
- Update tests/ides/test_cursor_strategy.py
- Update tests/test_autonomous.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_cli.py
- Update tests/test_drive_orchestrator.py

### Other
- Update .koru/project.json
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update plugins/koru-autopilot-vscode/src/ide-control-strategy.ts
- Update plugins/koru-autopilot-vscode/src/ides/cursor.ts
- Update plugins/koru-autopilot-vscode/src/ides/ide-strategy.ts
- Update plugins/koru-autopilot-vscode/src/ides/index.ts
- ... and 7 more files

## [0.1.256] - 2026-05-24

### Docs
- Update README.md

### Test
- Update tests/test_activity_log.py
- Update tests/test_autonomous.py
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_ide_reload.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-jetbrains/src/main/kotlin/com/semcod/koru/autopilot/ChatInjector.kt
- Update plugins/koru-autopilot-jetbrains/src/main/kotlin/com/semcod/koru/autopilot/KoruAutopilotService.kt
- Update uv.lock
- Update wup.yaml

## [0.1.255] - 2026-05-24

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.254] - 2026-05-24

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.253] - 2026-05-24

### Docs
- Update README.md
- Update docs/README.md
- Update docs/autonomy-ide-cursor.md
- Update docs/llm-tools/README.md
- Update docs/project-discovery-strategy.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_startup.py
- Update tests/test_autonomy_prompts.py
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_code2llm_discovery.py
- Update tests/test_ide_adapters.py
- Update tests/test_ide_doctor_cli.py
- Update tests/test_ide_work.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.252] - 2026-05-24

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous_scenarios.py
- Update tests/test_ide_work.py
- Update tests/test_scan.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- ... and 10 more files

## [0.1.251] - 2026-05-24

### Docs
- Update README.md

### Test
- Update tests/test_autonomous_diagnostics.py
- Update tests/test_autonomous_scenarios.py
- Update tests/test_ide_work.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.250] - 2026-05-24

### Docs
- Update README.md
- Update docs/refactor/ide-bridge-2026.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_scenarios.py
- Update tests/test_ide_adapters.py
- Update tests/test_ide_work.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.249] - 2026-05-24

### Docs
- Update README.md
- Update docs/autopilot-quickstart.md
- Update docs/refactor/ide-bridge-2026.md

### Test
- Update tests/test_cli.py
- Update tests/test_ide_adapters.py
- Update tests/test_ide_doctor_cli.py
- Update tests/test_operator_pipeline.py

### Other
- Update .koru/project.json
- Update wup.yaml

## [0.1.248] - 2026-05-24

### Other
- Update .koru/project.json
- Update plugins/koru-autopilot-vscode/src/probe-ladder.test.ts
- Update plugins/koru-autopilot-vscode/src/probe-ladder.ts
- Update project.sh
- Update uv.lock
- Update wup.yaml

## [0.1.247] - 2026-05-24

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.246] - 2026-05-24

### Docs
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/context.md

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/duplication.toon.yaml
- Update project/index.html
- Update project/logic.pl
- Update project/map.toon.yaml
- ... and 3 more files

## [0.1.245] - 2026-05-24

### Docs
- Update README.md

### Test
- Update tests/test_cli.py

### Other
- Update uv.lock

## [0.1.244] - 2026-05-24

### Docs
- Update README.md

### Other
- Update .koru/project.json
- Update uv.lock
- Update wup.yaml

## [0.1.243] - 2026-05-24

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_planfile_queue.py
- Update tests/test_serve.py

### Other
- Update .koru/project.json
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 10 more files

## [0.1.242] - 2026-05-24

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Other
- Update app.doql.less
- Update project/calls.png
- Update project/duplication.toon.yaml
- Update project/index.html
- Update project/logic.pl
- Update project/map.toon.yaml
- Update uv.lock

## [0.1.241] - 2026-05-24

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Other
- Update app.doql.less
- Update project/logic.pl
- Update project/map.toon.yaml
- Update uv.lock

## [0.1.240] - 2026-05-24

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Test
- Update tests/test_observation_mesh_e2e.py
- Update tests/test_wizard_env_e2e.py

### Other
- Update app.doql.less
- Update planfile.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 6 more files

## [0.1.239] - 2026-05-24

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update code2llm_output/README.md
- Update code2llm_output/context.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_cli.py
- Update tests/test_provider_browser_upload.py
- Update tests/test_serve.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update code2llm_output/analysis.toon.yaml
- Update code2llm_output/batch_1/analysis.toon.yaml
- Update code2llm_output/evolution.toon.yaml
- Update code2llm_output/map.toon.yaml
- Update code2llm_output/src/analysis.toon.yaml
- Update code2llm_output/src_part2/analysis.toon.yaml
- ... and 21 more files

## [0.1.238] - 2026-05-24

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update code2llm_output/README.md
- Update code2llm_output/context.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_cli.py
- Update tests/test_provider_browser_upload.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update code2llm_output/analysis.toon.yaml
- Update code2llm_output/batch_1/analysis.toon.yaml
- Update code2llm_output/evolution.toon.yaml
- Update code2llm_output/map.toon.yaml
- Update code2llm_output/src/analysis.toon.yaml
- Update code2llm_output/src_part2/analysis.toon.yaml
- ... and 32 more files

## [0.1.237] - 2026-05-24

### Docs
- Update README.md

### Other
- Update .koru/project.json
- Update uv.lock
- Update wup.yaml

## [0.1.236] - 2026-05-24

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_runtime.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update uv.lock
- Update wup.yaml

## [0.1.235] - 2026-05-24

### Docs
- Update README.md
- Update docs/koru_auto_vs_observe_up.md

### Test
- Update testql-scenarios/cli-smoke.testql.toon.yaml
- Update tests/test_autonomous.py
- Update tests/test_autonomous_redrive_cooldown.py
- Update tests/test_autonomous_startup.py
- Update tests/test_cqrs_wup_context.py
- Update tests/test_koruapi.py
- Update tests/test_korudsl.py
- Update tests/test_operator_pipeline.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update examples/docker-compose-remote-mesh.yml
- Update examples/remote_orchestration_demo.py
- Update uv.lock
- Update wup.yaml

## [0.1.234] - 2026-05-23

### Docs
- Update README.md

### Test
- Update tests/test_cli.py
- Update tests/test_remote_control.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.233] - 2026-05-23

### Docs
- Update README.md
- Update docs/koru_auto_vs_observe_up.md

### Test
- Update tests/test_cqrs_autonomous_checkpoint_context.py
- Update tests/test_cqrs_env_config_context.py
- Update tests/test_cqrs_planfile_queue_context.py
- Update tests/test_cqrs_tasks_context.py

### Other
- Update .planfile/sprints/current.yaml
- Update uv.lock

## [0.1.232] - 2026-05-23

### Docs
- Update README.md

### Test
- Update tests/test_cqrs_primitives.py
- Update tests/test_cqrs_topology_context.py

### Other
- Update .koru/project.json
- Update uv.lock
- Update wup.yaml

## [0.1.231] - 2026-05-23

### Docs
- Update README.md
- Update docs/refactoring_plan.md

### Test
- Update tests/test_cqrs_autonomous_checkpoint_context.py
- Update tests/test_cqrs_planfile_queue_context.py
- Update tests/test_cqrs_primitives.py
- Update tests/test_cqrs_tasks_context.py
- Update tests/test_koruobserve_lifecycle.py
- Update tests/test_planfile_queue.py
- Update tests/test_tasks.py

### Other
- Update .planfile/sprints/current.yaml
- Update src/koruapi/dashboard_template.html
- Update uv.lock

## Supplemental historical notes for 0.1.231 (2026-05-23, part 1)

### Docs
- Update README.md
- Update docs/refactoring_plan.md

### Test
- Update tests/test_cqrs_autonomous_checkpoint_context.py
- Update tests/test_cqrs_planfile_queue_context.py
- Update tests/test_cqrs_primitives.py
- Update tests/test_cqrs_tasks_context.py
- Update tests/test_koruobserve_lifecycle.py
- Update tests/test_planfile_queue.py
- Update tests/test_tasks.py

### Other
- Update .planfile/sprints/current.yaml
- Update src/koruapi/dashboard_template.html
- Update uv.lock

## [0.1.230] - 2026-05-23

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update plugins/koru-autopilot-vscode/CHANGELOG.md
- Update project/README.md
- Update project/context.md

### Test
- Update testql-scenarios/cli-koru-live.testql.toon.yaml
- Update testql-scenarios/cli-koru.testql.toon.yaml
- Update testql-scenarios/cli-koru_api.testql.toon.yaml
- Update testql-scenarios/cli-koru_dsl.testql.toon.yaml
- Update testql-scenarios/cli-koru_wup_testql.testql.toon.yaml
- Update testql-scenarios/cli-smoke.testql.toon.yaml
- Update tests/test_autonomous.py
- Update tests/test_autonomous_diag_markers.py
- Update tests/test_autonomous_redrive_cooldown.py
- Update tests/test_autonomous_startup.py
- ... and 12 more files

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update plugins/koru-autopilot-vscode/src/probe-ladder.test.ts
- Update plugins/koru-autopilot-vscode/src/probe-ladder.ts
- ... and 23 more files

## [0.1.229] - 2026-05-22

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/cqrs-event-sourcing.md

### Test
- Update tests/test_cli.py
- Update tests/test_cqrs_local_manager_context.py
- Update tests/test_cqrs_topology_context.py
- Update tests/test_doctor_koru_auto_probe.py

### Other
- Update .koru/project.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update planfile.yaml
- Update project/logic.pl
- Update project/map.toon.yaml
- Update scripts/activate-koru-dev.sh
- Update scripts/koru-from-repo.sh
- Update uv.lock
- ... and 1 more files

## [0.1.228] - 2026-05-22

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_activity_log.py
- Update tests/test_autonomous_operator_unsupported_ide.py
- Update tests/test_autopilot_daemon.py

### Other
- Update .koru/project.json
- Update .planfile/sprints/current.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 10 more files

## [0.1.227] - 2026-05-22

### Docs
- Update README.md

### Test
- Update tests/test_cli.py
- Update tests/test_doctor_facade.py

### Other
- Update planfile.yaml
- Update uv.lock

## [0.1.226] - 2026-05-22

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_capture_host_template.py
- Update tests/test_dashboard_projects_by_ide.py
- Update tests/test_koruvision_capture.py
- Update tests/test_koruvision_mesh.py
- Update tests/test_provider_portal_screencast.py
- Update tests/test_vision_provider_mime.py

### Other
- Update .koru/project.json
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 13 more files

## [0.1.225] - 2026-05-22

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.224] - 2026-05-22

### Docs
- Update README.md
- Update docs/plans/capture-providers-refactor.md

### Test
- Update tests/test_dashboard_projects_by_ide.py
- Update tests/test_koruvision_capture.py
- Update tests/test_provider_browser_upload.py
- Update tests/test_provider_obs.py
- Update tests/test_provider_portal_screencast.py
- Update tests/test_screencast_session.py
- Update tests/test_serve.py

### Other
- Update src/koruapi/dashboard_template.html
- Update src/korumesh/capture_host.html
- Update src/korumesh/grid_template.html
- Update uv.lock

## [0.1.223] - 2026-05-22

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/plans/capture-providers-refactor.md

### Test
- Update tests/test_koruobserve_diagnostics.py
- Update tests/test_observe_providers_cli.py

### Other
- Update src/korumesh/grid_template.html
- Update uv.lock

## [0.1.222] - 2026-05-22

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/plans/capture-providers-refactor.md

### Other
- Update uv.lock

## Supplemental historical notes for 0.1.222 (2026-05-22, part 1)

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/plans/capture-providers-refactor.md

### Other
- Update uv.lock

## [0.1.221] - 2026-05-22

### Docs
- Update CHANGELOG.md
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_configurator.py
- Update tests/test_docker_capture.py
- Update tests/test_env_config.py
- Update tests/test_koruvision_agent.py
- Update tests/test_provider_portal_screencast.py
- Update tests/test_serve.py
- Update tests/test_vision_interval_floor.py
- Update tests/test_wizard_cli.py
- Update tests/test_wizard_env_e2e.py
- Update tests/test_wizard_ide_extras.py

### Other
- Update Taskfile.yml
- Update app.doql.less
- Update docker/capture/Dockerfile
- Update docker/capture/entrypoint-x11.sh
- Update docker/capture/run.sh
- Update docker/capture/smoke.py
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- ... and 16 more files

## [0.1.220] - 2026-05-22

### Docs
- Update CHANGELOG.md
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/korudsl-koruapi.md
- Update docs/plans/capture-providers-refactor.md
- Update docs/plans/observation-mesh-plan.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autopilot_ide.py
- Update tests/test_koruobserve_diagnostics.py
- Update tests/test_serve.py
- Update tests/test_wizard_env_e2e.py

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 10 more files

## Supplemental historical notes for 0.1.10 (2026-05-22, part 1)

### Fixed
- Fix unused-imports issues (ticket-ac3e3e72)
- Fix unused-imports issues (ticket-0be99f9a)
- Fix string-concat issues (ticket-460d377a)
- Fix unused-imports issues (ticket-86efd68a)
- Fix unused-imports issues (ticket-a0a11851)
- Fix unused-imports issues (ticket-c1addf51)
- Fix string-concat issues (ticket-1e8e27bb)
- Fix unused-imports issues (ticket-b862d3bb)
- Fix unused-imports issues (ticket-57eac975)
- Fix string-concat issues (ticket-c05efabe)
- Fix unused-imports issues (ticket-42a69c3b)
- Fix string-concat issues (ticket-ccb7e1ba)
- Fix unused-imports issues (ticket-de661919)
- Fix unused-imports issues (ticket-7ffe0d43)
- Fix string-concat issues (ticket-58b20284)
- Fix unused-imports issues (ticket-c2b3c217)
- Fix unused-imports issues (ticket-93937f67)
- Fix unused-imports issues (ticket-a6407376)

## [0.1.216] - 2026-05-22

### Fixed
- Keep Antigravity autopilot on the native `antigravity.sendPromptToAgentPanel` path only.
- Disable generic Antigravity focus/open fallbacks that can toggle the right-side agent panel.
- Refuse unsafe Windsurf fallback open commands when `windsurf.sendTextToChat` is unavailable.

## [0.1.215] - 2026-05-22

### Fixed
- Skip interactive `koru auto` onboarding when the project already has `.koru/` state.
- Persist first-run onboarding state under `.koru/onboarding.json` and `.koru/history.jsonl`.
- Keep Windsurf autopilot away from Cascade toggle commands in plugin 0.1.36.

## [0.1.214] - 2026-05-22

### Fixed
- Keep Windsurf autopilot on native chat delivery only, avoiding sidebar/open commands that can close Cascade.
- Bundle koru autopilot VSIX 0.1.32.

## [0.1.213] - 2026-05-22

### Fixed
- Prevent Windsurf autopilot from using the sidebar toggle command that can close the chat panel.
- Bundle koru autopilot VSIX 0.1.30.

## [0.1.211] - 2026-05-22

### Fixed
- Show the active Koru runtime version and executable path in the markdown handoff printed by `koru`.

## [0.1.209] - 2026-05-22

### Fixed
- Wait for Windsurf's native `windsurf.sendTextToChat` command before falling back to focus/paste injection.
- Bundle koru autopilot VSIX 0.1.29.

## [0.1.208] - 2026-05-22

### Fixed
- Report the bundled autopilot plugin version from installed PyPI wheels in `koru autopilot manage`.

## [0.1.206] - 2026-05-22

### Fixed
- Use Antigravity's native agent-panel prompt command for autopilot delivery.
- Bundle koru autopilot VSIX 0.1.28.

## Supplemental historical notes for 0.1.10 (2026-05-21, part 2)

### Fixed
- Fix unused-imports issues (ticket-d9588027)

## Supplemental historical notes for 0.1.10 (2026-05-21, part 3)

### Fixed
- Fix unused-imports issues (ticket-fc801415)
- Fix string-concat issues (ticket-a8763d2d)

## Supplemental historical notes for 0.1.10 (2026-05-21, part 4)

### Fixed
- Fix duplicate-imports issues (ticket-85954cf4)
- Fix unused-imports issues (ticket-02034a47)

## Supplemental historical notes for 0.1.10 (2026-05-21, part 5)

### Fixed
- Fix unused-imports issues (ticket-550c3386)
- Fix string-concat issues (ticket-e09efa67)

## Supplemental historical notes for 0.1.10 (2026-05-20, part 6)

### Fixed
- Fix wildcard-imports issues (ticket-7590895b)
- Fix unused-imports issues (ticket-0a61d6be)
- Fix unused-imports issues (ticket-9e01d7c7)
- Fix string-concat issues (ticket-b5e9485d)
- Fix string-concat issues (ticket-358e3d99)
- Fix string-concat issues (ticket-e9489236)
- Fix string-concat issues (ticket-5d4bc4ce)
- Fix unused-imports issues (ticket-45a43753)
- Fix string-concat issues (ticket-48b58582)
- Fix string-concat issues (ticket-e3fb4dfc)
- Fix unused-imports issues (ticket-f0d4bfb2)
- Fix string-concat issues (ticket-b3d48613)
- Fix string-concat issues (ticket-d657eabc)
- Fix unused-imports issues (ticket-f5b7db64)
- Fix string-concat issues (ticket-742be79f)
- Fix duplicate-imports issues (ticket-385fa7ca)
- Fix string-concat issues (ticket-b2ab541b)
- Fix unused-imports issues (ticket-8c527fde)
- Fix string-concat issues (ticket-e0b2d29b)
- Fix unused-imports issues (ticket-8032453c)
- Fix string-concat issues (ticket-48d5f9c0)
- Fix unused-imports issues (ticket-4b62c609)
- Fix llm-generated-code issues (ticket-0355e9e1)
- Fix unused-imports issues (ticket-75d68704)
- Fix unused-imports issues (ticket-025da852)
- Fix unused-imports issues (ticket-577b930b)
- Fix llm-generated-code issues (ticket-aa321302)
- Fix ai-boilerplate issues (ticket-1fbcf810)
- Fix unused-imports issues (ticket-c7c3d857)
- Fix llm-generated-code issues (ticket-65f0dfb8)
- Fix unused-imports issues (ticket-145676c9)
- Fix wildcard-imports issues (ticket-6b64b45b)
- Fix unused-imports issues (ticket-72b5fd2b)
- Fix unused-imports issues (ticket-e5adde4b)
- Fix unused-imports issues (ticket-d940493a)
- Fix string-concat issues (ticket-c919e166)
- Fix string-concat issues (ticket-0a1f98bb)
- Fix unused-imports issues (ticket-e2cd6a64)
- Fix unused-imports issues (ticket-672a7b01)
- Fix string-concat issues (ticket-7dfdde8d)
- Fix unused-imports issues (ticket-304ec8df)
- Fix unused-imports issues (ticket-92901632)
- Fix string-concat issues (ticket-b3256774)
- Fix smart-return-type issues (ticket-d2370920)
- Fix string-concat issues (ticket-daabb08a)
- Fix unused-imports issues (ticket-a484e8f1)
- Fix unused-imports issues (ticket-33228f4b)
- Fix unused-imports issues (ticket-b7f41e1c)
- Fix ai-boilerplate issues (ticket-efe78ad6)
- Fix unused-imports issues (ticket-2d5133c1)
- Fix string-concat issues (ticket-4b9139d2)
- Fix unused-imports issues (ticket-ea1e7cbc)
- Fix unused-imports issues (ticket-ef4a8613)
- Fix unused-imports issues (ticket-9f7812b0)
- Fix llm-generated-code issues (ticket-9525d2d9)
- Fix string-concat issues (ticket-1bd8c441)
- Fix unused-imports issues (ticket-f504f243)
- Fix ai-boilerplate issues (ticket-e11aa041)

## [0.1.156] - 2026-05-20

### Changed
- Keep the base runtime dependency set intentionally small and move optional
  lanes into extras: `api`, `agent`, `obs`, `queue`, `quality`, `watch`, and
  the aggregate `all`.
- Refresh `uv.lock` so package metadata for `koru` exposes the same extras as
  `pyproject.toml`.

### Added
- Document installation extras in the README.
- Add pyproject metadata tests that guard the lightweight runtime dependency
  set, `koru[all]` aggregation, and README coverage for each extra.
- Cross-link the formal IDE control-plane protocol specification from the
  README and documentation index, with documentation tests guarding those
  links.

### Docs
- Synchronize `docs/IDE_PROTOCOL.md` and
  `docs/specs/kide-002-koruide-api-v1.md` with current implementation state:
  keep `v1` wire contract normative, mark plugin lifecycle/reply-capture paths
  as capability-dependent, and clarify that `post_run_verify` is executed by
  the autonomous loop.

## Supplemental historical notes for 0.1.10 (2026-05-19, part 7)

### Fixed
- Fix relative-imports issues (ticket-f7325658)
- Fix string-concat issues (ticket-706f74be)

## Supplemental historical notes for 0.1.10 (2026-05-17, part 8)

### Fixed
- Fix unused-imports issues (ticket-a4a995e4)
- Fix magic-numbers issues (ticket-e4000400)
- Fix unused-imports issues (ticket-2c96edda)
- Fix magic-numbers issues (ticket-b4d2f46e)
- Fix ai-boilerplate issues (ticket-d939da3b)
- Fix magic-numbers issues (ticket-fc4c2035)
- Fix unused-imports issues (ticket-bac2611c)

## Supplemental historical notes for 0.1.10 (2026-05-13, part 9)

### Fixed
- Fix string-concat issues (ticket-4db6394c)

## Supplemental historical notes for 0.1.10 (2026-05-12, part 10)

### Fixed
- Fix wildcard-imports issues (ticket-4577c0f1)
- Fix ai-boilerplate issues (ticket-f68e6a91)
- Fix string-concat issues (ticket-c4df3c8f)

## Supplemental historical notes for 0.1.10 (2026-05-12, part 11)

### Fixed
- Fix unused-imports issues (ticket-de208989)
- Fix ai-boilerplate issues (ticket-844c8511)
- Fix unused-imports issues (ticket-67ef5047)

## [0.1.77] - 2026-05-13

### Added (WUP watch integration in `koru autonomous up`)
- `--wup-watch` flag: starts `wup watch <project> --mode testql` as a
  background subprocess alongside the autonomous loop; auto-detected via
  `wup.yaml` presence; respects `gate:wup` topology toggle.
- Per-cycle WUP health read from `.wup/service-health.json`: services with
  status `down`, `failed`, `failure`, or `error` are treated as diagnostics
  failures.
- **Automatic high-priority Planfile tickets** for every failing WUP service:
  `[AUTO-DIAG] wup-<service> needs attention` created in the queue specified
  by `--wup-ticket-queue` (default `default`) with `priority: high`;
  deduplicated via `.planfile/.koru/autoloop-diag/wup-<service>.failed` marker
  files — duplicate tickets are never created until the marker is removed.
- `--wup-diagnostic-tickets / --no-wup-diagnostic-tickets` (default on).
- `--wup-mode {default,testql}` (default `testql`): passed to `wup watch --mode`.
- Full `wup watch` CLI forwarding: `--wup-deps`, `--wup-scenarios-dir`,
  `--wup-testql-bin`, `--wup-track-dir`, `--wup-debounce`, `--wup-cooldown`,
  `--wup-cpu-throttle`, `--wup-quick-limit`, `--wup-config`.
- Env-var overrides: `WUP_WATCH`, `WUP_MODE`, `WUP_DEPS`,
  `WUP_SCENARIOS_DIR`, `WUP_TESTQL_BIN`, `WUP_TRACK_DIR`,
  `WUP_DIAGNOSTIC_TICKETS`, `WUP_TICKET_QUEUE`.
- `wup=<status>` field in per-cycle summary line; WUP subprocess cleanly
  terminated on loop exit/interrupt via `_stop_process`.

### Added (package-native autoloop diagnostics, previously shell-only)
- `--idle-diagnostics {off,quick,full,deep}`: runs `regix`, `wup status`,
  `redup`, `testql suite`, `redsl gate check`, `sumr` when queue is idle.
- `--diagnostic-tickets`: creates deduplicated Planfile tickets for each
  failing diagnostic check; controlled by `ENABLE_DIAGNOSTIC_TICKETS`.
- `--strict-diagnostics`: stops loop with exit code 2 on diagnostics failure.
- `--autopilot-action {drive,handoff,off}`, `--autopilot-on-idle-only`,
  `--autopilot-skip-on-diagnostics-fail`, `--autopilot-skip-statuses`.
- `--backoff-on-stagnation / --no-backoff-on-stagnation` + `--max-sleep-seconds`.
- `--scan-skip-if-clean` + `--scan-skip-after N`.
- `--topology-integration / --no-topology-integration`.
- Full legacy env-var compatibility: `ENABLE_IDLE_DIAGNOSTICS`,
  `IDLE_DIAGNOSTICS_PROFILE`, `ENABLE_DIAGNOSTIC_TICKETS`,
  `DIAGNOSTIC_TICKET_QUEUE`, `DIAGNOSTIC_TICKET_PRIORITY`, `DIAG_STATE_DIR`,
  `STRICT_DIAGNOSTICS`, `AUTOPILOT_ACTION`, `AUTOPILOT_ON_IDLE_ONLY`,
  `AUTOPILOT_SKIP_ON_DIAGNOSTICS_FAIL`, `AUTOPILOT_SKIP_STATUSES`,
  `BACKOFF_ON_STAGNATION`, `SCAN_SKIP_IF_CLEAN`, `TOPOLOGY_INTEGRATION`.

### Fixed
- `koru autonomous up`: `QueueLoopResult` has no `ticket_id` — log line after
  autopilot `drive` on `waiting_input` now uses the last id from ``waiting``;
  added `_queue_loop_waiting_ticket_label` helper.

### Added (autoloop stagnation control)
- `scripts/koru-autoloop.sh` now detects stagnation (same
  `last_status + waiting_ticket_id` across consecutive cycles) and reacts:
  - **Skip-autopilot-on-stuck-status** — `AUTOPILOT_SKIP_STATUSES`
    (default `waiting_input`): autopilot drive fires once when the status
    appears, then is skipped on subsequent identical cycles to stop hammering
    a ticket that is genuinely blocked on human input.
  - **Exponential sleep backoff** — `BACKOFF_ON_STAGNATION=true` (default) +
    `MAX_SLEEP_SECONDS=900`: sleep grows `SLEEP_SECONDS × 2^streak` capped at
    `MAX_SLEEP_SECONDS`. Resets when status or waiting ticket id changes.
  - **Scan-skip-if-clean** — `SCAN_SKIP_IF_CLEAN=false` (opt-in) +
    `SCAN_SKIP_AFTER=1`: after N consecutive `koru scan: no suggestions`
    outputs, subsequent scans are skipped while `git rev-parse HEAD` is
    unchanged.
- Per-cycle summary line now includes `waiting=<ticket_id|none>`,
  `streak=<n>`, and the effective `sleep=<seconds>s`.
- New vars surfaced in `queue:autoloop` Taskfile entry with sane defaults.

### Added
- `scripts/koru-autoloop.sh` rewritten as the canonical unattended loop:
  supports `TICKET_SOURCES=queue|scan|all`, optional idle diagnostics
  (regix / wup / redup / testql / redsl / sumr) with `IDLE_DIAGNOSTICS_PROFILE`,
  `STRICT_DIAGNOSTICS`, `[AUTO-DIAG]` ticket auto-creation with dedup markers,
  autopilot `drive|handoff|off`, `MAX_CYCLES`, `INITIAL_DELAY_SECONDS`, and
  source-install overrides (`KORU_CMD`, `KORU_PLANFILE_CMD`, `KORU_PYTHONPATH`).
  Backward compatible: previous env vars (`PROJECT`, `ACTOR`, `QUEUE_NAME`,
  `MAX_ITERATIONS`, `SLEEP_SECONDS`, `ENABLE_SCAN`, `ENABLE_AUTOPILOT_DRIVE`,
  `ENABLE_INTERACTIVE`, `DRIVE_PROMPT`) keep their original semantics.
- `scripts/koru-autoloop-reset-diag-markers.sh` (+ tiny
  `scripts/_koru_autodiag_filter_tickets.py` helper) — clears autoloop
  diagnostic dedup markers and optionally closes matching open `[AUTO-DIAG]`
  tickets via `planfile ticket update`.
- New `queue:autoloop:reset-diag-markers` Taskfile entry; `queue:autoloop`
  extended to expose every new env var with sane defaults.

### Changed
- Consumer Taskfiles can now replace ~400-line inline autoloop blocks with a
  thin `bash $KORU_HOME/scripts/koru-autoloop.sh` wrapper driven by env vars.
- Added project topology support (`.koru/topology.yaml`) and new
  `koru topology` subcommand for viewing/editing component and pipeline
  enablement from CLI (`--format json`, `--enable/--disable`,
  `--enable-pipeline/--disable-pipeline`, `--is-enabled`).
- `koru serve` dashboard now exposes `GET/POST /api/topology` and renders a
  new **Topology & pipelines** panel with checkbox-based edits persisted to
  `.koru/topology.yaml`.
- `scripts/koru-autoloop.sh` now honors topology toggles:
  `scan:on-change`, `autoloop:queue`, `idle-diagnostics`, `autopilot:drive`
  pipelines and per-tool diagnostic component switches (regix/wup/redup/
  testql/redsl/sumr).
- Quality tasks now honor topology gate flags:
  `quality:regix` ↔ `gate:regix`, `quality:redup*` ↔ `gate:redup`,
  `quality:sumr:*` ↔ `gate:sumr`.

## [0.1.76] - 2026-05-13

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py

### Other
- Update uv.lock

## [0.1.75] - 2026-05-13

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py

### Other
- Update uv.lock

## [0.1.74] - 2026-05-13

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py

### Other
- Update uv.lock

## [0.1.73] - 2026-05-13

### Docs
- Update CHANGELOG.md
- Update README.md

### Test
- Update tests/test_planfile_queue.py

### Other
- Update uv.lock

## [0.1.72] - 2026-05-13

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update uv.lock

## [0.1.71] - 2026-05-13

### Docs
- Update README.md

### Other
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update uv.lock

## [0.1.70] - 2026-05-13

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Other
- Update project/duplication.toon.yaml
- Update project/map.toon.yaml
- Update uv.lock

## [0.1.69] - 2026-05-13

### Docs
- Update CHANGELOG.md
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update .code2llm_cache/app_1778613276699000000_28970.pkl
- Update .code2llm_cache/autonomous_1778659699568702189_15048.pkl
- Update .code2llm_cache/bootstrap_1778612883007000000_15786.pkl
- Update .code2llm_cache/cli_command_1778651740833531424_27525.pkl
- Update .code2llm_cache/context_1778651740838531442_42132.pkl
- Update .code2llm_cache/doctor_1778651740875531574_19704.pkl
- Update .code2llm_cache/extension_1778666364997964239_11430.pkl
- Update .code2llm_cache/extension_1778668075114051194_11664.pkl
- Update .code2llm_cache/package_1778666405224925115_2330.pkl
- Update .code2llm_cache/package_1778668061289910171_2330.pkl
- ... and 28 more files

## [0.1.68] - 2026-05-13

### Docs
- Update README.md

### Other
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update uv.lock

## [0.1.67] - 2026-05-13

### Docs
- Update README.md

### Other
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update uv.lock

## [0.1.66] - 2026-05-13

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py

### Other
- Update uv.lock

## [0.1.65] - 2026-05-13

### Docs
- Update README.md
- Update plugins/koru-autopilot-vscode/CHANGELOG.md
- Update plugins/koru-autopilot-vscode/README.md

### Test
- Update tests/test_scan.py

### Other
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update uv.lock

## [0.1.64] - 2026-05-12

### Docs
- Update README.md

### Test
- Update tests/test_planfile_queue.py

### Other
- Update uv.lock

## [0.1.63] - 2026-05-12

### Docs
- Update README.md

### Other
- Update services/healing-webhook/app.py
- Update uv.lock

## [0.1.62] - 2026-05-12

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py

### Other
- Update uv.lock

## [0.1.61] - 2026-05-12

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_scan.py

### Other
- Update uv.lock

## [0.1.60] - 2026-05-12

### Docs
- Update README.md

### Test
- Update tests/test_doctor.py

### Other
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update uv.lock

## [0.1.59] - 2026-05-12

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.58] - 2026-05-12

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_docker_e2e.py

### Other
- Update .code2llm_cache/Dockerfile_1778596139000000000_1532.pkl
- Update .code2llm_cache/planfile-sync-todo_1778596054089531179_8721.pkl
- Update .code2llm_cache/planfile_1778596141701942870_35943.pkl
- Update .code2llm_cache/pyproject_1778596186490937936_2031.pkl
- Update planfile.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- ... and 10 more files

## [0.1.57] - 2026-05-12

### Docs
- Update CHANGELOG.md
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_context.py
- Update tests/test_doctor.py
- Update tests/test_init.py
- Update tests/test_planfile_queue.py

### Other
- Update .code2llm_cache/autonomous_1778595812604000000_13364.pkl
- Update .gitignore
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update planfile.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- ... and 14 more files

## [0.1.56] - 2026-05-12

### Docs
- Update README.md
- Update project/context.md

### Test
- Update tests/test_scan.py

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/flow.png
- Update project/map.toon.yaml
- ... and 2 more files

## [0.1.55] - 2026-05-12

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.54] - 2026-05-12

### Docs
- Update README.md

### Test
- Update tests/test_docker_e2e.py

## [0.1.53] - 2026-05-12

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.52] - 2026-05-12

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_daemon.py

### Other
- Update uv.lock

## [0.1.51] - 2026-05-12

### Docs
- Update README.md
- Update docs/cli-examples.md
- Update docs/llm-tools/goal/README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autopilot_client_drive_errors.py
- Update tests/test_autopilot_plugin_installer.py

### Other
- Update uv.lock

## [0.1.50] - 2026-05-12

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.49] - 2026-05-12

### Docs
- Update README.md
- Update docs/ai-tool-support-roadmap-2026.md
- Update docs/cli-examples.md

### Test
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_e2e.py
- Update tests/test_tools.py

### Other
- Update uv.lock

## [0.1.48] - 2026-05-12

### Docs
- Update README.md
- Update docs/autopilot-quickstart.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_host_setup.py
- Update tests/test_autopilot_plugin_installer.py

### Other
- Update uv.lock

## [0.1.47] - 2026-05-12

### Docs
- Update README.md
- Update docs/autopilot-quickstart.md

### Test
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_host_setup.py
- Update tests/test_init.py

### Other
- Update uv.lock

## [0.1.46] - 2026-05-12

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py

### Other
- Update uv.lock

## [0.1.45] - 2026-05-12

### Docs
- Update README.md

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update uv.lock

## [0.1.44] - 2026-05-12

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_injector.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update uv.lock

## [0.1.43] - 2026-05-12

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update uv.lock

## [0.1.42] - 2026-05-12

### Docs
- Update README.md

### Test
- Update tests/test_cli.py
- Update tests/test_init.py

### Other
- Update uv.lock

## [0.1.41] - 2026-05-12

### Docs
- Update README.md
- Update docs/ai-tool-registry-2026.yaml

### Test
- Update tests/test_agent_cli.py
- Update tests/test_agents.py
- Update tests/test_cli.py
- Update tests/test_init.py

### Other
- Update uv.lock

## [0.1.40] - 2026-05-12

### Docs
- Update README.md
- Update docs/ai-tool-registry-2026.yaml
- Update docs/autopilot-quickstart.md

### Test
- Update tests/test_agent_cli.py
- Update tests/test_agents.py
- Update tests/test_autonomous.py

### Other
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update plugins/koru-autopilot-vscode/src/socketPath.ts
- Update uv.lock

## [0.1.39] - 2026-05-12

### Docs
- Update README.md
- Update docs/ai-tool-registry-2026.yaml

### Test
- Update tests/test_agent_cli.py
- Update tests/test_agents.py

### Other
- Update uv.lock

## [0.1.38] - 2026-05-12

### Docs
- Update README.md
- Update docs/ai-tool-registry-2026.yaml
- Update docs/cli-examples.md

### Test
- Update tests/test_agents.py
- Update tests/test_e2e.py
- Update tests/test_serve.py
- Update tests/test_tasks.py
- Update tests/test_tools.py

### Other
- Update uv.lock

## [0.1.37] - 2026-05-12

### Docs
- Update README.md
- Update docs/autopilot-quickstart.md

### Test
- Update tests/test_autopilot_socket_path.py
- Update tests/test_planfile_queue.py

### Other
- Update uv.lock

## [0.1.36] - 2026-05-12

### Docs
- Update README.md
- Update docs/ai-tool-registry-2026.yaml
- Update docs/ai-tool-support-roadmap-2026.md
- Update docs/cli-examples.md

### Test
- Update tests/test_cli.py
- Update tests/test_context.py
- Update tests/test_tools.py

### Other
- Update uv.lock

## [0.1.35] - 2026-05-12

### Docs
- Update README.md
- Update docs/cli-examples.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_cli.py

### Other
- Update uv.lock

## [0.1.34] - 2026-05-12

### Docs
- Update README.md

### Other
- Update scripts/autopilot-ide-autodetect-smoke.sh
- Update uv.lock

## [0.1.33] - 2026-05-12

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_ide.py

### Other
- Update todo.txt
- Update uv.lock

## [0.1.32] - 2026-05-12

### Docs
- Update README.md

### Test
- Update tests/test_cli.py

### Other
- Update uv.lock

## [0.1.31] - 2026-05-12

### Docs
- Update CHANGELOG.md
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_cli.py
- Update tests/test_serve.py
- Update tests/test_topology.py

### Other
- Update .code2llm_cache/Taskfile_1778525237055265475_27883.pkl
- Update .code2llm_cache/_koru_autodiag_filter_tickets_1778524403703486605_1528.pkl
- Update .code2llm_cache/cli_1778567150374650580_51708.pkl
- Update .code2llm_cache/cli_command_1778518432434194270_18308.pkl
- Update .code2llm_cache/goal_1778518324199028450_12224.pkl
- Update .code2llm_cache/ide_1778518418959049129_8357.pkl
- Update .code2llm_cache/koru-autoloop-reset-diag-markers_1778524392710367896_3447.pkl
- Update .code2llm_cache/koru-autoloop_1778525155990423131_17609.pkl
- Update .code2llm_cache/planfile_1778518061975203793_35931.pkl
- Update .code2llm_cache/prefact_1778517966479175023_1664.pkl
- ... and 25 more files

## [0.1.30] - 2026-05-11

### Docs
- Update CHANGELOG.md
- Update README.md

### Other
- Update Taskfile.yml
- Update scripts/_koru_autodiag_filter_tickets.py
- Update scripts/koru-autoloop-reset-diag-markers.sh
- Update scripts/koru-autoloop.sh
- Update uv.lock

## Supplemental historical notes for 0.1.10 (2026-05-11, part 12)

### Fixed
- Fix relative-imports issues (ticket-df60c7f0)
- Fix string-concat issues (ticket-4db6394c)
- Fix unused-imports issues (ticket-a4a995e4)
- Fix magic-numbers issues (ticket-e4000400)
- Fix ai-boilerplate issues (ticket-00ecf056)
- Fix magic-numbers issues (ticket-4979d10a)
- Fix unused-imports issues (ticket-3705da7f)
- Fix string-concat issues (ticket-96ddfeb6)
- Fix unused-imports issues (ticket-0338382e)
- Fix magic-numbers issues (ticket-43342122)
- Fix llm-generated-code issues (ticket-c7cbd75b)
- Fix relative-imports issues (ticket-8da0d779)
- Fix unused-imports issues (ticket-e20874cd)
- Fix relative-imports issues (ticket-36924c04)
- Fix unused-imports issues (ticket-9d4026f3)
- Fix relative-imports issues (ticket-cad96eb7)
- Fix string-concat issues (ticket-608b1621)
- Fix unused-imports issues (ticket-fc801415)
- Fix magic-numbers issues (ticket-49c9c9c5)
- Fix unused-imports issues (ticket-3b3357ce)
- Fix string-concat issues (ticket-8d9ad20b)
- Fix unused-imports issues (ticket-7a764393)
- Fix magic-numbers issues (ticket-093c00aa)
- Fix unused-imports issues (ticket-d47ebcbc)
- Fix relative-imports issues (ticket-7f1158ec)
- Fix unused-imports issues (ticket-eac56b85)
- Fix string-concat issues (ticket-fb0360b5)
- Fix unused-imports issues (ticket-e6f909a4)
- Fix relative-imports issues (ticket-3c6aebf4)
- Fix string-concat issues (ticket-ca671eed)
- Fix unused-imports issues (ticket-a7be5c1c)
- Fix relative-imports issues (ticket-6ebc4f95)
- Fix string-concat issues (ticket-c6a19a28)
- Fix unused-imports issues (ticket-79ba281f)
- Fix ai-boilerplate issues (ticket-2f8a1a61)
- Fix string-concat issues (ticket-d14c56ab)
- Fix unused-imports issues (ticket-2c1f1e0f)
- Fix relative-imports issues (ticket-50ba1aa7)
- Fix string-concat issues (ticket-f1e7e2d6)
- Fix unused-imports issues (ticket-eb177141)
- Fix magic-numbers issues (ticket-8d13328a)
- Fix relative-imports issues (ticket-ff2879d8)
- Fix string-concat issues (ticket-7212e0d5)
- Fix unused-imports issues (ticket-676b4c09)
- Fix magic-numbers issues (ticket-2db1406e)
- Fix unused-imports issues (ticket-b9312e6e)
- Fix duplicate-imports issues (ticket-164ccfc7)
- Fix unused-imports issues (ticket-18e9417b)
- Fix ai-boilerplate issues (ticket-8faeb137)
- Fix string-concat issues (ticket-e11f3ca1)
- Fix unused-imports issues (ticket-c53e0bb6)
- Fix relative-imports issues (ticket-42f3229a)
- Fix string-concat issues (ticket-ca610d9b)
- Fix unused-imports issues (ticket-ff4a380a)
- Fix unused-imports issues (ticket-174985ce)
- Fix magic-numbers issues (ticket-1fb15901)
- Fix string-concat issues (ticket-7b5daa64)
- Fix unused-imports issues (ticket-2043d52d)
- Fix relative-imports issues (ticket-5b0ce565)
- Fix unused-imports issues (ticket-71583a1e)
- Fix magic-numbers issues (ticket-90f432d9)
- Fix relative-imports issues (ticket-434675f8)
- Fix string-concat issues (ticket-821fb723)
- Fix unused-imports issues (ticket-c141f52a)
- Fix duplicate-imports issues (ticket-46c07111)
- Fix string-concat issues (ticket-04318be7)
- Fix unused-imports issues (ticket-cbcfbd1e)
- Fix magic-numbers issues (ticket-ad2e997e)
- Fix relative-imports issues (ticket-1abcf896)
- Fix string-concat issues (ticket-cd3c6a54)
- Fix unused-imports issues (ticket-5dd5179a)
- Fix magic-numbers issues (ticket-072eeb06)
- Fix unused-imports issues (ticket-c4d3680e)
- Fix relative-imports issues (ticket-33785319)
- Fix string-concat issues (ticket-f1f786ff)
- Fix unused-imports issues (ticket-c4d9199a)
- Fix magic-numbers issues (ticket-88e20104)
- Fix unused-imports issues (ticket-1c4d6d92)
- Fix relative-imports issues (ticket-6f83ea0c)
- Fix unused-imports issues (ticket-e177bc99)
- Fix magic-numbers issues (ticket-690814b1)
- Fix string-concat issues (ticket-16057a27)
- Fix unused-imports issues (ticket-2e9ca6b2)
- Fix magic-numbers issues (ticket-11ae8d32)
- Fix unused-imports issues (ticket-bd7736ee)
- Fix smart-return-type issues (ticket-a572c882)
- Fix string-concat issues (ticket-82292562)
- Fix unused-imports issues (ticket-9e5b9187)
- Fix unused-imports issues (ticket-11348133)
- Fix llm-hallucinations issues (ticket-b656f940)
- Fix smart-return-type issues (ticket-b8bffb20)
- Fix string-concat issues (ticket-29475b85)
- Fix unused-imports issues (ticket-fe372ae0)
- Fix unused-imports issues (ticket-eab5287c)
- Fix llm-hallucinations issues (ticket-c12f1cde)
- Fix smart-return-type issues (ticket-247474b0)
- Fix string-concat issues (ticket-0fdbde7e)
- Fix unused-imports issues (ticket-513c873c)
- Fix llm-hallucinations issues (ticket-bc05499e)
- Fix unused-imports issues (ticket-f56c986e)

## Historical development notes before 0.1.219

### Added — Autopilot: drive an IDE's LLM chat from the terminal

- **New subsystem `koru.autopilot`** — `src/koru/autopilot/{protocol,
  injector, ide, daemon, client, cli_command}.py`. Brokers between IDE
  plugins and CLI clients over a local unix socket
  (`$XDG_RUNTIME_DIR/koru-autopilot.sock`, mode `0600`,
  `SO_PEERCRED`-enforced same-UID). Wire protocol is NDJSON with a 1
  MiB per-line cap and a fixed type whitelist (see
  [`docs/autopilot-design.md`](docs/autopilot-design.md)).
- **New CLI verb `koru autopilot`** with sub-actions `daemon`, `drive`,
  `status`, `shutdown`, `ide-list`, `doctor`. Wired in
  `src/koru/cli.py` alongside the existing `task`, `agent`, `serve`,
  `scan`, `gate`, `queue`, `gc` subcommand routes.
- **Auto-handoff** — when an IDE-side plugin emits `session.ended`,
  the daemon builds the canonical koru brief
  (`koru.context.build_context` + `render_markdown_handoff`) and
  injects it back into the chat as `chat.send`. Anti-loop cooldown
  via `--handoff-cooldown` (default 2 s); fully opt-outable with
  `--no-handoff`. Real-world smoke shipped a 5388-char brief in
  one round trip.
- **Three injection backends** (auto-picked by session type): plugin
  socket → `xdotool` (X11) → `wtype` / `ydotool` (Wayland). Per-IDE
  submit keymap (`Return` for VS Code family, `Ctrl+Return` for
  JetBrains).
- **IDE process scan** (`src/koru/autopilot/ide.py`) recognises
  Windsurf, VS Code / VSCodium / code-oss, Cursor, JetBrains IDEs
  (idea / pycharm / webstorm / phpstorm / goland / clion / rubymine),
  and Zed via `/proc/<pid>/comm` + `cmdline` matching.
- **VS Code / Windsurf / Cursor extension scaffolding**
  (`plugins/koru-autopilot-vscode/`, TypeScript): connects to the
  daemon, status bar indicator, paste-and-submit injection, auto-
  reconnect.
- **JetBrains plugin stub** (`plugins/koru-autopilot-jetbrains/`) —
  Phase 3 placeholder. JetBrains users currently get keyboard-sim.
- **Documentation:** new
  [`docs/autopilot-quickstart.md`](docs/autopilot-quickstart.md),
  [`docs/autopilot-design.md`](docs/autopilot-design.md), and
  [`docs/autopilot-roadmap.md`](docs/autopilot-roadmap.md); README
  section "Autopilot — drive your IDE from the terminal" added under
  the no-args brief description.
- **Tests:** 53 new in `tests/test_autopilot_{protocol,injector,ide,
  daemon,cli}.py` (protocol round-trip, backend selection per
  session type, IDE process scan, in-thread daemon round-trip,
  plugin-forward path, handoff happy path / disabled / cooldown,
  CLI smoke). Full suite: **343 passed, 0 regressions**.

### Changed — Autopilot refactor pass 1

- **R14 / TS compile fix** (`plugins/koru-autopilot-vscode/src/extension.ts`)
  — `Thenable<T>` has no `.catch`, which broke `npm run compile`.
  New `runCommand()` helper wraps each `vscode.commands.executeCommand`
  call in `Promise.resolve(...)` + `try/catch`, returns a `boolean`,
  and logs failures.
- **R10 / reconnect jitter** — the VS Code extension's reconnect timer
  now uses `3000 ± 500 ms` instead of a fixed 3 s, so when the daemon
  restarts with N IDE windows open they no longer dog-pile in the same
  window.
- **R8 (partial) / clipboard restore** — `injectChat` now snapshots
  the clipboard *before* the `try` block and restores it in a `finally`,
  so a thrown paste/submit no longer strands our payload in the
  user's clipboard. The long-term plan (switch to
  `vscode.chat.sendMessage` once it stabilises) is still open.
- **R1 / handler-dispatch indirection** — the module-level
  `_HANDLERS` dict and the seven `_h_*` thin wrappers are gone.
  `AutopilotDaemon._build_handler_table()` now builds a per-instance
  `{type → bound method}` dispatch table; `_dispatch` calls the bound
  method directly.
- **R9 / `_handle_drive` split** — the plugin-path and
  keyboard-simulation branches now live in dedicated
  `_drive_via_plugin` / `_drive_via_keyboard` methods, each testable
  in isolation.
- **R2 / test plumbing** — extracted `_DaemonHarness` context manager,
  `_LineReader` (stateful NDJSON parser), `_connect_plugin()` and
  `_assert_no_more_data()` helpers in
  `tests/test_autopilot_daemon.py`. Every socket-level test now uses
  the helpers; future tests will need ~5 lines instead of ~20.

Full suite still **343 passed, 0 regressions** after these changes.
Real-world smoke (`koru autopilot daemon` + scripted plugin) still
delivers the 5388-char brief in one round trip.

### Changed — Autopilot refactor pass 2

- **R12 / protocol schema cap** — new `_FIELD_SCHEMA` whitelist in
  `src/koru/autopilot/protocol.py`. `decode()` now silently drops
  unknown fields per message type, e.g. a plugin sending
  `{"type":"hello","ide":"vscode","version":"…","pid":1,"__proto__":"evil"}`
  no longer propagates `__proto__` into `Message.data`. Strict types:
  `hello`, `chat.send`, `drive`, `session.{started,ended}`, `ping`,
  `shutdown`, `status`. Pass-through (informational): `ack`, `error`.
- **R4 / lazy-import memoisation** — `_default_handoff` no longer
  re-imports `koru.context` on every `session.ended`. The new
  `_load_context_module()` is `functools.lru_cache(maxsize=1)`.
- **R5 / IDE detection cache** — `ide.detect_running_ides_cached(ttl=2.0)`
  + `clear_detect_cache()`. The daemon now binds the cached entry-point
  via `from .ide import detect_running_ides_cached as detect_running_ides`,
  so a tight loop of `drive` / `status` calls doesn't rescan `/proc`.
- **R3 / fail loud on multi-modifier wtype combos** —
  `Injector._press_wtype` now raises `InjectorError` when a submit key
  has more than one modifier (e.g. `ctrl+shift+Return`), preventing
  silent misbehaviour from the previous naive press/release ordering.

**Tests added (11):** 6× protocol field whitelist (strict drop, ack
pass-through, error pass-through, drive valid, ping zero-field, fixed
schema), 2× wtype modifier guard (rejects multi, accepts single), 3×
IDE detection cache (within-TTL, ttl=0 refresh, clear forces refresh).

Full suite: **354 passed, 0 regressions.** Real-world smoke now also
confirms protocol cap (plugin `hello` with `__proto__:"evil"` produces
clean ack with no propagation).

### Added — Autopilot user config (R7, refactor pass 3)

- **New module** `src/koru/autopilot/config.py` reads
  `$XDG_CONFIG_HOME/koru/autopilot.toml` (defaults to
  `~/.config/koru/autopilot.toml`). Provides `AutopilotConfig`,
  `load_config()`, process-cached `cached_config()`, and
  `clear_config_cache()`.
- **`[submit_keys]` section** lets the operator override the submit
  shortcut per IDE without patching code, e.g.:
  ```toml
  [submit_keys]
  windsurf  = "Return"
  jetbrains = "ctrl+Return"
  fleet     = "alt+Return"   # teach autopilot a new IDE id
  ```
- `injector._submit_key_for(ide)` is the single resolution point —
  consults the config, falls back to built-in defaults defined in
  `config._BUILTIN_SUBMIT_KEYS`. The previous module-level
  `_SUBMIT_KEY` dict in `injector.py` is gone; adding a new editor no
  longer requires a code edit.
- Loader is fail-safe by design: missing file → defaults silently;
  malformed TOML → defaults + one stderr warning (autopilot never
  crashes because of a bad config); non-string values inside
  `[submit_keys]` are ignored individually.
- **Quickstart docs** updated with a "Configuration" section showing
  the TOML schema and override rules
  ([`docs/autopilot-quickstart.md`](docs/autopilot-quickstart.md#configuration)).

**Tests added (11):** missing file → defaults, user keys override,
malformed TOML survives with stderr warning, non-string values
ignored, unrelated sections accepted, `submit_key_for` fallback chain
(3 cases), `XDG_CONFIG_HOME` honoured, `HOME` fallback, `cached_config`
memoisation + cache invalidation.

Full suite: **365 passed, 0 regressions.** Real-world smoke confirms
`XDG_CONFIG_HOME` override loads correctly: `windsurf → ctrl+Return`
(overridden), `jetbrains → ctrl+Return` (default kept), `custom_ide →
alt+Return` (new IDE accepted), `unknown_ide → Return` (fallback).

### Changed — Autopilot refactor pass 4 + Phase 2.1 (VSIX packaging)

- **R6 / CLI dispatch table** — the eight-branch `if/elif` ladder in
  `koru.cli.main` for subcommand routing (`task`, `agent`, `serve`,
  `scan`, `gate`, `queue`, `gc`, `autopilot`) is replaced with a
  single `_SUBCOMMANDS: dict[str, Callable[[list[str]], int]]`.
  Adding a new subcommand is now one line.
- **`TestSubcommandDispatch`** (5 tests + 8 subtests) — table-completeness,
  per-subcommand routing, fall-through to argparse, bare invocation
  doesn't trigger any handler.

#### Added — Phase 2.1: VS Code extension packaging

- **`npm run package`** — produces an installable `.vsix`
  (`koru-autopilot-0.1.0.vsix`, 12.8 KB) via `@vscode/vsce`.
  `vscode:prepublish` runs `npm run compile` automatically.
- **Package metadata** — `repository`, `bugs`, `homepage`, `keywords`.
- **`.vscodeignore`** trims the VSIX to the minimum runtime payload.
- **`LICENSE`** copied from repo root.
- **`plugins/koru-autopilot-vscode/CHANGELOG.md`** added.
- **README** rewritten with VSIX install recipe for Windsurf / VS Code / Cursor.

Verified end-to-end:
```
$ npm run package
   Packaged: koru-autopilot-0.1.0.vsix (8 files, 12.79 KB)
$ windsurf --install-extension koru-autopilot-0.1.0.vsix
   Extension 'koru-autopilot-0.1.0.vsix' was successfully installed.
$ windsurf --list-extensions | grep koru
   semcod.koru-autopilot-vscode
```

Full suite: **370 passed, 0 regressions** (365 → 370).

### Added — Phase 2 wave 2: handoff + audit log + tail (P2.5, P2.7, P2.8)

- **`koru autopilot handoff`** (P2.5) — one-shot "build the koru brief
  for `--project` and type it into the IDE chat". Internally lazy-imports
  `koru.context.build_context` + `render_markdown_handoff`, then calls
  `AutopilotClient.drive`. Flags: `--project`, `--ide`, `--no-submit`,
  `--dry-run`. Returns a JSON summary (`{ok, chars, ide, submit, backend}`).
- **Persistent audit log** (P2.7) — new module
  `src/koru/autopilot/audit.py` ships `AuditLog`, `default_log_path()`,
  rotation constants. Every meaningful event is appended as one
  NDJSON line to `$XDG_STATE_HOME/koru/autopilot.log` (defaults to
  `~/.local/state/koru/autopilot.log`). Rotation at 10 MiB × 5 backups
  via `logging.handlers.RotatingFileHandler`. Permissions locked down
  to `0600` on the file and `0700` on the directory.
- **Events recorded:** `daemon_started`, `daemon_stopped`,
  `plugin_connected`, `drive` (with `ide`/`backend`/`chars`/`submit`/`ok`,
  plus `error` on failure), `handoff` (with `chat`/`reason`/`chars`),
  `shutdown`.
- **`koru autopilot tail`** (P2.8) — pretty-prints the last N audit
  entries. Flags: `-n/--lines` (default 20), `--log` (override path),
  `--format {text,json}`. Text rendering surfaces `ide`, `backend`,
  `chars`, `submit`, `ok`, `chat`, `reason`. JSON dumps the full
  parsed array. Gracefully skips malformed lines.
- **Daemon CLI wiring** — `koru autopilot daemon` now constructs an
  `AuditLog(enabled=True)` by default and prints the log path on
  startup so the operator knows where to look.

**Tests added (18):**
- 10× `tests/test_autopilot_audit.py` — NDJSON shape, `None`-drop,
  file/dir permissions, `XDG_STATE_HOME` honoured, ordering, rotation,
  `enabled=False` no-op, unwritable directory silently disables.
- 8× `tests/test_autopilot_cli.py` — `handoff --dry-run`, daemon-not-running
  guard, happy-path drive forwarding; `tail` text + JSON + `-n` limit +
  missing log + malformed lines.

**Real-world smoke (maintainer's machine):**
```
$ koru autopilot daemon --project ~/github/semcod/koru
   koru autopilot daemon: audit log at /home/tom/.local/state/koru/autopilot.log
   koru autopilot daemon: handoff enabled for project=...
$ koru autopilot handoff --dry-run
   # koru handoff — /home/tom/github/semcod/koru
   ...
$ koru autopilot tail -n 10
   2026-05-11T16:35:55Z  daemon_started  socket=/tmp/...  handoff=True
   2026-05-11T16:36:05Z  drive  ide=windsurf  backend=keyboard  chars=5388  ok=False
```

Full suite: **388 passed, 0 regressions** (370 → 388).

### Added — Phase 2 wave 3: systemd user unit + peercred regression (P2.6, R11)

- **P2.6 / daemon persistence** — shipped
  `systemd/koru-autopilot.service` for `systemd --user` installs:
  `ExecStart=... koru autopilot daemon --idempotent --no-handoff`,
  `Restart=on-failure`, journald wiring, and tightened service sandboxing
  (`NoNewPrivileges`, `ProtectSystem`, `ProtectHome`, `ReadWritePaths`).
- **New CLI action `koru autopilot install-unit`** — writes the user unit
  to `$XDG_CONFIG_HOME/systemd/user/koru-autopilot.service` (or
  `~/.config/systemd/user/` fallback) with flags:
  - `--print` (render only)
  - `--dest <path>` (custom output)
  - `--force` (overwrite existing file)
- **ExecStart path resolution hardened** — the installer now resolves the
  `koru` binary in this order: `PATH` (`shutil.which`), sibling of
  `sys.executable` (virtualenv-friendly), then `sys.prefix/bin/koru`,
  with `%h/.local/bin/koru` as the final fallback.
- **R11 / security regression test** — added a daemon test that
  monkeypatches `_peer_uid` to a foreign UID and asserts the connection
  is closed before any client registration (`SO_PEERCRED` same-UID gate).
- **Docs refreshed:**
  [`docs/autopilot-quickstart.md`](docs/autopilot-quickstart.md) now
  recommends `install-unit` + `systemctl --user` flow; roadmap marks
  **P2.6 ✅** and **R11 ✅**.

**Tests added (5):** 4× `tests/test_autopilot_cli.py`
(`install-unit` print/write/overwrite guard + resolver fallback),
1× `tests/test_autopilot_daemon.py` (`SO_PEERCRED` rejection regression).

Full suite: **393 passed, 8 subtests passed** (388 → 393).

### Changed — Autopilot refactor pass 6: focused-window arbitration (R13)

- **Focused IDE detection (X11)** in `src/koru/autopilot/ide.py`:
  - `_active_window_pid_x11()` probes `xdotool getactivewindow getwindowpid`
    with strict fallbacks (`DISPLAY` missing, xdotool absent, timeout,
    non-numeric output → `None`).
  - `detect_focused_ide_id()` maps active-window PID to autopilot IDE id
    via existing process-signature matching.
  - `focused_ide()` helper resolves focused item from an already detected
    IDE list.
- **Target arbitration update:** `pick_target()` now selects in order:
  1) explicit `--ide` preference, 2) focused IDE (when detectable),
  3) legacy signature-order fallback.
- **CLI visibility** in `src/koru/autopilot/cli_command.py`:
  - `koru autopilot ide-list` marks focused entry with `[focused]`.
  - `koru autopilot doctor --format json` now includes
    `"focused_ide": <id|null>`.
  - text doctor output marks focused IDE in the list.

**Tests added (6):**
- 5× `tests/test_autopilot_ide.py` (focused id detection, helper mapping,
  arbitration precedence).
- 1× `tests/test_autopilot_cli.py` (+ JSON assertion extended) for
  `[focused]` rendering and `focused_ide` field.

Full suite: **399 passed, 8 subtests passed** (393 → 399).

### Added — On-change gates triad (wup + regix + testql)

- **New brief section "On-change gates"** — `render_markdown_handoff()`
  now emits a dedicated table whenever a project has any of the three
  on-change gate packages configured. Detection markers (in
  `agents.detect_project_environment()`):
  - `wup_yaml`         → `wup.yaml` at project root
  - `regix_yaml`       → `regix.yaml` at project root
  - `testql_scenarios` → `testql-testing/scenarios/` or `testql-scenarios/`
  Section lists each gate, whether it's configured, its role, and the
  exact command to invoke it. Skipped silently when none are present
  (no noise for non-adopting projects).
- **New template** `templates/wup.yaml.template` — base file watcher
  config with debounce, gitignore-aware excludes, 2-layer test strategy
  (quick: ≤3 testql endpoints; full: only on quick-fail), and CPU
  throttling. Placeholder `__PROJECT__` substituted by the install task.
- **New install tasks**:
  - `task template:install:wup PROJECT=<name>` — copies wup.yaml
    template, substitutes `__PROJECT__`, prints next-steps (map-deps,
    testql-endpoints, watch).
  - `task template:install:on-change-gates PROJECT=<name>` — composite:
    wup.yaml + regix.yaml + reminder for testql scenarios.
- **New workflow doc** `workflows/on-change-gates.md` — full description
  of the wup→testql→regix cycle with ASCII diagram, package
  responsibilities table, bootstrap recipe, and failure-mode escape
  hatches. Documents the rationale: behaviour probe + metric gate +
  blame report = continuous per-save analogue of `quality:gate`.
- **New slash command** `.windsurf/workflows/koru-gate.md` (`/koru-gate`)
  — read-only manual triad invocation: detect → regix gates → testql
  smoke → wup status → aggregate decision. Used by the agent before
  `planfile ticket complete`.

### Added — Onboarding & diagnostics (Phase 5)
- `koru --init [--from <yaml>] [--force]` — one-command project bootstrap.
  Creates `.planfile/{config.yaml, sprints/current.yaml}`,
  `.planfile/.koru/policy.yaml` (commented stub with safe defaults), and
  appends `.planfile/.koru/` to `.gitignore` (idempotent). Without
  `--from`, generates a 2-ticket starter scaffold (`STARTER-001` shell,
  `STARTER-002` human). Policy stub is never overwritten on `--force`.
- `koru` (no args) — bare invocation now emits the markdown LLM brief
  (`--context --format markdown`). If the project is uninitialised, the
  brief leads with **⚠ Setup required** and the exact `koru --init`
  command. Self-service commands swap to init-only vocabulary until
  the project is bootstrapped.
- `koru --doctor [--format json|text]` — read-only project diagnostics.
  Probes 8 checks: `git_repo`, `planfile_binary`, `planfile_config`,
  `planfile_sprints`, `runtime_dir`, `policy_yaml`, `gitignore`,
  `ci_command`. Exit 1 on failure, 0 on warnings-only. Human-readable
  text by default; `--format json` for machine consumption.
- Pre-flight check in `build_context`: planfile subprocess is skipped
  when the project is uninitialised (prevents planfile from auto-creating
  a half-state `config.yaml`).

### Added — Queue runner (Phases 3.5 / 3.6 / 4)
- `koru --queue --interactive` — when the next runnable ticket is a
  `human` executor, koru collects the answer on stdin (multi-line,
  Ctrl-D submit, Ctrl-C cancel) and completes the ticket via
  `planfile ticket complete` with the answer recorded in `--note` and
  `--result-json`. No more switching to the planfile CLI to satisfy
  human prompts. (`5a28201`)
- `koru --queue --loop --max-iterations N` — drains the queue
  ticket-by-ticket until idle / human input needed (without
  `--interactive`) / unsupported executor / planfile error / cap hit.
  Failed tickets do **not** halt the loop. Live progress is rendered
  with status glyphs (✓/✗/⏸/•). Composes with `--interactive` to
  drain shell + human tickets in one invocation. (`ca90446`)
- `executor.kind=llm` — Phase 4 of the gateway design is live. LLM
  tickets call any OpenAI-compatible chat-completion endpoint
  (default OpenRouter, falls back to OpenAI via `KORU_LLM_ENDPOINT`),
  capture the assistant's text as `stdout`, and embed `llm_model` +
  `llm_usage` (token counts) in the result-json for cost tracking.
  Supports `inputs.{prompt, llm_model, llm_endpoint, system_prompt,
  llm_max_tokens, llm_temperature, response_schema,
  llm_timeout_seconds}` and forwards `KORU_LLM_HTTP_REFERER` /
  `KORU_LLM_X_TITLE` to OpenRouter. Refuses to call without an API
  key (returns a clear, actionable error). (`8858505`)
- `LlmRunResult`, `QueueLoopResult`, `run_planfile_queue_loop` —
  added to the public `koru` package API.
- `docs/cli-examples.md` — three new sections:
  *Answer human-input tickets interactively*,
  *Drain the queue with --loop*,
  *Auto-answer tickets with an LLM (executor.kind=llm)*,
  each with worked PLF-067-style examples and an env-var matrix.
- 14 new unit tests (3 interactive + 6 loop + 5 LLM) +
  1 fix to `test_unsupported_executor_kind` (now uses `mcp` since
  `llm` is supported). Total: **50/50 unit tests + 6/6 smoke e2e +
  9/9 bootstrap e2e**.

### Added — Earlier today
- `docs/llm-tools/sumd/` — dokumentacja + `install.sh` dla `sumd`/`sumr`
  (LLM refactor snapshots). Siódmy tool w matrix.
- `templates/sumr-refresh.sh.template` — debounced wrapper generujący
  `SUMR.md` tylko gdy stale (≥25 commitów lub ≥7 dni).
- `templates/git-hooks/{post-merge,post-commit,install.sh}.template` —
  portable git hooks: branch-aware post-merge (async bg), lightweight
  post-commit (hint-only), idempotentny installer z marker-based
  uninstall.
- `templates/sumr-weekly.yml.template` — GitHub Actions workflow
  (weekly Monday 04:00 UTC + manual dispatch) z PR-botem
  (`peter-evans/create-pull-request@v7`, branch `automation/sumr-refresh`).
- `workflows/sumr-refresh-loop.md` — 3-layer workflow doc z 9-krokowym
  deployment checklistem dla docelowego repo.
- `docs/llm-tools/redeploy/` — dokumentacja + `install.sh` dla `redeploy`
  (multi-target deployment via markpact specs). Ósmy tool w matrix.
- `templates/redeploy/local/deployment.md.template` — local Docker
  Compose markpact spec (dev) z plugin-based testing (process_control,
  http_check, hardware_diagnostic).
- `templates/redeploy/device/{manifest.yaml,migration.md,diagnose.md}.template`
  — multi-phase SSH device deployment: hardware-init / deploy / diagnose
  / detect / fix-* fazy. Podman Quadlet rootless + Docker Compose.
- `workflows/redeploy-multi-device.md` — 9-krokowy deployment checklist
  + multi-device topologie (single device, multi device same strategy,
  multi strategy jak c2004) + drift loop z `doql adopt`.
- `docs/llm-tools/goal/` — dokumentacja + `install.sh` dla `goal`
  (automated git push + smart conventional commits + release workflow).
  Koru ma już `goal.yaml` (510 linii), brakowało doc.
- `docs/llm-tools/doql/` — dokumentacja + `install.sh` dla `doql`
  (declarative IaC, companion sumd/redeploy). Pokrywa `app.doql.less`,
  `doql adopt`, drift detection, format adapters.
- `docs/llm-tools/costs/` — dokumentacja + `install.sh` dla `costs`
  (zero-config AI cost tracker, badge w README.md per commit).
- `docs/llm-tools/op3/` — dokumentacja + `install.sh` dla `op3`
  (layered infra observation: physical/os/runtime/service/endpoint/
  business). Companion redeploy/doql dla deeper device snapshots.
- `docs/llm-tools/README.md` — sekcja **ORCHESTRATION** w mapie warstw
  (goal/doql/costs), 4 nowe wiersze w tabeli config, install loop +=
  goal, doql, costs, op3.

#### Fala 2 — observability + bootstrap
- `templates/observability/` — kompletny stack monitoring:
  - `docker-compose.observability.yml.template` (10 services: prometheus,
    grafana, loki, alertmanager, blackbox, node-exporter, cadvisor,
    promtail, uptime-kuma, healing-webhook)
  - `prometheus/prometheus.yml.template` + `rules/app-alerts.yml.template`
    z generic alert rules (EndpointDown, HighErrorRate, HighMemoryUsage,
    DuplicationCheck, RegressionDetected)
  - `alertmanager/alertmanager.yml.template` z webhook routing
  - `README.md` — index + manual install
- `templates/.windsurf/` — bootstrap dla Windsurf agent:
  - `rules.md.template` (workflow + tool table + anti-patterns +
    citation format)
  - `mcp_config.example.json.template` (3 MCP servers: planfile, testql, redup)
- `templates/github-workflows/{version-drift,code-quality}.yml.template` —
  GH Actions: SSOT version drift check + ruff/lizard/regix/redup/vallm
  quality gate + pytest job.
- `templates/scripts/check-version-drift.sh.template` — Python helper
  validating VERSION ↔ pyproject.toml/package.json/__init__.py/.env
- `templates/.pre-commit-config.yaml.template` — generic hygiene + ruff
  + version-drift gate + regix advisory + redsl-gate (commented)
- `docs/llm-tools/toonic/` — dokumentacja + `install.sh` dla `toonic`
  (universal TOON format converter, LLM-optimized compact YAML).
- `workflows/observability-bootstrap.md` — 9-krokowy deployment
  checklist + alert healing strategies + customization guide +
  troubleshooting.

#### Fala 3 — specialized tools + runtime templates
- `docs/llm-tools/protogate/` — migration tool dla legacy systems
  (bounded slices), built on SUMD + DOQL + testql + Taskfile.
- `docs/llm-tools/rebuild/` — historical deployment analysis +
  code intelligence (git history walker, dashboard at :7821,
  rebuild restore w healing-webhook).
- `docs/llm-tools/mdflow/` — markdown dependency analyzer (extract
  markpact:ref, generate Mermaid diagrams, validate links).
- `docs/llm-tools/metrun/` — execution intelligence + bottleneck
  detection (turn raw cProfile data w actionable fix suggestions).
- `templates/redeploy/runtime/quadlet/` — Podman Quadlet templates
  (rootless systemd) — companion dla redeploy device deployment.
  Pliki: `app-backend.container`, `app-frontend.container`, `app.network`.
- `templates/python-monorepo/shared-compat/` — compatibility shim
  pattern dla monorepo z `packages/<APP>-shared-py/`. Helper z
  `export_backend_shared_module()` + `export_connect_module()`.
  88% size reduction w shim files (na bazie c2004).

### Changed
- `Taskfile.yml` → `install:tools` obejmuje teraz `sumd`, `code2llm`,
  `doql`, `redeploy`, `goal`, `costs`, `op3`, `toonic` (13 narzędzi total).
- `Taskfile.yml` → 5 nowych `template:install:*` tasków
  (observability, windsurf, ci, precommit + already-existing redeploy/sumr).
- `Taskfile.yml` → 8 nowych `monitor:*` tasków (net, up, up:lite, down,
  status, logs, probe, reload-prometheus).
- `README.md` + `docs/llm-tools/README.md` — toonic dodane do list.
- `Taskfile.yml` → nowe taski: `template:install:sumr`,
  `template:install:redeploy`,
  `quality:sumr:{status,auto,refresh,install-hook,uninstall-hook}`,
  `deploy:{plan,dry,local,device,diagnose,resume,drift}`.
- `README.md` + `docs/llm-tools/README.md` — sumd/sumr i redeploy dodane
  do list narzędzi i matrix konfiguracji.

## [0.1.219] - 2026-05-22

### Docs
- Update README.md

### Test
- Update tests/test_cli.py
- Update tests/test_koruvision_agent.py
- Update tests/test_observation_mesh_e2e.py

### Other
- Update .gitignore
- Update uv.lock

## [0.1.218] - 2026-05-22

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_startup.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_cli.py
- Update tests/test_configurator.py
- Update tests/test_doctor.py
- Update tests/test_ide_router.py
- Update tests/test_serve.py

### Other
- Update .koru/project.json
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update scripts/docker-ide-matrix-entrypoint.sh
- Update uv.lock
- Update wup.yaml

## [0.1.217] - 2026-05-22

### Docs
- Update README.md

### Test
- Update tests/test_cli.py

### Other
- Update scripts/docker-ide-matrix-entrypoint.sh
- Update uv.lock

## [0.1.212] - 2026-05-22

### Docs
- Update CHANGELOG.md
- Update README.md

### Test
- Update tests/test_context.py

### Other
- Update VERSION
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update uv.lock

## [0.1.210] - 2026-05-22

### Docs
- Update README.md

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml

## [0.1.207] - 2026-05-22

### Docs
- Update README.md

## [0.1.205] - 2026-05-22

### Docs
- Update README.md

### Other
- Update VERSION
- Update wup.yaml

## [0.1.202] - 2026-05-22

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.201] - 2026-05-22

### Docs
- Update README.md

### Other
- Update uv.lock
- Update wup.yaml

## [0.1.200] - 2026-05-22

### Docs
- Update README.md

### Other
- Update uv.lock
- Update wup.yaml

## [0.1.199] - 2026-05-22

### Docs
- Update README.md

### Test
- Update tests/test_cli.py
- Update tests/test_git_cli.py

### Other
- Update uv.lock

## [0.1.198] - 2026-05-22

### Docs
- Update README.md

### Test
- Update tests/test_context.py
- Update tests/test_git_attribution.py

### Other
- Update uv.lock

## [0.1.197] - 2026-05-22

### Docs
- Update README.md

### Other
- Update .planfile/sprints/current.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.196] - 2026-05-21

### Docs
- Update README.md

### Test
- Update tests/test_dev_sync.py

### Other
- Update .planfile/sprints/current.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.195] - 2026-05-21

### Docs
- Update README.md

### Test
- Update tests/test_activity_log.py
- Update tests/test_autonomous_runtime.py

### Other
- Update .planfile/sprints/current.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.194] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Other
- Update project/map.toon.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.193] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_dev_sync.py
- Update tests/test_operator_pipeline.py
- Update tests/test_planfile_queue.py

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 10 more files

## [0.1.192] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Test
- Update tests/test_planfile_queue.py

### Other
- Update .planfile/config.yaml
- Update project/logic.pl
- Update project/map.toon.yaml
- Update uv.lock

## [0.1.191] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 10 more files

## [0.1.190] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 9 more files

## [0.1.189] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Other
- Update .planfile/sprints/current.yaml
- Update VERSION
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- ... and 7 more files

## Supplemental historical notes for 0.1.189 (2026-05-21, part 1)

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- ... and 11 more files

## [0.1.188] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 10 more files

## [0.1.187] - 2026-05-21

### Docs
- Update README.md

### Other
- Update .planfile/sprints/current.yaml
- Update uv.lock

## [0.1.186] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_runtime.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_docker_ide_matrix.py
- Update tests/test_drive_orchestrator.py
- Update tests/test_e2e.py
- Update tests/test_operator_pipeline.py
- Update tests/test_scan.py
- Update tests/test_tasks.py

### Other
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update plugins/koru-autopilot-vscode/src/probe-ladder.test.ts
- Update plugins/koru-autopilot-vscode/src/probe-ladder.ts
- Update project/analysis.toon.yaml
- ... and 18 more files

## [0.1.185] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update koru.mp4
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- ... and 11 more files

## [0.1.184] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 10 more files

## [0.1.183] - 2026-05-21

### Docs
- Update README.md

### Other
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-vscode/.planfile/config.yaml
- Update plugins/koru-autopilot-vscode/.planfile/sprints/current.yaml
- Update plugins/koru-autopilot-vscode/src/probe-ladder.ts
- Update uv.lock

## [0.1.182] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Test
- Update tests/docker/ide-matrix.Dockerfile
- Update tests/test_autopilot_daemon.py
- Update tests/test_docker_ide_matrix.py
- Update tests/test_docker_ide_matrix_config.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update project/logic.pl
- Update project/map.toon.yaml
- ... and 2 more files

## [0.1.181] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_startup.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/dispatch-plan.test.ts
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update plugins/koru-autopilot-vscode/src/probe-ladder.test.ts
- ... and 20 more files

## [0.1.180] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_process_detection.py
- Update tests/test_autonomous_startup.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_protocol.py
- Update tests/test_drive_orchestrator.py
- Update tests/test_install_manager.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update project/logic.pl
- Update project/map.toon.yaml
- ... and 1 more files

## [0.1.179] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- ... and 11 more files

## [0.1.178] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update testql-testing/scenarios/realtime-health.testql.toon.yaml
- Update tests/test_install_manager.py
- Update tests/test_wup_taskfile.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update Taskfile.yml
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- ... and 12 more files

## [0.1.177] - 2026-05-21

### Docs
- Update CHANGELOG.md
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update code2llm_output/README.md
- Update code2llm_output/context.md
- Update docs/IDE_PROTOCOL.md
- Update docs/README.md
- Update docs/agent-backends-architecture.md
- ... and 5 more files

### Test
- Update tests/docker/ide-matrix.Dockerfile
- Update tests/test_autonomous.py
- Update tests/test_autonomous_startup.py
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_ide.py
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_docker_ide_matrix.py
- Update tests/test_docker_ide_matrix_config.py
- Update tests/test_ide_router.py
- ... and 4 more files

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update Taskfile.yml
- Update app.doql.less
- Update code2llm_output/analysis.toon.yaml
- Update code2llm_output/evolution.toon.yaml
- Update code2llm_output/map.toon.yaml
- Update code2llm_output/scripts_services/analysis.toon.yaml
- Update code2llm_output/src/analysis.toon.yaml
- Update code2llm_output/src_part2/analysis.toon.yaml
- ... and 28 more files

## [0.1.176] - 2026-05-21

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_plugin_installer.py

### Other
- Update uv.lock

## [0.1.175] - 2026-05-21

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_ide.py
- Update tests/test_autopilot_os_injector.py
- Update tests/test_context.py
- Update tests/test_planfile_queue.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update plugins/koru-autopilot-vscode/src/probe-ladder.ts
- Update uv.lock

## [0.1.174] - 2026-05-21

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_cli.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update uv.lock

## [0.1.173] - 2026-05-21

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_scan.py

### Other
- Update .koru/runtime-context.json
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update uv.lock

## [0.1.172] - 2026-05-21

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.171] - 2026-05-21

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_cli.py

### Other
- Update uv.lock

## [0.1.170] - 2026-05-21

### Docs
- Update CHANGELOG.md
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/IDE_PROTOCOL.md
- Update docs/autopilot-quickstart.md
- Update docs/autopilot-roadmap.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_drive_orchestrator.py
- Update tests/test_queue_cli_helpers.py

### Other
- Update app.doql.less
- Update planfile.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 9 more files

## [0.1.169] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/README.md
- Update docs/autopilot-design.md
- Update docs/autopilot-roadmap.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_doctor.py

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 8 more files

## [0.1.168] - 2026-05-21

### Docs
- Update CHANGELOG.md
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/IDE_PROTOCOL.md
- Update docs/autodiagnostics-auto-repair.md
- Update docs/autonomy-ide-cursor.md
- Update docs/autopilot-quickstart.md
- Update docs/local-service.md
- ... and 3 more files

### Test
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_drive_orchestrator.py
- Update tests/test_install_manager.py
- Update tests/test_local_service.py
- Update tests/test_planfile_queue.py
- Update tests/test_queue_cli_helpers.py

### Other
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update planfile.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- ... and 10 more files

## [0.1.167] - 2026-05-21

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_install_manager.py

### Other
- Update uv.lock

## [0.1.166] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/context.md

### Test
- Update tests/test_autopilot_daemon.py
- Update tests/test_dashboard_topology_post.py
- Update tests/test_drive_orchestrator.py
- Update tests/test_plugin_router.py
- Update tests/test_runtime_insights.py
- Update tests/test_scan.py

### Other
- Update app.doql.less
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update plugins/koru-autopilot-vscode/src/probe-ladder.test.ts
- Update plugins/koru-autopilot-vscode/src/probe-ladder.ts
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- ... and 10 more files

## [0.1.165] - 2026-05-21

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_startup.py
- Update tests/test_operator_pipeline.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- ... and 10 more files

## [0.1.164] - 2026-05-21

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_startup.py

### Other
- Update uv.lock

## [0.1.163] - 2026-05-21

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_daemon.py

### Other
- Update .planfile/sprints/current.yaml
- Update uv.lock

## [0.1.162] - 2026-05-21

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_startup.py
- Update tests/test_autopilot_cli.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update uv.lock

## [0.1.161] - 2026-05-20

### Docs
- Update CHANGELOG.md
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autopilot_cli.py

### Other
- Update app.doql.less
- Update planfile.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 9 more files

## [0.1.160] - 2026-05-20

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/IDE_PROTOCOL.md
- Update docs/specs/kide-002-koruide-api-v1.md

### Test
- Update tests/test_autonomous_startup.py
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_daemon.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update uv.lock

## [0.1.159] - 2026-05-20

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_injector.py

### Other
- Update uv.lock

## [0.1.158] - 2026-05-20

### Docs
- Update README.md
- Update docs/IDE_PROTOCOL.md

### Test
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_socket_path.py
- Update tests/test_docs_ide_control_surfaces.py

### Other
- Update prefact.yaml
- Update uv.lock

## [0.1.157] - 2026-05-20

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/IDE_PROTOCOL.md
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_docs_ide_control_surfaces.py
- Update tests/test_pyproject_metadata.py

### Other
- Update prefact.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 9 more files

## Supplemental historical notes for 0.1.156 (2026-05-19, part 1)

### Docs
- Update README.md

### Other
- Update scripts/koru-autoloop.sh
- Update src/koru/scripts/koru-autoloop.sh
- Update uv.lock

## [0.1.155] - 2026-05-19

### Docs
- Update README.md

### Test
- Update tests/test_autonomy_env.py

### Other
- Update scripts/koru-autoloop.sh
- Update src/koru/scripts/koru-autoloop.sh
- Update uv.lock

## [0.1.154] - 2026-05-19

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.153] - 2026-05-19

### Docs
- Update README.md

### Test
- Update tests/test_autoloop_cli.py
- Update tests/test_autonomy_env.py
- Update tests/test_cli.py

### Other
- Update scripts/koru-autoloop.sh
- Update src/koru/scripts/koru-autoloop.sh
- Update uv.lock

## [0.1.152] - 2026-05-19

### Docs
- Update README.md

### Test
- Update tests/test_cli.py
- Update tests/test_dev_sync.py

### Other
- Update .redup/cache/hash_cache.db
- Update uv.lock

## [0.1.151] - 2026-05-19

### Docs
- Update README.md

### Test
- Update tests/test_mcp_server.py
- Update tests/test_redup_integration.py

### Other
- Update .redup/cache/hash_cache.db
- Update Taskfile.yml
- Update scripts/koru-autoloop.sh
- Update scripts/koru-semcod-gates.sh
- Update uv.lock

## [0.1.150] - 2026-05-19

### Test
- Update tests/test_autonomous_diagnostics.py
- Update tests/test_redup_integration.py

### Other
- Update uv.lock

## [0.1.149] - 2026-05-19

### Docs
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 6 more files

## [0.1.148] - 2026-05-19

### Docs
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update app.doql.less
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 9 more files

## [0.1.147] - 2026-05-19

### Docs
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 9 more files

## [0.1.146] - 2026-05-19

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 8 more files

## [0.1.145] - 2026-05-19

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/context.md

### Test
- Update tests/test_activity_log.py
- Update tests/test_agent_cli.py
- Update tests/test_agents.py
- Update tests/test_autonomous.py
- Update tests/test_autonomous_diagnostics.py
- Update tests/test_autonomous_startup.py
- Update tests/test_autonomy_config.py
- Update tests/test_autonomy_environment.py
- Update tests/test_autonomy_prompts.py
- Update tests/test_autopilot_audit.py
- ... and 36 more files

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- ... and 3 more files

## [0.1.144] - 2026-05-19

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autopilot_audit.py
- Update tests/test_planfile_queue.py

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 7 more files

## [0.1.143] - 2026-05-19

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/context.md

### Test
- Update tests/test_autopilot_ide.py
- Update tests/test_e2e.py
- Update tests/test_gc.py
- Update tests/test_queue_clean.py

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/map.toon.yaml
- ... and 1 more files

## [0.1.142] - 2026-05-19

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 5 more files

## [0.1.141] - 2026-05-19

### Docs
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/context.md

### Test
- Update tests/test_operator_pipeline.py

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/index.html
- Update project/map.toon.yaml
- ... and 1 more files

## [0.1.140] - 2026-05-19

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- ... and 7 more files

## [0.1.139] - 2026-05-19

### Docs
- Update README.md
- Update project/context.md

### Test
- Update tests/test_agent_cli.py
- Update tests/test_agents.py
- Update tests/test_autonomous_diagnostics.py
- Update tests/test_autopilot_host_setup.py
- Update tests/test_autopilot_ide.py
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_bootstrap.py
- Update tests/test_cli.py
- Update tests/test_context.py
- Update tests/test_doctor.py
- ... and 16 more files

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/flow.png
- Update project/map.toon.yaml
- ... and 2 more files

## [0.1.138] - 2026-05-19

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.137] - 2026-05-19

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update app.doql.less
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 9 more files

## [0.1.136] - 2026-05-19

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md

### Test
- Update tests/test_autopilot_ide.py

### Other
- Update app.doql.less
- Update project/map.toon.yaml
- Update uv.lock

## [0.1.135] - 2026-05-19

### Docs
- Update README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- ... and 6 more files

## [0.1.134] - 2026-05-19

### Docs
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 8 more files

## [0.1.133] - 2026-05-19

### Docs
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous_diagnostics.py

### Other
- Update Taskfile.yml
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 9 more files

## [0.1.132] - 2026-05-19

### Docs
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update code2llm_output/README.md
- Update code2llm_output/context.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous_diagnostics.py
- Update tests/test_autonomous_parser_detection.py
- Update tests/test_dashboard_topology_post.py
- Update tests/test_gc_cli_helpers.py
- Update tests/test_koruapi.py
- Update tests/test_mcp_server.py
- Update tests/test_queue_cli_helpers.py
- Update tests/test_scan.py
- Update tests/test_topology_cli.py

### Other
- Update .redup/cache/hash_cache.db
- Update Taskfile.yml
- Update app.doql.less
- Update code2llm_output/analysis.toon.yaml
- Update code2llm_output/evolution.toon.yaml
- Update code2llm_output/map.toon.yaml
- Update code2llm_output/src_scripts_services/analysis.toon.yaml
- Update project/analysis.toon.yaml
- Update project/batch_1/analysis.toon.yaml
- Update project/calls.mmd
- ... and 16 more files

## [0.1.131] - 2026-05-19

### Docs
- Update CHANGELOG.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_operator_pipeline.py

### Other
- Update app.doql.less
- Update planfile.yaml
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- ... and 9 more files

## [0.1.130] - 2026-05-19

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomy_prompts.py
- Update tests/test_autopilot_daemon.py

### Other
- Update uv.lock

## [0.1.129] - 2026-05-18

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py

### Other
- Update uv.lock

## [0.1.128] - 2026-05-18

### Docs
- Update README.md

### Test
- Update tests/test_scan.py

### Other
- Update uv.lock

## [0.1.127] - 2026-05-18

### Docs
- Update README.md

### Test
- Update tests/test_planfile_queue.py
- Update tests/test_scan.py

### Other
- Update uv.lock

## [0.1.126] - 2026-05-18

### Docs
- Update README.md

### Test
- Update tests/test_operator_pipeline.py
- Update tests/test_wup_taskfile.py

### Other
- Update .gitignore
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update Taskfile.yml
- Update uv.lock

## [0.1.125] - 2026-05-18

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.124] - 2026-05-18

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/autonomy-ide-cursor.md
- Update docs/autopilot-quickstart.md
- Update docs/korudsl-koruapi.md
- Update docs/post-run-verify.md
- Update plugins/koru-autopilot-vscode/CHANGELOG.md
- Update plugins/koru-autopilot-vscode/README.md
- ... and 2 more files

### Test
- Update tests/test_activity_log.py
- Update tests/test_autonomous.py
- Update tests/test_autonomous_startup.py
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_ide.py
- Update tests/test_autopilot_os_injector.py
- Update tests/test_autopilot_plugin_installer.py
- Update tests/test_cli.py
- Update tests/test_ide_work.py
- ... and 5 more files

### Other
- Update .gitignore
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update Taskfile.yml
- Update app.doql.less
- Update koru.yaml
- Update plugins/koru-autopilot-vscode/.gitignore
- Update plugins/koru-autopilot-vscode/.planfile/config.yaml
- Update plugins/koru-autopilot-vscode/.planfile/sprints/current.yaml
- Update plugins/koru-autopilot-vscode/koru.yaml
- ... and 29 more files

## [0.1.123] - 2026-05-17

### Other
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update uv.lock

## [0.1.122] - 2026-05-17

### Docs
- Update CHANGELOG.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_koruide_bridges.py

### Other
- Update .code2llm_cache/agent_backend_runtime_1779019420499000000_5560.pkl
- Update .code2llm_cache/audit_1779028565099000000_4907.pkl
- Update .code2llm_cache/audit_1779028593707000000_207.pkl
- Update .code2llm_cache/autonomous_1779029552973000000_66358.pkl
- Update .code2llm_cache/autonomous_startup_1779028512013606777_6347.pkl
- Update .code2llm_cache/cli_command_1779028599014000000_39861.pkl
- Update .code2llm_cache/client_1779019143082000000_261.pkl
- Update .code2llm_cache/daemon_1779027721508000000_398.pkl
- Update .code2llm_cache/daemon_1779028596470000000_24874.pkl
- Update .code2llm_cache/host_setup_1779029407578000000_6895.pkl
- ... and 30 more files

## [0.1.121] - 2026-05-17

### Docs
- Update README.md

### Test
- Update tests/test_koruide_bridges.py

### Other
- Update uv.lock

## [0.1.120] - 2026-05-17

### Docs
- Update README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_startup.py

### Other
- Update uv.lock

## [0.1.119] - 2026-05-17

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.118] - 2026-05-17

### Test
- Update tests/test_autopilot_daemon.py
- Update tests/test_koruide_bridges.py

### Other
- Update uv.lock

## [0.1.117] - 2026-05-17

### Docs
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md

### Test
- Update tests/test_ide_runtime.py
- Update tests/test_koruide_bridges.py

### Other
- Update app.doql.less
- Update project/calls.png
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/flow.png
- Update project/index.html
- Update project/map.toon.yaml
- Update project/project.toon.yaml
- Update project/prompt.txt
- Update uv.lock

## [0.1.116] - 2026-05-17

### Docs
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/adr/adr-kide-001-koru-vs-koruide-boundary.md
- Update docs/specs/kide-002-koruide-api-v1.md
- Update docs/specs/kide-003-koruide-api-v2.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_ide_client.py
- Update tests/test_ide_client_contract.py
- Update tests/test_ide_runtime.py
- Update tests/test_koruide_client.py
- Update tests/test_mcp_provision.py

### Other
- Update .code2llm_cache/Taskfile_1778838435307206648_31557.pkl
- Update .code2llm_cache/__init___1778944016390000000_256.pkl
- Update .code2llm_cache/agent_backend_runtime_1778943674736000000_5563.pkl
- Update .code2llm_cache/autonomous_1778843854309127812_66635.pkl
- Update .code2llm_cache/autonomous_1778944378166000000_66652.pkl
- Update .code2llm_cache/autonomous_wup_1778943284946034076_8255.pkl
- Update .code2llm_cache/client_1778944305723000000_4100.pkl
- Update .code2llm_cache/daemon_1778944369628000000_277.pkl
- Update .code2llm_cache/dispatch-plan.test_1778844015739898870_3668.pkl
- Update .code2llm_cache/extension_1778839116373289210_17311.pkl
- ... and 29 more files

## [0.1.115] - 2026-05-15

### Docs
- Update README.md

## [0.1.114] - 2026-05-15

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/cli-examples.md
- Update docs/llm-tools/README.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_semcod_tools.py

### Other
- Update Taskfile.yml
- Update app.doql.less
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update project/duplication.toon.yaml
- Update project/map.toon.yaml
- Update scripts/koru-semcod-gates.sh
- ... and 1 more files

## [0.1.113] - 2026-05-15

### Docs
- Update README.md
- Update docs/llm-tools/README.md
- Update docs/llm-tools/wup/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update testql-scenarios/generated-cli-tests.testql.toon.yaml
- Update tests/test_autonomous.py
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_plugin_installer.py

### Other
- Update .gitignore
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/dispatch-plan.test.ts
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update plugins/koru-autopilot-vscode/src/socketPath.ts
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- ... and 15 more files

## [0.1.112] - 2026-05-15

### Docs
- Update README.md
- Update docs/autopilot-quickstart.md

### Test
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_daemon.py
- Update tests/test_autopilot_ide.py
- Update tests/test_autopilot_injector.py
- Update tests/test_autopilot_os_injector.py
- Update tests/test_cli.py
- Update tests/test_init.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update plugins/koru-autopilot-vscode/src/socketPath.ts
- Update uv.lock

## [0.1.111] - 2026-05-14

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_os_injector.py

### Other
- Update uv.lock

## [0.1.110] - 2026-05-14

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.109] - 2026-05-14

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/autopilot-design.md
- Update plugins/koru-autopilot-vscode/CHANGELOG.md
- Update plugins/koru-autopilot-vscode/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_agent_backend_runtime.py
- Update tests/test_autonomous.py
- Update tests/test_autonomous_scenarios.py
- Update tests/test_autonomy_config.py
- Update tests/test_autonomy_env.py
- Update tests/test_cli.py
- Update tests/test_context.py
- Update tests/test_refactor_planfile_handoff.py
- Update tests/test_serve.py

### Other
- Update .gitignore
- Update .planfile/sprints/current.yaml
- Update app.doql.less
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- ... and 15 more files

## [0.1.108] - 2026-05-14

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.107] - 2026-05-14

### Docs
- Update README.md

### Test
- Update tests/test_autonomous_scenarios.py
- Update tests/test_autonomy_environment.py
- Update tests/test_cli.py

### Other
- Update uv.lock

## [0.1.106] - 2026-05-14

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.105] - 2026-05-14

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.104] - 2026-05-14

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.103] - 2026-05-14

### Docs
- Update README.md

### Test
- Update tests/test_agent_backend_runtime.py
- Update tests/test_autonomous.py
- Update tests/test_autonomous_scenarios.py
- Update tests/test_autonomy_prompts.py
- Update tests/test_cli.py
- Update tests/test_docker_e2e.py
- Update tests/test_e2e.py

### Other
- Update Taskfile.yml
- Update scripts/koru-queue-diagnose.sh
- Update uv.lock

## [0.1.102] - 2026-05-14

### Docs
- Update README.md

### Test
- Update tests/test_agents.py
- Update tests/test_autonomous_scenarios.py
- Update tests/test_autonomy_config.py

### Other
- Update scripts/koru-autoloop.sh
- Update uv.lock

## [0.1.101] - 2026-05-14

### Docs
- Update README.md
- Update docs/autodiagnostics-auto-repair.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_autonomous_scenarios.py
- Update tests/test_cli.py

### Other
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update uv.lock

## [0.1.100] - 2026-05-14

### Docs
- Update README.md
- Update docs/README.md
- Update docs/autodiagnostics-auto-repair.md

### Test
- Update tests/test_autonomous_scenarios.py
- Update tests/test_cli.py

### Other
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update uv.lock

## [0.1.99] - 2026-05-14

### Docs
- Update README.md

### Test
- Update tests/test_autonomous_scenarios.py

### Other
- Update uv.lock

## [0.1.98] - 2026-05-14

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.97] - 2026-05-14

### Docs
- Update README.md
- Update docs/agent-backends-architecture.md

### Test
- Update tests/test_agent_backend_runtime.py
- Update tests/test_agent_backends.py

## [0.1.96] - 2026-05-14

### Docs
- Update README.md
- Update docs/mcp-ide-flow.md

### Test
- Update tests/test_autonomous_process_detection.py
- Update tests/test_cli.py
- Update tests/test_mcp_server.py

### Other
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update uv.lock

## [0.1.95] - 2026-05-14

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_cli.py

### Other
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map

## [0.1.94] - 2026-05-14

### Docs
- Update README.md

## [0.1.93] - 2026-05-14

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.92] - 2026-05-14

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.91] - 2026-05-14

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.90] - 2026-05-14

### Docs
- Update README.md

## [0.1.89] - 2026-05-14

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Other
- Update app.doql.less
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- ... and 7 more files

## [0.1.88] - 2026-05-14

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.87] - 2026-05-14

### Docs
- Update .windsurf/workflows/koru-gate.md
- Update README.md

### Test
- Update tests/test_koru_gate_capture.py
- Update tests/test_mcp_provision.py
- Update tests/test_mcp_server.py

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update scripts/koru-gate-capture.py
- Update templates/.windsurf/mcp_config.example.json.template
- Update uv.lock

## [0.1.86] - 2026-05-14

### Docs
- Update .windsurf/workflows/koru-gate.md
- Update README.md
- Update docs/roadmap-competition.md

### Other
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update examples/ci/gitlab-ci.example.yml
- Update scripts/koru-gate-capture.py
- Update uv.lock

## [0.1.85] - 2026-05-14

### Docs
- Update .windsurf/workflows/koru-gate.md
- Update README.md

### Test
- Update testql-testing/scenarios/realtime-health.testql.toon.yaml

### Other
- Update regix.yaml
- Update uv.lock
- Update wup.yaml

## [0.1.84] - 2026-05-14

### Docs
- Update README.md

### Other
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package.json
- Update plugins/koru-autopilot-vscode/src/dispatch-plan.test.ts
- Update uv.lock

## [0.1.83] - 2026-05-14

### Docs
- Update README.md
- Update examples/README.md
- Update examples/ci/headless-autonomous-jsonl/README.md
- Update examples/planfile/http-api-curl/README.md
- Update examples/planfile/queue-cli-dryrun/README.md
- Update examples/protocol/autopilot-socket-smoke/README.md
- Update examples/runtime/koru-serve-health/README.md

### Test
- Update tests/test_autopilot_daemon.py

### Other
- Update Taskfile.yml
- Update examples/ci/headless-autonomous-jsonl/docker-compose.yml
- Update examples/ci/headless-autonomous-jsonl/e2e.sh
- Update examples/ci/headless-autonomous-jsonl/run-docker.sh
- Update examples/docker/koru-e2e.Dockerfile
- Update examples/planfile/http-api-curl/docker-compose.yml
- Update examples/planfile/http-api-curl/e2e.sh
- Update examples/planfile/http-api-curl/run-docker.sh
- Update examples/planfile/queue-cli-dryrun/docker-compose.yml
- Update examples/planfile/queue-cli-dryrun/e2e.sh
- ... and 13 more files

## [0.1.82] - 2026-05-14

### Docs
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autonomous.py
- Update tests/test_init.py

### Other
- Update Taskfile.yml
- Update app.doql.less
- Update examples/docker/koru-e2e.Dockerfile
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- ... and 10 more files

## [0.1.81] - 2026-05-14

### Docs
- Update README.md
- Update docs/local-service.md

### Test
- Update tests/test_cli.py
- Update tests/test_local_service.py

### Other
- Update uv.lock

## [0.1.80] - 2026-05-13

### Docs
- Update README.md

### Test
- Update tests/test_stdio_autonomous_jsonl.py

### Other
- Update MANIFEST.in
- Update VERSION
- Update schemas/koru-stdio-event.schema.json
- Update uv.lock

## [0.1.78] - 2026-05-13

### Docs
- Update README.md

### Other
- Update VERSION
- Update uv.lock

## [0.1.29] - 2026-05-11

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.28] - 2026-05-11

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.27] - 2026-05-11

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/autopilot-roadmap.md
- Update docs/cli-examples.md

### Test
- Update tests/test_scan.py

### Other
- Update uv.lock

## [0.1.26] - 2026-05-11

### Docs
- Update README.md

### Test
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_ide.py

### Other
- Update uv.lock

## [0.1.25] - 2026-05-11

### Docs
- Update CHANGELOG.md
- Update README.md
- Update SUMD.md
- Update SUMR.md
- Update TODO.md
- Update docs/autopilot-quickstart.md
- Update docs/autopilot-roadmap.md
- Update docs/cli-examples.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_autopilot_cli.py
- Update tests/test_autopilot_daemon.py

### Other
- Update Taskfile.yml
- Update app.doql.less
- Update planfile.yaml
- Update prefact.yaml
- Update project.sh
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/calls.toon.yaml
- Update project/calls.yaml
- ... and 14 more files

## [0.1.24] - 2026-05-11

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/autopilot-quickstart.md
- Update docs/autopilot-roadmap.md

### Test
- Update tests/test_autopilot_audit.py
- Update tests/test_autopilot_cli.py

### Other
- Update uv.lock

## [0.1.23] - 2026-05-11

### Docs
- Update README.md
- Update docs/autopilot-roadmap.md
- Update plugins/koru-autopilot-vscode/CHANGELOG.md
- Update plugins/koru-autopilot-vscode/README.md

### Test
- Update tests/test_cli.py

### Other
- Update .gitignore
- Update plugins/koru-autopilot-vscode/.gitignore
- Update plugins/koru-autopilot-vscode/.vscodeignore
- Update plugins/koru-autopilot-vscode/LICENSE
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/package.json
- Update uv.lock

## [0.1.22] - 2026-05-11

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/autopilot-quickstart.md
- Update docs/autopilot-roadmap.md

### Test
- Update tests/test_autopilot_config.py
- Update tests/test_autopilot_injector.py

### Other
- Update uv.lock

## [0.1.21] - 2026-05-11

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/autopilot-roadmap.md

### Test
- Update tests/test_autopilot_ide.py
- Update tests/test_autopilot_injector.py
- Update tests/test_autopilot_protocol.py

### Other
- Update uv.lock

## [0.1.20] - 2026-05-11

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/README.md
- Update docs/autopilot-quickstart.md
- Update docs/autopilot-roadmap.md

### Test
- Update tests/test_autopilot_daemon.py

### Other
- Update .gitignore
- Update plugins/koru-autopilot-vscode/out/extension.js
- Update plugins/koru-autopilot-vscode/out/extension.js.map
- Update plugins/koru-autopilot-vscode/package-lock.json
- Update plugins/koru-autopilot-vscode/src/extension.ts
- Update uv.lock

## [0.1.19] - 2026-05-11

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.18] - 2026-05-11

### Docs
- Update README.md

### Test
- Update tests/test_context.py

### Other
- Update uv.lock

## [0.1.17] - 2026-05-11

### Docs
- Update README.md

### Test
- Update tests/test_context.py

### Other
- Update uv.lock

## [0.1.16] - 2026-05-11

### Docs
- Update README.md

### Test
- Update tests/test_e2e.py

### Other
- Update uv.lock

## [0.1.15] - 2026-05-11

### Docs
- Update README.md

### Test
- Update tests/test_context.py

### Other
- Update uv.lock

## [0.1.14] - 2026-05-11

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.13] - 2026-05-11

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.12] - 2026-05-11

### Docs
- Update README.md

### Test
- Update tests/test_gc.py
- Update tests/test_queue_clean.py

### Other
- Update uv.lock

## [0.1.11] - 2026-05-11

### Docs
- Update README.md
- Update workflows/on-change-gates.md

### Test
- Update tests/test_context.py
- Update tests/test_gate.py

### Other
- Update .planfile/sprints/current.yaml
- Update VERSION
- Update templates/scripts/check-taskfile-escapes.sh.template

## Supplemental historical notes for 0.1.11 (2026-05-11, part 1)

### Docs
- Update README.md

### Other
- Update uv.lock

## Supplemental historical notes for 0.1.10 (2026-05-11, part 13)

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.9] - 2026-05-11

### Docs
- Update README.md

### Test
- Update tests/test_dotenv_loader.py
- Update tests/test_scan.py

### Other
- Update uv.lock

## [0.1.8] - 2026-05-11

### Docs
- Update README.md

### Test
- Update tests/test_context.py
- Update tests/test_planfile_queue.py
- Update tests/test_serve.py

### Other
- Update .planfile/sprints/current.yaml
- Update uv.lock

## [0.1.7] - 2026-05-11

### Docs
- Update README.md

### Other
- Update uv.lock

## [0.1.6] - 2026-05-11

### Docs
- Update README.md

## [0.1.5] - 2026-05-11

### Docs
- Update .windsurf/workflows/koru-gate.md
- Update CHANGELOG.md
- Update README.md
- Update docs/llm-tools/README.md
- Update workflows/on-change-gates.md

### Other
- Update Taskfile.yml
- Update templates/wup.yaml.template
- Update uv.lock

## [0.1.4] - 2026-05-10

### Docs
- Update README.md

### Test
- Update tests/e2e/init.sh
- Update tests/test_loop.py

### Other
- Update .gitignore
- Update .planfile/config.yaml
- Update .planfile/sprints/current.yaml
- Update pipeline.yaml
- Update uv.lock

## [0.1.3] - 2026-05-10

### Docs
- Update README.md

### Test
- Update tests/test_agents.py
- Update tests/test_runtime.py
- Update tests/test_tasks.py

### Other
- Update uv.lock

## [0.1.2] - 2026-05-10

### Docs
- Update README.md
- Update SUMR.md
- Update docs/llm-tools/README.md
- Update docs/llm-tools/costs/README.md
- Update docs/llm-tools/costs/install.sh
- Update docs/llm-tools/doql/README.md
- Update docs/llm-tools/doql/install.sh
- Update docs/llm-tools/goal/README.md
- Update docs/llm-tools/goal/install.sh
- Update docs/llm-tools/mdflow/README.md
- ... and 27 more files

### Test
- Update testql-scenarios/generated-cli-tests.testql.toon.yaml
- Update testql-scenarios/generated-from-pytests.testql.toon.yaml
- Update tests/test_bootstrap.py
- Update tests/test_watch.py

### Other
- Update .gitignore
- Update .redeployignore
- Update Taskfile.yml
- Update app.doql.less
- Update examples/bootstrap.planfile.yaml.new
- Update project/map.toon.yaml
- Update redeploy/device/manifest.yaml
- Update scripts/git-hooks/install.sh
- Update scripts/git-hooks/post-commit
- Update scripts/git-hooks/post-merge
- ... and 25 more files

## [0.1.1] - 2026-05-10

### Docs
- Update README.md

### Other
- Update .env.example
- Update .idea/.gitignore
- Update .idea/inspectionProfiles/Project_Default.xml
- Update .idea/inspectionProfiles/profiles_settings.xml
- Update .idea/koru-loop.iml
- Update .idea/modules.xml
- Update .idea/pyProjectModel.xml
- Update .idea/vcs.xml
- Update uv.lock
