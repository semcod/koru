"""High-level router and daily benchmark campaign runner."""
from __future__ import annotations

import tempfile
from collections.abc import Mapping
from pathlib import Path

from .routing.classifier import classify_task
from .routing.contracts import Candidate, Decision, Task
from .routing.ledger import (
    claim_daily_campaign,
    complete_daily_campaign,
    current_local_day,
    get_latest_daily_probes,
    record_probe,
)
from dataclasses import replace

from .routing.probes import get_default_candidates, run_deterministic_ruff_probe
from .routing.ranking import rank_candidates
from .routing.uribench_client import consult_uribench


def get_benchmark_db_path(project_root: Path | None = None) -> Path:
    """Resolve the SQLite database path for benchmark campaigns."""
    if project_root:
        return project_root.resolve() / ".planfile" / "benchmark.sqlite"
    return Path.home() / ".koru" / "benchmark.sqlite"


def resolve_task_route(
    task: Mapping | Task,
    project_root: Path | None = None,
    explicit_choice: str | None = None,
    candidates: list[Candidate] | None = None,
    *,
    objective: str = "quality_first",
    use_uribench: bool = True,
    uribench_url: str | None = None,
) -> Decision:
    """Classify task and rank candidates using verified benchmark evidence and UriBench SSOT."""
    classified = task if isinstance(task, Task) else classify_task(task)
    db_path = get_benchmark_db_path(project_root)
    day = current_local_day()
    evidence = get_latest_daily_probes(db_path, day)
    cands = candidates or get_default_candidates()

    ub = (
        consult_uribench(
            classified,
            raw_task=task if isinstance(task, Mapping) else None,
            objective=objective,
            uribench_url=uribench_url,
        )
        if use_uribench
        else None
    )
    anom_info = (ub or {}).get("anomaly") or {}
    rec_info = (ub or {}).get("recommendation") or {}
    anom_cls = anom_info.get("anomaly_class")
    paradigm = rec_info.get("recommended_paradigm")
    chain = tuple(rec_info.get("escalation_chain") or ())
    ev_uris = tuple(rec_info.get("evidence_uris") or ())
    halt = bool(anom_info.get("fail_closed_halt"))

    if halt and not explicit_choice:
        return Decision(
            candidate=None,
            task=classified,
            reason="uribench_fail_closed_env_halt",
            evidence_date=day if evidence else None,
            samples=0,
            low_confidence=False,
            objective=objective,
            anomaly_class=anom_cls,
            paradigm=None,
            escalation_chain=chain,
            fail_closed_halt=True,
            uribench_evidence_uris=ev_uris,
        )

    decision = rank_candidates(
        task=classified,
        candidates=cands,
        evidence=evidence,
        explicit_choice=explicit_choice,
        evidence_date=day if evidence else None,
        objective=objective,
    )
    if ub is None:
        return decision
    return replace(
        decision,
        objective=objective,
        anomaly_class=anom_cls,
        paradigm=paradigm,
        escalation_chain=chain,
        fail_closed_halt=halt,
        uribench_evidence_uris=ev_uris,
    )


def run_daily_benchmark_campaign(
    project_root: Path | None = None,
    force: bool = False,
) -> dict[str, object]:
    """Execute the daily verified benchmark campaign (AC-02, AC-03).

    Ensures only one run per local day under concurrent timer/CLI invocations,
    unless `force=True`. Records verified outcomes into SQLite.
    """
    db_path = get_benchmark_db_path(project_root)
    day = current_local_day()

    if not force:
        claimed, claim_id = claim_daily_campaign(db_path, day=day)
        if not claimed:
            probes = get_latest_daily_probes(db_path, day=day)
            return {
                "status": "already_run_today",
                "day": day,
                "message": "Daily benchmark campaign already executed or running for today.",
                "probes": {k: p.status for k, p in probes.items()},
            }
    else:
        claim_id = "forced"

    # Execute isolated probes
    probe_results: dict[str, object] = {}
    with tempfile.TemporaryDirectory(prefix="koru-benchmark-") as tmp_dir:
        tmp_path = Path(tmp_dir)
        # Deterministic ruff probe
        ruff_result = run_deterministic_ruff_probe(tmp_path)
        record_probe(db_path, day, "deterministic-ruff", "simple:ruff", ruff_result)
        probe_results["deterministic-ruff:simple:ruff"] = {
            "status": ruff_result.status,
            "duration_ms": ruff_result.duration_ms,
            "validator_digest": ruff_result.validator_digest,
            "detail": ruff_result.detail,
        }

    complete_daily_campaign(db_path, day=day, claim_token=claim_id, status="completed")
    return {
        "status": "completed",
        "day": day,
        "results": probe_results,
    }
