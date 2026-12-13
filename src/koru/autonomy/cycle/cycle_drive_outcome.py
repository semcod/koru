"""Apply autopilot drive side-effects after a single client drive attempt."""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from koru.autonomous_submit_strategy import record_submit_drive_outcome, risky_paste_winner
from koru.autonomy.autopilot_status import parse_autopilot_status
from koru.autonomy.cycle.cycle_common import _queue_loop_waiting_ticket_label
from koru.autonomy.cycle.cycle_drive_retry import (
    _drive_failure_signature,
    _log_autopilot_result,
    _update_autopilot_state,
)
from koru.autonomy.state import AutoloopState
from koru.queue import QueueLoopResult


def _apply_shell_finalization(
    *, project: Path, ticket_id: str, reply: dict[str, Any], ok: bool,
    decision_kind: str | None, autopilot_ide: str,
    cycle_telemetry: dict[str, Any], _hp: Callable[..., Any],
) -> str:
    """Route finalization without allowing its failure to interrupt observability."""
    try:
        from koru.autonomy.shell_drive_finalize import (
            finalize_shell_drive_ticket,
            note_provider_exhaustion,
        )

        if ok:
            finalize_action = finalize_shell_drive_ticket(
                project=project,
                autopilot_ide=autopilot_ide,
                ticket_id=ticket_id,
                reply=reply,
                ok=ok,
                decision_kind=decision_kind,
                _hp=_hp,
            )
        else:
            finalize_action = note_provider_exhaustion(
                project=project,
                ticket_id=ticket_id,
                reply=reply,
                _hp=_hp,
            )
        if finalize_action != "skipped":
            cycle_telemetry["shell_drive_finalize"] = finalize_action
        return finalize_action
    except Exception as exc:  # noqa: BLE001 — finalization must never break the cycle
        _hp(f"  shell-drive finalize error: {exc}")
        cycle_telemetry["shell_drive_finalize"] = "verify_failed:finalization_error"
        return "verify_failed:finalization_error"


def _learn_agent_unavailability(
    *,
    autopilot_ide: str,
    reply: dict[str, Any],
    cycle_telemetry: dict[str, Any],
    _hp: Callable[..., Any],
) -> None:
    """Learn agent availability from a failed reply without breaking the cycle."""
    try:
        from koru.agent_availability import learn_unavailability_from_reply

        unavailable = learn_unavailability_from_reply(autopilot_ide, reply)
    except OSError as exc:
        _hp(f"  agent availability registry write failed: {exc}")
        return
    if unavailable is not None:
        cycle_telemetry["agent_unavailability_learned"] = unavailable.reason
        _hp(
            "  → agent marked unavailable: "
            f"ide={unavailable.agent_id} reason={unavailable.reason}"
        )


def apply_autopilot_drive_outcome(
    *,
    project: Path,
    state: AutoloopState,
    queue_result: QueueLoopResult,
    reply: dict[str, Any],
    ok: bool,
    decision_kind: str | None,
    idle_prompt_kind: str | None,
    autopilot_status: str,
    autopilot_ide: str,
    cycle: int,
    cycle_telemetry: dict[str, Any],
    _hp: Callable[..., Any],
) -> tuple[str | None, str | None]:
    """Update loop state, telemetry, and observability after one drive."""
    autopilot_drive_kind = idle_prompt_kind or decision_kind
    autopilot_backend = str(reply.get("backend")) if reply.get("backend") is not None else None
    waiting_ticket = _queue_loop_waiting_ticket_label(queue_result)
    ticket_id = "" if waiting_ticket == "-" else waiting_ticket
    # Capture before finalization can resolve A and advance the queue to B.
    # Failed submissions also belong to this drive, not the last successful one.
    state.last_drive_ticket_id = ticket_id

    if ok:
        state.last_message_sent_ts = time.time()
        state.last_message_sent_ide = autopilot_ide
        state.last_driven_ticket_id = waiting_ticket
        state.last_submit_unverified_ts = 0.0
        state.last_submit_unverified_ticket_id = ""
        if autopilot_backend:
            state.last_driven_backend = autopilot_backend
    elif parse_autopilot_status(autopilot_status).submit_unverified and reply.get("delivered") is True:
        state.last_driven_ticket_id = waiting_ticket
        state.last_submit_unverified_ts = time.time()
        state.last_submit_unverified_ticket_id = waiting_ticket

    if not ok:
        _learn_agent_unavailability(
            autopilot_ide=autopilot_ide,
            reply=reply,
            cycle_telemetry=cycle_telemetry,
            _hp=_hp,
        )

    record_submit_drive_outcome(
        state,
        queue_result=queue_result,
        reply=reply,
        ok=ok,
        autopilot_status=autopilot_status,
        failure_signature=_drive_failure_signature(reply),
    )
    if risky := risky_paste_winner(reply):
        cycle_telemetry["autopilot_risky_paste_winner"] = risky
        _hp(
            "  → risky paste winner detected "
            f"({risky}); next drive will prefer alternate submit strategy"
        )
    state.last_autopilot_status = autopilot_status
    _update_autopilot_state(
        state, ok, decision_kind, autopilot_drive_kind, reply.get("prompt", "")
    )
    finalize_action = _apply_shell_finalization(
        project=project, ticket_id=ticket_id, reply=reply, ok=ok,
        decision_kind=decision_kind, autopilot_ide=autopilot_ide,
        cycle_telemetry=cycle_telemetry, _hp=_hp,
    )
    state.last_verified_drive_ticket_id = ticket_id if finalize_action == "done_verified" else ""
    _log_autopilot_result(ok, queue_result, autopilot_ide, decision_kind, reply, _hp)
    from koru.autonomy.cycle.cycle_orchestrator import _emit_autopilot_observability_outcome

    _emit_autopilot_observability_outcome(
        project=project,
        cycle=cycle,
        queue_result=queue_result,
        reply=reply,
        ok=ok,
        autopilot_status=autopilot_status,
        decision_kind=decision_kind or "",
        autopilot_ide=autopilot_ide,
    )
    return autopilot_backend, autopilot_drive_kind
