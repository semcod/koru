# Ticket 446: Native OpenCode transport for minis Qwen27B

- **ID**: ticket-446
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-10-09

## Goal and scope

Resume parent PLF-17300: qualify Willman → Koru → native OpenCode using
`qwen3.8:27b` on `minis`. The allocator reserved the five source/test paths
in `intent.json` in a canonical linked worktree. Existing direct model,
sandbox edit and cross-host session recovery evidence passes; the native
queue adapter now passes a real independently admitted analytical/model and
same-session recovery canary. Native source editing remains unqualified.

## Session authorization and ownership

SESSION_EXECUTION_AUTHORIZATION: the user repeatedly requested continuation,
tests and protected publication/merge, and selected Qwen 3.8 27B on minis.
The user also authorized the two coordination issues linked below. This
permits bounded preparation and later protected delivery, not self-issued
repository admission, model transport approval or trusted merge evidence.

The allocator lease is owned by agent:codex, fence 1 / revision 1, issued
2026-10-09T20:01:06Z and expiring 2026-10-09T22:01:06Z. Its planHash binds
the allocator's initial intent, not this completed intent. Do not rewrite the
lease. The independent controller must bind the exact completed intent bytes.
Koru ticket-444 and Willman ticket-182 remain under their prior ownership.

## Acceptance criteria

- [x] AC-01: Independently admitted native analytical transport; missing,
  stale or mismatched profile refuses before execution and keeps attempt 0.
- [ ] AC-02: Owned native source edit, deterministic tests and session resume
  preserve the same model, execution contract and protected workspace scope.
- [ ] AC-03: Managed gates pass and protected OneDev/Validator delivers the
  exact material head. Carrier-only commits and PRs are prohibited.

## Current implementation and remaining activation

The human explicitly accepted the exact source-admission candidate on
2026-10-09. The subsequent exact runtime candidate was explicitly accepted
and activated. Installed policy SHA256:
`3a5b3919cc6f7f80a776c7730695b571460c4df2bdb4af27de452377bbfb1122`.
A dedicated external client is installed; the independent controller issued
and checked an editing lease with fence 18. Current revision/expiry are in the
external authenticated receipts, not this carrier. The initial allocator lease
is retained unchanged; its metadata is not the authoritative editing grant.

Material source changes add a native transport for a fixed pinned gateway,
current controller checks, exact model/workspace/session validation, bounded
prompt/response consumption, private executable copy and native session notes.
The gateway receives JSON on stdin and returns the versioned response schema;
it must be self-contained and supervise its owned processes and output bounds.
The profile's canonical runtime projection is hashed; the live controller must
return `authorityRef=policy:opencode-runtime/<runtime-sha256>`. A workspace-only
grant never activates the transport. Host configuration supplies the external
profile path and full-file digest through KORU_OPENCODE_PROFILE and
KORU_OPENCODE_PROFILE_SHA256; tickets cannot select a command or fallback.

Real native Planfile canaries ran OpenCode against minis Qwen3.8 27B. The first
canary exposed discarded unknown SDK input fields and started a new conversation;
its result is analytical evidence only. Session requests now use a preserved
`opencode-session:<session-id>` ticket label. Duplicate, malformed or unadmitted
labels refuse before claim. The regression checks the actual gateway request,
not merely a fixture response that echoes a fixed session ID.

The corrected native canary PLF-040 resumed
`ses_eddf40627ffedjuORg0egPDNZM`, recalled classify_outcome and its prior rules,
and increased this synthetic owned conversation from 11 to 13 messages in
52.16 seconds. The pinned model digest matched; the owned Docker container was
removed. The installed gateway's backup passed SQLite quick_check, but its early
main-file hash changed after WAL closure. The source correction closes both
connections and finalizes a standalone backup before hashing. The exact corrected runtime was independently accepted and activated.
Dependent canary PLF-041 resumed the same session in 8.81 seconds, recalled
the expected blocked result, and increased messages from 13 to 15. Its backup
hash matches the finalized standalone database before and after a closed
read-only reopen; quick_check passes, journal mode is delete, no WAL sidecar
exists, and no owned container remains. The original source snapshot is unchanged.
The prior completed Planfile canary stays immutable; a new dependent canary
was allocated through the SDK after terminal-reopen refusal. Native source-edit qualification is still outstanding because this
accepted runtime denies tools and mounts its empty work directory read-only.

All 60 focused transport/native queue tests pass, including real SQLite WAL
backup/reopen/hash tests and attempt-zero resume-label refusals. Ruff and
managed governance pass. These local tests do not grant protected merge authority.
Own canary changes to the starter tracked Planfile projections were preserved
externally and restored to their initial bytes; primary operational queues and
other writers were preserved.

The broader regression run found 35 pre-existing patch-admission test failures.
A representative failure reproduces on unchanged primary main. Those fixtures
create only a .governance directory, while the unchanged guard detects an
actual manifest.json. Preserve these failures and request scoped reconciliation;
do not suppress tests, alter the guard or claim the broader suite passes.

Evidence and authenticated receipts:
`~/.local/state/paxlet-portfolio/20261009/qwen38/continuation-201353/`.
Next: reconcile separate fixture issue PLF-2678 and source-edit execution
admission (dependent PLF-2680) before protected publication. The new user request to use minis when
other APIs fail is persisted as Koru PLF-2679, serialized after this ticket;
it does not widen this exact intent or change global provider defaults.
Before every further write observe current policy/client pins and live fencing.
An expired editing lease requires protected handoff, never automatic renewal.

## Coordination

- Parent: PLF-17300; related portfolio ticket PLF-17299.
- Controller: https://github.com/subactor/autonom/issues/169
- Adapter: https://github.com/semcod/koru/issues/705

## Tracking boundary

Scoped product source/test changes are local and uncommitted. No push, PR, merge
or product deployment is claimed. The approved admission policy/client activation
is a separate deployed operational effect.
