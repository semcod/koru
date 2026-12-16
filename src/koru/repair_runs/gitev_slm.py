"""Opt-in GitEv input for one repair attempt.

Call prepare_slice immediately before each dispatch. Only the small observation
enters the broker. The caller owns provider routing, execution and validation.
An older GitEv installation leaves all other Koru capabilities usable.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .context_broker import ContextBroker, ContextSnapshot, FactRequest
from .lifecycle import CONTEXT_READY, CONTEXT_REQUIRED, CREATED, MODEL_RUNNING, PROBE_REQUIRED
from .models import RepairFact, stable_hash
from .store import RepairRunStore, UnknownRun

SCHEMA = "koru.gitev.slice/v1"
SOURCE = "gitev.slm.verified_request"


@dataclass(frozen=True)
class SliceInput:
    """One ephemeral message array and the identity of its observed input."""

    request_id: str
    fact: FactRequest
    context_hash: str
    messages: list[dict[str, str]] = field(repr=False)


def _read(root: Path, bundle: Path, pin: str, urn: str) -> tuple[dict[str, Any], list[dict[str, str]]]:
    try:
        from gitev.slm import verified_request
    except ImportError as exc:
        raise RuntimeError("GitEv with gitev.slm.verified_request is required for this adapter") from exc
    return verified_request(root, bundle, pin, urn)


def prepare_slice(
    store: RepairRunStore,
    run_id: str,
    *,
    bundle: Path,
    pin: str,
    urn: str,
) -> SliceInput:
    """Verify one live slice, then deliver only its prompt, never a sibling's context.

    The controller must supply a trusted plan pin bound to this run. A stored
    fact is evidence of an earlier observation and cannot replace a live read.
    """
    run = store.get_run(run_id)
    if run is None:
        raise UnknownRun(run_id)
    root = Path(run.project_root)
    if run.status not in {CREATED, CONTEXT_REQUIRED, CONTEXT_READY, PROBE_REQUIRED, MODEL_RUNNING}:
        raise ValueError("expected an active repair run awaiting model input")
    if not root.is_absolute():
        raise ValueError("expected an active repair run with an absolute project root")

    job, messages = _read(root, bundle, pin, urn)
    if job["urn"] != urn:
        raise ValueError("unexpected GitEv slice")
    key = stable_hash([pin, urn])
    request = FactRequest(SCHEMA, key)
    value = {
        "plan_pin": pin,
        "slice_urn": urn,
        "request_id": job["id"],
        "message_bytes": job["bytes"],
        "has_guidance": bool(job.get("guidance")),
        "unit_cases": len(job["tests"]["unit"]),
        "e2e_cases": len(job["tests"]["e2e"]),
        "full_suite_required": True,
        "publication_authorized": False,
    }

    def observe(observed_run: str, observed_key: str) -> RepairFact:
        if observed_run != run_id or observed_key != key:
            raise ValueError("unexpected repair fact request")
        return RepairFact.observed(
            run_id, schema_id=SCHEMA, fact_key=key, value=value, source=SOURCE,
        )

    snapshot = ContextBroker(store, {SCHEMA: observe}).ensure(run, [request])
    if not isinstance(snapshot, ContextSnapshot):
        raise ValueError("missing GitEv slice observation")
    matching = [
        f for f in snapshot.facts if f["fact_schema"] == SCHEMA and f["key"] == key
    ]
    if (
        len(matching) != 1
        or matching[0]["hash"] != stable_hash(value)
        or matching[0]["value"] != value
        or matching[0]["source"]["capability"] != SOURCE
    ):
        raise ValueError("conflicting GitEv slice observation")
    return SliceInput(job["id"], request, snapshot.hash, messages)
