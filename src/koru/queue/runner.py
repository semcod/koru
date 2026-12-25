"""Main queue runner logic for executing planfile tickets."""


import contextlib
import hashlib
import json
import logging
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from koru.queue.admission import admitted_payload
from koru.queue.context import build_project_context
from koru.queue.evidence import completion_gap
from koru.queue.human import default_human_prompt
from koru.queue.lease import (
    ACTION_RELEASE,
    can_claim,
    projected_deadline,
    projected_takeover_at,
    record_lease_event,
)
from koru.queue.living_status import lease_expiry_text, update_living_status
from koru.queue.locking import claim_lease_seconds_str, queue_runner_lock, ticket_claim_or_error
from koru.queue.patch_mode import (
    PROMOTION_ARTIFACT,
    PROMOTION_BRANCH,
    PatchOutcome,
    build_patch_prompt,
    patch_mode_enabled,
    promotion_mode,
)
from koru.queue.patch_retry import apply_patch_with_retry
from koru.queue.planfile_sdk import planfile_lifecycle_command
from koru.queue.planfile_ticket_note import append_shell_evidence_note
from koru.queue.runners import (
    _DEFAULT_LLM_MODEL,
    llm_request_transport_denial,
    preflight_llm_request,
    run_api_request,
    run_llm_request,
    run_process,
    run_shell_command,
    run_taskand_request,
)
from koru.queue.shell_evidence import (
    API_RUN_NOTE_TAG,
    LLM_RUN_NOTE_TAG,
    SHELL_RUN_NOTE_TAG,
    TASKAND_RUN_NOTE_TAG,
    format_shell_run_note,
)
from koru.queue.ticket import (
    parse_next_ticket,
    parse_next_tickets,
    planfile_command,
    ticket_api_request,
    ticket_command,
    ticket_llm_request,
    ticket_taskand_request,
)
from koru.queue.ticket_templates import hydrate_subactor_repair_ticket, hydrate_todo2code_ticket
from koru.queue.types import CommandResult, QueueRunResult

_logger = logging.getLogger(__name__)


def _resolve_executor_kind(ticket: dict, interactive: bool, dry_run: bool) -> str:
    """Determine executor kind from ticket metadata."""
    executor = ticket.get("executor") or {}
    raw_kind = executor.get("kind")
    if raw_kind is None:
        return "human"
    return str(raw_kind or "human")


def _apply_opencode_resume_session(ticket: dict[str, Any], action: dict[str, Any]) -> None:
    """Attach a validated opencode-session label to an OpenCode request dict."""
    inputs = ticket.get("inputs") or {}
    sessions = [
        label.removeprefix("opencode-session:")
        for label in ticket.get("labels", [])
        if isinstance(label, str) and label.startswith("opencode-session:")
    ]
    legacy_session = inputs.get("opencode_session_id")
    if sessions:
        action["session_id"] = (
            sessions[0]
            if len(sessions) == 1 and legacy_session in (None, sessions[0])
            else ""
        )
    elif legacy_session is not None:
        action["session_id"] = legacy_session


def _handle_gitev_queue_ticket(
    ticket: dict[str, Any],
    ticket_id: str,
    project: Path,
    dry_run: bool,
) -> QueueRunResult:
    """Admit only typed snapshot-bound GitEv health refactoring tickets."""
    from koru.repair_runs.gitev_route import (
        admit_gitev_queue_ticket,
        plan_admitted_health_ticket,
    )

    admitted, reason, contract = admit_gitev_queue_ticket(ticket, project)
    if not admitted or contract is None:
        msg = (
            f"[gitev_provider_not_admitted] [{reason}] Ticket '{ticket_id}' refused "
            "for GitEv planning without claim or central SubLLM fallback."
        )
        return QueueRunResult(
            status="infrastructure_error",
            ticket_id=ticket_id,
            executor_kind="llm",
            message=msg,
            exit_code=1,
            stderr=msg,
            autopilot_blocked=True,
        )
    if dry_run:
        return QueueRunResult(
            status="dry_run",
            ticket_id=ticket_id,
            executor_kind="gitev",
            message=f"gitev plan {contract['target_file']}",
        )
    bundle = (
        project
        / ".planfile"
        / ".koru"
        / "gitev-plans"
        / f"{ticket_id}-{contract['snapshot_sha256'][:12]}"
    )
    try:
        receipt = plan_admitted_health_ticket(ticket, project, bundle)
    except (ValueError, RuntimeError, OSError) as exc:
        return QueueRunResult(
            status="infrastructure_error",
            ticket_id=ticket_id,
            executor_kind="gitev",
            message=str(exc),
            exit_code=1,
            stderr=str(exc),
            autopilot_blocked=True,
        )
    return QueueRunResult(
        status="gitev_planned",
        ticket_id=ticket_id,
        executor_kind="gitev",
        message=f"GitEv plan created for {contract['target_file']}",
        exit_code=0,
        stdout=json.dumps(receipt, sort_keys=True),
    )


def _handle_human_ticket(
    ticket: dict,
    ticket_id: str,
    interactive: bool,
    dry_run: bool,
    project: Path,
    actor: str,
    planfile_runner: Callable[[list[str], Path], CommandResult],
    prompt_runner: Callable[[str, str], str | None],
) -> QueueRunResult:
    """Handle human executor ticket."""
    inputs = ticket.get("inputs") or {}
    prompt = str(
        inputs.get("prompt") or ticket.get("description") or ticket.get("name") or ticket_id,
    )
    if not interactive or dry_run:
        return QueueRunResult(
            status="waiting_input",
            ticket_id=ticket_id,
            executor_kind="human",
            message=prompt,
        )
    answer = prompt_runner(prompt, ticket_id)
    if not answer:
        return QueueRunResult(
            status="waiting_input",
            ticket_id=ticket_id,
            executor_kind="human",
            message=prompt,
        )
    decision = can_claim(ticket, actor)
    if not decision.ok:
        return QueueRunResult(
            status="lease_held",
            ticket_id=ticket_id,
            executor_kind="human",
            message=decision.reason,
            exit_code=1,
            stderr=decision.reason,
        )
    claimed = ticket_claim_or_error(
        project,
        ticket_id,
        actor,
        planfile_runner=planfile_runner,
    )
    if claimed:
        return claimed
    planfile_lifecycle_command(
        project,
        ["ticket", "start", ticket_id],
        runner=planfile_runner,
    )
    lease_seconds = int(claim_lease_seconds_str())
    update_living_status(
        project,
        ticket,
        state="in_progress",
        actor=actor,
        lease_expires_at=lease_expiry_text(lease_seconds=lease_seconds),
        runner=planfile_runner,
    )
    record_lease_event(
        project,
        ticket_id,
        action=decision.action,
        actor=actor,
        deadline=projected_deadline(lease_seconds),
        takeover_boundary=projected_takeover_at(lease_seconds),
    )
    planfile_lifecycle_command(
        project,
        ["ticket", "done", ticket_id],
        runner=planfile_runner,
    )
    update_living_status(
        project,
        ticket,
        state="done",
        actor=actor,
        lease_expires_at=None,
        runner=planfile_runner,
    )
    record_lease_event(
        project,
        ticket_id,
        action=ACTION_RELEASE,
        actor=actor,
    )
    return QueueRunResult(
        status="completed",
        ticket_id=ticket_id,
        executor_kind="human",
        message=answer,
    )


def _resolve_ticket_action(
    ticket: dict,
    executor_kind: str,
) -> tuple[Any, str] | None:
    """Return (action, missing_prompt) or None for unsupported executor."""
    if executor_kind == "api":
        return ticket_api_request(
            ticket
        ), "API ticket is missing inputs.api_endpoint or executor.handler"
    if executor_kind == "llm":
        return ticket_llm_request(
            ticket
        ), "LLM ticket is missing inputs.prompt (or description / name)"
    if executor_kind == "shell":
        return ticket_command(ticket), "Shell ticket is missing inputs.script or executor.handler"
    if executor_kind in ("taskand", "process"):
        return (
            ticket_taskand_request(ticket),
            "Taskand ticket is missing inputs.process_uri, inputs.plan, or executor.handler",
        )
    return None



def _handle_dry_run(
    ticket_id: str,
    executor_kind: str,
    action: Any,
) -> QueueRunResult:
    message = json.dumps(action) if isinstance(action, dict) else str(action)
    return QueueRunResult(
        status="dry_run",
        ticket_id=ticket_id,
        executor_kind=executor_kind,
        message=message,
    )


def _claim_and_start(
    project: Path,
    ticket: dict[str, Any],
    ticket_id: str,
    actor: str,
    planfile_runner: Callable[[list[str], Path], CommandResult],
) -> QueueRunResult | None:
    decision = can_claim(ticket, actor)
    if not decision.ok:
        return QueueRunResult(
            status="lease_held",
            ticket_id=ticket_id,
            message=decision.reason,
            exit_code=1,
            stderr=decision.reason,
        )
    claimed = ticket_claim_or_error(project, ticket_id, actor, planfile_runner=planfile_runner)
    if claimed:
        return claimed
    planfile_lifecycle_command(
        project,
        ["ticket", "start", ticket_id],
        runner=planfile_runner,
    )
    lease_seconds = int(claim_lease_seconds_str())
    update_living_status(
        project,
        ticket,
        state="in_progress",
        actor=actor,
        lease_expires_at=lease_expiry_text(lease_seconds=lease_seconds),
        runner=planfile_runner,
    )
    record_lease_event(
        project,
        ticket_id,
        action=decision.action,
        actor=actor,
        deadline=projected_deadline(lease_seconds),
        takeover_boundary=projected_takeover_at(lease_seconds),
    )
    return None


def _enrich_llm_request_with_context(
    action: dict[str, Any],
    project: Path,
) -> dict[str, Any]:
    """Attach project context to *action* when the ticket requests it.

    Builds the context string, injects it as ``context_text``, and records
    assembly metadata under ``context_metadata``.  Returns *action* unchanged
    when no context was requested.
    """
    ctx = build_project_context(project, action)
    if ctx is None:
        return action
    enriched = dict(action)
    enriched["context_text"] = ctx.text
    enriched["context_metadata"] = {
        "included_files": ctx.included_files,
        "truncated": ctx.truncated,
        "total_chars": ctx.total_chars if ctx.truncated else len(ctx.text),
    }
    _logger.debug(
        "koru.queue.llm_context files=%d truncated=%s chars=%d ticket_id=?",
        len(ctx.included_files),
        ctx.truncated,
        enriched["context_metadata"]["total_chars"],
    )
    return enriched


def _execute_action(
    executor_kind: str,
    action: Any,
    project: Path,
    ticket_id: str,
    api_runner: Callable[[dict[str, Any], Path], CommandResult],
    llm_runner: Callable[[dict[str, Any], Path], CommandResult],
    shell_runner: Callable[[str, Path], CommandResult],
    taskand_runner: Callable[[dict[str, Any], Path], CommandResult] = run_taskand_request,
) -> tuple[CommandResult, str]:
    if executor_kind == "api":
        result = api_runner(action, project)
        action_label = f"{action['method']} {action['endpoint']}"
    elif executor_kind == "llm":
        action = _enrich_llm_request_with_context(action, project)
        result = llm_runner(action, project)
        runtime_model = getattr(result, "model", None)
        action_label = f"llm {runtime_model or action.get('model') or _DEFAULT_LLM_MODEL}"
    elif executor_kind in ("taskand", "process"):
        result = taskand_runner(action, project)
        action_label = f"taskand {action.get('uri') or 'orchestrator'}"
    else:
        try:
            from koru.activity_log import activity

            activity("QUEUE", f"shell {ticket_id}: {action}")
        except Exception:
            pass  # best-effort progress logging — must never break the queue
        result = shell_runner(str(action), project)
        action_label = str(action)
    return result, action_label



def _append_shell_evidence(
    project: Path,
    ticket_id: str,
    result: CommandResult,
    planfile_runner: Callable[[list[str], Path], CommandResult],
    *,
    tag: str = SHELL_RUN_NOTE_TAG,
) -> None:
    run_id = uuid.uuid4().hex[:16]
    note = format_shell_run_note(
        run_id=run_id,
        exit_code=result.returncode,
        stdout=result.stdout,
        stderr=result.stderr,
        tag=tag,
    )
    raw = getattr(result, "raw", None)
    if isinstance(raw, dict) and raw.get("transport") == "opencode":
        metadata = {key: raw.get(key) for key in ("host", "model_digest", "session_id")}
        metadata["model"] = getattr(result, "model", "")
        header, _, body = note.partition("\n")
        prefix = header + "\nKORU-OPENCODE-SESSION " + json.dumps(metadata, sort_keys=True) + "\n"
        note = prefix + body[:max(0, 12000 - len(prefix))]
    up, evidence_kind = append_shell_evidence_note(
        project,
        ticket_id,
        note,
        run_id=run_id,
        planfile_runner=planfile_runner,
    )
    if up.returncode == 0:
        if evidence_kind == "artifact":
            _logger.info(
                "koru.queue.shell_evidence_appended_artifact ticket_id=%s run_id=%s path=%s",
                ticket_id,
                run_id,
                (up.stdout or "").strip(),
            )
        else:
            _logger.info(
                "koru.queue.shell_evidence_appended ticket_id=%s run_id=%s",
                ticket_id,
                run_id,
            )
    else:
        _logger.warning(
            "koru.queue.shell_evidence_note_failed ticket_id=%s run_id=%s "
            "planfile_exit=%s planfile_stderr=%s",
            ticket_id,
            run_id,
            up.returncode,
            (up.stderr or "")[:500],
        )


def _ticket_expects_edits(ticket: dict) -> bool:
    """Whether finishing this ticket means the declared files must change.

    Opt in explicitly with ``inputs.expect_files_changed``; scan-emitted
    refactor and todo2code code-change tickets are edit tickets by definition.
    The labels are also the durable fallback when planfile's JSON view drops
    Koru-specific input keys. Tickets that merely *reference* files (a deploy
    recipe, a question) are unaffected.
    """
    inputs = ticket.get("inputs") or {}
    if "expect_files_changed" in inputs:
        return bool(inputs["expect_files_changed"])
    executor = ticket.get("executor") or {}
    if str(executor.get("mode") or "").lower() == "patch":
        return True
    labels = {str(label).lower() for label in (ticket.get("labels") or [])}
    return bool(labels & {"refactor", "todo2code", "code-change", "bootstrap", "gates"})


def _duplication_scope_gap(ticket: dict) -> str | None:
    """A duplication report is input, not a source-edit completion contract."""
    labels = {str(label).lower() for label in (ticket.get("labels") or [])}
    if not {"jscpd", "duplication"} <= labels:
        return None
    if (ticket.get("inputs") or {}).get("expect_files_changed") is False:
        return None  # An explicitly analytical ticket may deliver an answer.
    if not _ticket_expects_edits(ticket):
        return "Duplication refactoring needs an explicit code-change/refactor or patch contract."
    files = [Path(str(path).replace("\\", "/")) for path in ticket.get("files") or []]
    if not files or any(
        ".jscpd" in path.parts or path.name.startswith("jscpd-report") for path in files
    ):
        return "Scope the source files to refactor; keep the jscpd report as diagnostic input."
    return None


def _llm_completion_scope_gap(ticket: dict) -> str | None:
    """Require a declared deliverable; successful generation alone proves none."""
    inputs = ticket.get("inputs") or {}
    if not isinstance(inputs, dict) or (
        "expect_files_changed" in inputs
        and type(inputs["expect_files_changed"]) is not bool
    ):
        return "[completion_contract_invalid] expect_files_changed must be a boolean."
    if inputs.get("expect_files_changed") is False or _ticket_expects_edits(ticket):
        return None
    return (
        "[completion_contract_required] Declare the accepted deliverable before execution: "
        "inputs.expect_files_changed=false only for an analytical answer, or an existing "
        "source-edit/patch contract with its owned files and verification. "
        "A model response is not implementation, deployment or publication evidence."
    )


def _snapshot_declared_files(project: Path, ticket: dict) -> dict[str, str]:
    """Hash the ticket's declared files so edits can be detected afterwards."""
    snapshot: dict[str, str] = {}
    for rel in ticket.get("files") or []:
        path = project / str(rel)
        try:
            snapshot[str(rel)] = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            snapshot[str(rel)] = ""  # missing now; creating it counts as a change
    return snapshot


def _verify_declared_files_changed(
    project: Path,
    ticket: dict,
    before: dict[str, str],
) -> str | None:
    """Return a failure reason when an edit ticket changed nothing.

    An agent that hits a permission prompt, refuses, or merely *describes* the
    change still exits 0, and without this check the queue closes the ticket as
    done while the code is untouched. Absence of any edit is cheap and
    unambiguous to detect, so it is worth catching even though it cannot prove
    the edit was *correct*.
    """
    if not before:
        return None
    after = _snapshot_declared_files(project, ticket)
    if any(after.get(rel) != digest for rel, digest in before.items()):
        return None
    listed = ", ".join(sorted(before))
    return (
        "agent reported success but left every declared file unchanged "
        f"({listed}). The work was not done — check the run note for a refusal, "
        "a permission prompt, or an answer that only described the change. "
        "Set inputs.expect_files_changed=false if this ticket is not meant to edit files."
    )


def _execution_attempt_budget(ticket: dict[str, Any]) -> tuple[int, int]:
    """Return the persisted attempt count and the bounded execution budget."""

    execution = ticket.get("execution") or {}
    try:
        attempt = max(0, int(execution.get("attempt") or 0))
    except (TypeError, ValueError):
        attempt = 0
    try:
        max_attempts = max(1, int(execution.get("max_attempts") or 1))
    except (TypeError, ValueError):
        max_attempts = 1
    return attempt, max_attempts


def _record_failed_attempt(
    project: Path,
    ticket: dict[str, Any],
    ticket_id: str,
    reason: str,
    planfile_runner: Callable[[list[str], Path], CommandResult],
) -> bool:
    """Persist a failure and reopen only while the ticket has retry budget.

    Planfile owns the lifecycle mutations and attempt counter; Koru owns the
    scheduling decision.  ``True`` means the ticket was made runnable again.
    Any transition failure fails closed by blocking the ticket instead of
    leaving an active claim stranded.
    """

    attempt, max_attempts = _execution_attempt_budget(ticket)
    next_attempt = attempt + 1
    failure = f"FAIL: {reason}"
    failed = planfile_lifecycle_command(
        project,
        ["ticket", "fail", ticket_id, "--error", failure],
        runner=planfile_runner,
    )
    if failed.returncode == 0 and next_attempt < max_attempts:
        note = (
            f"Koru scheduled retry {next_attempt + 1}/{max_attempts} after "
            f"attempt {next_attempt} failed: {reason}"
        )
        ready = planfile_lifecycle_command(
            project,
            ["ticket", "ready", ticket_id, "--note", note],
            runner=planfile_runner,
        )
        reopened = False
        if ready.returncode == 0:
            try:
                reopened = json.loads(ready.stdout or "{}").get("status") == "open"
            except (AttributeError, json.JSONDecodeError, TypeError):
                reopened = False
        if ready.returncode == 0 and not reopened:
            # Planfile 0.1.117's `ready` clears execution state but leaves a
            # started ticket's board status as in_progress. Keep Koru usable
            # with that published release until 0.1.118 is available.
            reopened_result = planfile_lifecycle_command(
                project,
                ["ticket", "update", ticket_id, "--status", "open"],
                runner=planfile_runner,
            )
            reopened = reopened_result.returncode == 0
        if reopened:
            _logger.info(
                "koru.queue.retry_scheduled ticket_id=%s next_attempt=%s max_attempts=%s",
                ticket_id,
                next_attempt + 1,
                max_attempts,
            )
            return True

    block_reason = failure
    if failed.returncode != 0:
        detail = (failed.stderr or failed.stdout or "ticket fail transition failed").strip()
        block_reason = f"{failure}; could not record failed attempt: {detail}"
    planfile_lifecycle_command(
        project,
        ["ticket", "block", ticket_id, "--reason", block_reason],
        runner=planfile_runner,
    )
    return False


def _finalize_ticket(
    project: Path,
    ticket: dict[str, Any],
    ticket_id: str,
    executor_kind: str,
    result: CommandResult,
    action_label: str,
    actor: str,
    planfile_runner: Callable[[list[str], Path], CommandResult],
    verification_error: str | None = None,
) -> QueueRunResult:
    if verification_error and result.returncode == 0:
        _append_shell_evidence(
            project, ticket_id, result, planfile_runner, tag=LLM_RUN_NOTE_TAG,
        )
        _record_failed_attempt(
            project,
            ticket,
            ticket_id,
            verification_error,
            planfile_runner,
        )
        return QueueRunResult(
            status="failed",
            ticket_id=ticket_id,
            executor_kind=executor_kind,
            message=action_label,
            exit_code=1,
            stdout=result.stdout,
            stderr=verification_error,
        )
    if result.returncode == 0:
        if executor_kind == "shell":
            _append_shell_evidence(project, ticket_id, result, planfile_runner)
        elif executor_kind == "llm":
            # Persist the answer after the accepted response/edit contract
            # and, for edits, the transaction's evidence gates have passed.
            _append_shell_evidence(
                project, ticket_id, result, planfile_runner, tag=LLM_RUN_NOTE_TAG
            )
        elif executor_kind in ("taskand", "process"):
            _append_shell_evidence(
                project, ticket_id, result, planfile_runner, tag=TASKAND_RUN_NOTE_TAG
            )
        elif executor_kind == "api":
            _append_shell_evidence(
                project, ticket_id, result, planfile_runner, tag=API_RUN_NOTE_TAG
            )
        planfile_lifecycle_command(
            project,
            ["ticket", "done", ticket_id],
            runner=planfile_runner,
        )
        status = "completed"
        update_living_status(
            project,
            ticket,
            state="done",
            actor=actor,
            lease_expires_at=None,
            runner=planfile_runner,
        )
    else:
        reason = result.stderr[-500:].strip() or f"Command exited with {result.returncode}"
        _record_failed_attempt(project, ticket, ticket_id, reason, planfile_runner)
        status = "failed"
        update_living_status(
            project,
            ticket,
            state="failed",
            actor=actor,
            lease_expires_at=None,
            message=reason,
            runner=planfile_runner,
        )
    record_lease_event(
        project,
        ticket_id,
        action=ACTION_RELEASE,
        actor=actor,
    )

    return QueueRunResult(
        status=status,
        ticket_id=ticket_id,
        executor_kind=executor_kind,
        message=action_label,
        exit_code=result.returncode,
        stdout=result.stdout,
        stderr=result.stderr,
    )


def _is_native_runner(runner: Callable[[list[str], Path], CommandResult]) -> bool:
    return runner is run_process or getattr(runner, "__name__", "") in {
        "run_process",
        "sprint_runner",
    }


def _model_dump(ticket: Any) -> dict[str, Any]:
    if hasattr(ticket, "model_dump"):
        return ticket.model_dump(mode="json", exclude_none=True)
    return dict(ticket)


def _planfile_list_error(next_result: CommandResult) -> QueueRunResult:
    from koru.queue.ticket import planfile_module_missing

    message = "planfile ticket list failed"
    if planfile_module_missing(f"{next_result.stdout}\n{next_result.stderr}"):
        message += (
            " — planfile module missing in the resolved environment; "
            "fix: pip install planfile into the project venv "
            "(or pip install 'koru[planfile]')"
        )
    return QueueRunResult(
        status="planfile_error",
        message=message,
        exit_code=next_result.returncode,
        stdout=next_result.stdout,
        stderr=next_result.stderr,
    )


def _next_ticket_or_result(
    project: Path,
    planfile_runner: Callable[[list[str], Path], CommandResult],
    queue_name: str | None = None,
    target_ticket_id: str | None = None,
    *,
    interactive: bool = False,
) -> tuple[dict[str, Any] | None, QueueRunResult | None]:
    if _is_native_runner(planfile_runner):
        try:
            from planfile import Planfile

            pf = Planfile.auto_discover(project)
            if target_ticket_id is not None:
                single = pf.get_ticket(target_ticket_id)
                if single:
                    dict_t = (
                        single.model_dump(mode="json", exclude_none=True)
                        if hasattr(single, "model_dump")
                        else dict(single)
                    )
                    payload = json.dumps([dict_t])
                    payload = admitted_payload(
                        project, payload, runner=planfile_runner, queue_name=queue_name
                    )
                    ticket = parse_next_ticket(
                        payload, queue_name=queue_name, ticket_id=target_ticket_id, interactive=interactive
                    )
                    if ticket is not None:
                        return ticket, None
            elif hasattr(pf, "next_ticket") and not interactive:
                single = pf.next_ticket(queue=queue_name)
                if single:
                    dict_t = (
                        single.model_dump(mode="json", exclude_none=True)
                        if hasattr(single, "model_dump")
                        else dict(single)
                    )
                    return dict_t, None
                elif hasattr(pf, "list_tickets"):
                    if not pf.list_tickets(status="open"):
                        return None, QueueRunResult(
                            status="idle", message="No runnable ticket found"
                        )
        except Exception:
            pass

    next_result = planfile_command(
        project,
        ["ticket", "list", "--status", "open", "--format", "json"],
        runner=planfile_runner,
    )
    if next_result.returncode != 0:
        return None, _planfile_list_error(next_result)

    ticket = parse_next_ticket(
        next_result.stdout,
        queue_name=queue_name,
        ticket_id=target_ticket_id,
        interactive=interactive,
    )
    if ticket is not None:
        try:
            payload = admitted_payload(
                project, next_result.stdout, runner=planfile_runner, queue_name=queue_name
            )
        except ValueError as exc:
            return None, QueueRunResult(
                status="planfile_error", message=str(exc), exit_code=1, stderr=str(exc)
            )
        ticket = parse_next_ticket(
            payload, queue_name=queue_name, ticket_id=target_ticket_id, interactive=interactive
        )
    if ticket is None:
        if target_ticket_id is not None:
            message = f"Requested ticket {target_ticket_id} is not runnable in the selected queue"
            return None, QueueRunResult(
                status="target_not_runnable",
                ticket_id=target_ticket_id,
                message=message,
                exit_code=1,
                stderr=message,
            )
        return None, QueueRunResult(status="idle", message="No runnable ticket found")
    return ticket, None


def _next_tickets_sdk(
    project: Path,
    planfile_runner: Callable[[list[str], Path], CommandResult],
    *,
    count: int,
    queue_name: str | None,
    target_ticket_id: str | None,
    disjoint_files: bool,
    interactive: bool,
    locked_files: set[str] | None,
    exclude_ids: set[str] | None,
) -> tuple[list[dict[str, Any]] | None, bool]:
    """Native Planfile fast path.

    Returns ``(tickets, True)`` when the SDK path decided the outcome, or
    ``(None, False)`` to fall through to the CLI transport.
    """
    try:
        from planfile import Planfile

        pf = Planfile.auto_discover(project)
        if hasattr(pf, "next_tickets"):
            kwargs: dict[str, Any] = {
                "count": count,
                "queue": queue_name,
                "disjoint_files": disjoint_files,
            }
            if locked_files is not None:
                kwargs["locked_files"] = locked_files
            if exclude_ids is not None:
                kwargs["exclude_ids"] = exclude_ids
            native_tickets = pf.next_tickets(**kwargs)
            if native_tickets:
                return [_model_dump(t) for t in native_tickets], True
        if (
            count == 1
            and hasattr(pf, "next_ticket")
            and not interactive
            and not locked_files
            and not exclude_ids
        ):
            single = pf.next_ticket(queue=queue_name)
            if single:
                return [_model_dump(single)], True
        if hasattr(pf, "list_tickets"):
            listed = _next_tickets_sdk_list(
                pf,
                project,
                planfile_runner,
                count=count,
                queue_name=queue_name,
                target_ticket_id=target_ticket_id,
                disjoint_files=disjoint_files,
                interactive=interactive,
            )
            if listed is not None:
                return listed, True
    except Exception:
        pass
    return None, False


def _next_tickets_sdk_list(
    pf: Any,
    project: Path,
    planfile_runner: Callable[[list[str], Path], CommandResult],
    *,
    count: int,
    queue_name: str | None,
    target_ticket_id: str | None,
    disjoint_files: bool,
    interactive: bool,
) -> list[dict[str, Any]] | None:
    """SDK ``list_tickets`` fallback; ``None`` defers to the CLI transport."""
    open_tickets = pf.list_tickets(status="open")
    if not open_tickets:
        return []
    raw_tickets = [_model_dump(t) for t in open_tickets]
    tickets = parse_next_tickets(
        json.dumps(raw_tickets),
        count=count,
        queue_name=queue_name,
        ticket_id=target_ticket_id,
        interactive=interactive,
        disjoint_files=disjoint_files,
    )
    if not tickets:
        return None
    try:
        payload = admitted_payload(
            project, json.dumps(tickets), runner=planfile_runner, queue_name=queue_name
        )
        admitted_tickets = parse_next_tickets(
            payload,
            count=count,
            queue_name=queue_name,
            ticket_id=target_ticket_id,
            interactive=interactive,
            disjoint_files=disjoint_files,
        )
        if admitted_tickets:
            return admitted_tickets
    except ValueError:
        pass
    return None


def _next_tickets_or_result(
    project: Path,
    planfile_runner: Callable[[list[str], Path], CommandResult],
    count: int = 1,
    queue_name: str | None = None,
    target_ticket_id: str | None = None,
    *,
    disjoint_files: bool = True,
    interactive: bool = False,
    locked_files: set[str] | None = None,
    exclude_ids: set[str] | None = None,
) -> tuple[list[dict[str, Any]], QueueRunResult | None]:
    if count <= 0:
        return [], None

    # Targeted single ticket shortcut
    if target_ticket_id is not None:
        single_t, err = _next_ticket_or_result(
            project,
            planfile_runner,
            queue_name=queue_name,
            target_ticket_id=target_ticket_id,
            interactive=interactive,
        )
        if err is not None:
            return [], err
        return ([single_t] if single_t else []), None

    # Fast path: native Planfile API with graph/critical-path prioritization
    if _is_native_runner(planfile_runner):
        sdk_tickets, sdk_handled = _next_tickets_sdk(
            project,
            planfile_runner,
            count=count,
            queue_name=queue_name,
            target_ticket_id=target_ticket_id,
            disjoint_files=disjoint_files,
            interactive=interactive,
            locked_files=locked_files,
            exclude_ids=exclude_ids,
        )
        if sdk_handled:
            return sdk_tickets or [], None

    next_result = planfile_command(
        project,
        ["ticket", "list", "--status", "open", "--format", "json"],
        runner=planfile_runner,
    )
    if next_result.returncode != 0:
        return [], _planfile_list_error(next_result)

    tickets = parse_next_tickets(
        next_result.stdout,
        count=count,
        queue_name=queue_name,
        ticket_id=target_ticket_id,
        interactive=interactive,
        disjoint_files=disjoint_files,
    )
    if tickets:
        try:
            payload = admitted_payload(
                project, next_result.stdout, runner=planfile_runner, queue_name=queue_name
            )
            tickets = parse_next_tickets(
                payload,
                count=count,
                queue_name=queue_name,
                ticket_id=target_ticket_id,
                interactive=interactive,
                disjoint_files=disjoint_files,
            )
        except ValueError as exc:
            return [], QueueRunResult(
                status="planfile_error", message=str(exc), exit_code=1, stderr=str(exc)
            )

    if not tickets:
        return [], QueueRunResult(status="idle", message="No runnable ticket found")
    return tickets, None


def _log_queue_ticket_start(ticket: dict[str, Any], ticket_id: str) -> None:
    ticket_name = str(ticket.get("name") or ticket_id)
    try:
        from koru.activity_log import activity

        activity(
            "QUEUE",
            f"start {ticket_id} ({ticket_name}) executor="
            f"{(ticket.get('executor') or {}).get('kind', 'human')}",
        )
    except Exception:
        pass  # best-effort progress logging — must never break the queue


def _resolve_action_or_result(
    *,
    ticket: dict[str, Any],
    ticket_id: str,
    executor_kind: str,
    interactive: bool,
    dry_run: bool,
    project: Path,
    planfile_runner: Callable[[list[str], Path], CommandResult],
) -> tuple[Any | None, QueueRunResult | None]:
    action_info = _resolve_ticket_action(ticket, executor_kind)
    if action_info is None:
        return None, QueueRunResult(
            status="unsupported_executor",
            ticket_id=ticket_id,
            executor_kind=executor_kind,
            message=f"Executor kind '{executor_kind}' is not implemented yet",
        )

    resolved_action, missing_prompt = action_info
    if executor_kind == "shell" and (
        not isinstance(resolved_action, str) or not resolved_action.strip()
    ):
        resolved_action = None
    if resolved_action:
        return resolved_action, None

    if not dry_run:
        planfile_lifecycle_command(
            project,
            ["ticket", "block", ticket_id, "--reason", missing_prompt],
            runner=planfile_runner,
        )
    return None, QueueRunResult(
        status="waiting_input",
        ticket_id=ticket_id,
        executor_kind=executor_kind,
        message=missing_prompt,
        autopilot_blocked=executor_kind == "shell",
    )


def _prepare_action_for_patch_mode(
    executor_kind: str,
    expects_edits: bool,
    ticket: dict[str, Any],
    resolved_action: Any,
) -> tuple[Any, bool]:
    """Rewrite the LLM prompt for patch mode when the ticket qualifies.

    Returns ``(action, use_patch_mode)``; *action* is returned unchanged
    when patch mode does not apply.
    """
    use_patch_mode = executor_kind == "llm" and expects_edits and patch_mode_enabled(ticket)
    if use_patch_mode:
        resolved_action = dict(resolved_action)
        resolved_action["prompt"] = build_patch_prompt(str(resolved_action.get("prompt") or ""))
    return resolved_action, use_patch_mode


def _pre_llm_contract_denial(project: Path, ticket: dict, actor: str) -> str | None:
    """Whether this ticket's contract forbids even proposing a patch."""
    from koru.queue.contracts import CAP_PROPOSE, contract_for_ticket

    contract = contract_for_ticket(project, ticket)
    if contract is None:
        return None
    decision = contract.evaluate(
        actor=actor,
        capability=CAP_PROPOSE,
        risk_class=str((ticket.get("inputs") or {}).get("risk_class") or "R1"),
        workspace=project,
    )
    return None if decision.allowed else decision.reason


def _apply_patch_step(
    project: Path,
    result: CommandResult,
    ticket: dict[str, Any],
    resolved_action: Any,
    llm_runner: Callable[[dict[str, Any], Path], CommandResult],
    shell_runner: Callable[[str, Path], CommandResult],
    use_patch_mode: bool,
    actor: str | None = None,
) -> tuple[CommandResult, PatchOutcome | None, dict | None]:
    if use_patch_mode and result.returncode == 0:
        return apply_patch_with_retry(
            project,
            result,
            ticket,
            resolved_action,
            llm_runner,
            shell_runner,
            enrich=_enrich_llm_request_with_context,
            actor=actor,
        )
    return result, None, None


def _compute_verification_error(
    project: Path,
    ticket: dict[str, Any],
    use_patch_mode: bool,
    result: CommandResult,
    patch_outcome: PatchOutcome | None,
    patch_evidence: dict | None,
    expects_edits: bool,
    before: dict[str, str],
) -> str | None:
    """Decide whether the ticket's work should be considered unverified."""
    verification_error = (
        f"[{patch_outcome.code}] {patch_outcome.message}" if patch_outcome else None
    )
    if (
        use_patch_mode
        and result.returncode == 0
        and verification_error is None
        and (gap := completion_gap(project, patch_evidence))
    ):
        # A landed patch that cannot prove itself may not close its ticket:
        # an unauditable success is indistinguishable from an unnoticed
        # failure, which is the exact confusion evidence exists to prevent.
        verification_error = f"[evidence_incomplete] {gap}"
    # `branch` and `artifact` deliver the result outside the working tree on
    # purpose, so an unchanged workspace is the expected outcome there — the
    # patch file or branch is the evidence, not the files on disk.
    delivered_outside_workspace = use_patch_mode and promotion_mode(ticket) in {
        PROMOTION_BRANCH,
        PROMOTION_ARTIFACT,
    }
    if verification_error is None and expects_edits and not delivered_outside_workspace:
        verification_error = _verify_declared_files_changed(project, ticket, before)
    return verification_error


def _run_next_planfile_task_impl(
    *,
    project: Path,
    actor: str = "koru-shell",
    dry_run: bool = False,
    queue_name: str | None = None,
    target_ticket_id: str | None = None,
    interactive: bool = False,
    planfile_runner: Callable[[list[str], Path], CommandResult] = run_process,
    shell_runner: Callable[[str, Path], CommandResult] = run_shell_command,
    api_runner: Callable[[dict[str, any], Path], CommandResult] = run_api_request,
    llm_runner: Callable[[dict[str, any], Path], CommandResult] = run_llm_request,
    taskand_runner: Callable[[dict[str, any], Path], CommandResult] = run_taskand_request,
    prompt_runner: Callable[[str, str], str | None] = default_human_prompt,
) -> QueueRunResult:

    """Execute one runnable planfile ticket, if any.

    When ``interactive`` is true and the next ticket is a ``human``
    executor, ``prompt_runner(prompt, ticket_id)`` is invoked to collect
    an answer. A non-empty answer triggers ``planfile ticket done``
    (the answer is appended to the run log under
    ``.planfile/.koru/runs/``); cancellation (``None``) leaves the
    ticket untouched and returns ``status=waiting_input`` as before.

    Concurrent drains (several IDE windows) are serialized per project
    via ``.planfile/.koru/queue-runner.lock`` (POSIX); disable with
    ``KORU_QUEUE_RUNNER_LOCK=0``. Before ``ticket start``, koru calls
    ``ticket claim --assigned-to <actor>`` for tracing / lease metadata when
    the installed planfile CLI supports it.
    """
    project = project.resolve()

    # A preview must not create the lock directory or serialize against it.
    selection_lock = contextlib.nullcontext() if dry_run else queue_runner_lock(project)
    with selection_lock:
        ticket, early_result = _next_ticket_or_result(
            project,
            planfile_runner,
            queue_name=queue_name,
            target_ticket_id=target_ticket_id,
            interactive=interactive,
        )
        if early_result is not None:
            return early_result
        if ticket is None:
            return QueueRunResult(status="idle", message="No runnable ticket found")
        ticket = hydrate_subactor_repair_ticket(ticket)
        ticket = hydrate_todo2code_ticket(ticket, project)

        ticket_id = str(ticket["id"])
        if not dry_run:
            _log_queue_ticket_start(ticket, ticket_id)

        executor_kind = _resolve_executor_kind(ticket, interactive, dry_run)

        if executor_kind == "human":
            return _handle_human_ticket(
                ticket,
                ticket_id,
                interactive,
                dry_run,
                project,
                actor,
                planfile_runner,
                prompt_runner,
            )

        if executor_kind == "llm":
            raw_provider = str((ticket.get("inputs") or {}).get("provider") or "").strip().lower()
            if raw_provider == "gitev":
                return _handle_gitev_queue_ticket(ticket, ticket_id, project, dry_run)
            if not dry_run:
                llm_req = ticket_llm_request(ticket)
                if not isinstance(llm_req, dict) and raw_provider:
                    llm_req = {"provider": raw_provider, "prompt": ""}
                if isinstance(llm_req, dict):
                    if raw_provider == "opencode":
                        _apply_opencode_resume_session(ticket, llm_req)
                    if denial := llm_request_transport_denial(llm_req, project):
                        return QueueRunResult(
                            status="infrastructure_error",
                            ticket_id=ticket_id,
                            executor_kind=executor_kind,
                            message=denial,
                            exit_code=1,
                            stderr=denial,
                            autopilot_blocked=True,
                        )

        if executor_kind == "llm" and (
            gap := _duplication_scope_gap(ticket) or _llm_completion_scope_gap(ticket)
        ):
            if not dry_run:
                planfile_lifecycle_command(
                    project,
                    ["ticket", "block", ticket_id, "--reason", gap],
                    runner=planfile_runner,
                )
            return QueueRunResult(
                status="waiting_input", ticket_id=ticket_id,
                executor_kind=executor_kind, message=gap,
                autopilot_blocked=True,
            )

        resolved_action, action_result = _resolve_action_or_result(
            ticket=ticket,
            ticket_id=ticket_id,
            executor_kind=executor_kind,
            interactive=interactive,
            dry_run=dry_run,
            project=project,
            planfile_runner=planfile_runner,
        )
        if action_result is not None:
            return action_result
        assert resolved_action is not None

        if (executor_kind == "llm" and isinstance(resolved_action, dict)
                and str(resolved_action.get("provider") or "").strip().lower() == "opencode"):
            _apply_opencode_resume_session(ticket, resolved_action)

        if dry_run:
            return _handle_dry_run(ticket_id, executor_kind, resolved_action)

        if (executor_kind == "llm" and llm_runner is run_llm_request
                and str(resolved_action.get("provider") or "").strip().lower() != "opencode"):
            available, preflight_message = preflight_llm_request(project)
            if not available:
                message = preflight_message or "Central SubLLM route preflight failed"
                return QueueRunResult(
                    status="infrastructure_error",
                    ticket_id=ticket_id,
                    executor_kind=executor_kind,
                    message=message,
                    exit_code=1,
                    stderr=message,
                )

        claimed = _claim_and_start(project, ticket, ticket_id, actor, planfile_runner)
        if claimed:
            return claimed

    expects_edits = _ticket_expects_edits(ticket)
    before = _snapshot_declared_files(project, ticket) if expects_edits else {}
    resolved_action, use_patch_mode = _prepare_action_for_patch_mode(
        executor_kind, expects_edits, ticket, resolved_action,
    )

    recording = None
    if use_patch_mode:
        from koru.queue.repair_recording import RepairRecordingSession

        # Best-effort at this stage: a missing store never blocks the queue,
        # but every model call of a recorded run is persisted as an attempt.
        recording = RepairRecordingSession.begin(project, ticket, actor)
        if recording is not None:
            llm_runner = recording.wrap_llm(llm_runner)

    if use_patch_mode and (denial := _pre_llm_contract_denial(project, ticket, actor)):
        # The contract is checked before the model ever sees a prompt: an
        # actor outside its box must not spend an LLM run finding out.
        planfile_lifecycle_command(
            project,
            ["ticket", "block", ticket_id, "--reason", f"FAIL: [policy_denied] {denial}"],
            runner=planfile_runner,
        )
        return QueueRunResult(
            status="failed",
            ticket_id=ticket_id,
            executor_kind=executor_kind,
            message=denial,
            exit_code=1,
            stdout="",
            stderr=denial,
        )

    result, action_label = _execute_action(
        executor_kind,
        resolved_action,
        project,
        ticket_id,
        api_runner,
        llm_runner,
        shell_runner,
        taskand_runner,
    )


    result, patch_outcome, patch_evidence = _apply_patch_step(
        project,
        result,
        ticket,
        resolved_action,
        llm_runner,
        shell_runner,
        use_patch_mode,
        actor=actor,
    )
    if recording is not None:
        recording.finish(result, patch_outcome)

    verification_error = _compute_verification_error(
        project,
        ticket,
        use_patch_mode,
        result,
        patch_outcome,
        patch_evidence,
        expects_edits,
        before,
    )

    with queue_runner_lock(project):
        return _finalize_ticket(
            project,
            ticket,
            ticket_id,
            executor_kind,
            result,
            action_label,
            actor,
            planfile_runner,
            verification_error,
        )


def run_next_planfile_task(
    *,
    project: Path,
    actor: str = "koru-shell",
    dry_run: bool = False,
    queue_name: str | None = None,
    target_ticket_id: str | None = None,
    interactive: bool = False,
    planfile_runner: Callable[[list[str], Path], CommandResult] = run_process,
    shell_runner: Callable[[str, Path], CommandResult] = run_shell_command,
    api_runner: Callable[[dict[str, any], Path], CommandResult] = run_api_request,
    llm_runner: Callable[[dict[str, any], Path], CommandResult] = run_llm_request,
    taskand_runner: Callable[[dict[str, any], Path], CommandResult] = run_taskand_request,
    prompt_runner: Callable[[str, str], str | None] = default_human_prompt,
) -> QueueRunResult:
    from koru.bounded_contexts.planfile_queue.application import PlanfileQueueCommandService
    from koru.bounded_contexts.planfile_queue.commands import RunNextPlanfileTaskCommand
    from koru.cqrs import runtime_for_project

    return PlanfileQueueCommandService(runtime=runtime_for_project(project)).run_next_task(
        RunNextPlanfileTaskCommand(
            project=project,
            actor=actor,
            dry_run=dry_run,
            queue_name=queue_name,
            target_ticket_id=target_ticket_id,
            interactive=interactive,
            planfile_runner=planfile_runner,
            shell_runner=shell_runner,
            api_runner=api_runner,
            llm_runner=llm_runner,
            taskand_runner=taskand_runner,
            prompt_runner=prompt_runner,
        )
    )



SUCCESS_QUEUE_STATUSES = frozenset({"completed", "idle", "waiting_input", "dry_run"})


def queue_run_exit_success(status: str) -> bool:
    """Whether a queue run outcome maps to exit code 0 (``koru --queue`` contract)."""
    return status in SUCCESS_QUEUE_STATUSES


def run_queue_single_shot(
    *,
    project: Path,
    ticket_id: str,
    mode: str = "apply",
    actor: str | None = None,
    queue_name: str | None = None,
) -> QueueRunResult:
    """Run one targeted ticket via the same entrypoint as ``koru --queue`` single mode.

    Non-CLI callers (the MCP ``koru_run_ticket`` tool) go through here so a
    headless run executes exactly what the CLI single mode executes:
    :func:`run_next_planfile_task` with ``target_ticket_id`` set and the
    default runner set. ``mode="dry"`` maps to ``dry_run=True``
    (``--dry-run`` parity); *actor* / *queue_name* mirror the CLI flags.
    """
    return run_next_planfile_task(
        project=project,
        actor=actor or "koru-shell",
        dry_run=(mode == "dry"),
        queue_name=queue_name,
        target_ticket_id=ticket_id,
        interactive=False,
    )
