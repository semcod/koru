"""Turn a UriBench binding result into routing evidence.

The contract is ``wellmanifest.uribench/binding-result/v1`` of wellmanifest/uribench. Its ``assess`` decides whether
a run counts for exact conditions; here only an eligible result for the expected conditions and model becomes a
verified probe. Evidence orders candidates. It never grants execution.
"""
from __future__ import annotations

import math
import re
from collections.abc import Mapping
from typing import Any

from .contracts import ProbeResult

RESULT_SCHEMA = "wellmanifest.uribench/binding-result/v1"
RESULT_AUTHORITY = "observation_only_no_execution_grant"
_DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
_FIELDS = {
    "schema", "authority", "grants_execution_authority", "status", "detail", "record_digest",
    "conditions_digest", "model", "quality_score", "cost_usd",
}


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _refuse(reason: str) -> ValueError:
    return ValueError(f"URIBENCH_INVALID_BINDING_RESULT: {reason}")


def probe_from_binding_result(
    result: Any, *, model: str, conditions_digest: str, duration_ms: int = 0
) -> ProbeResult:
    """Return a verified probe, or an ``unproven`` one that ranks like a candidate without a probe.

    ``conditions_digest`` comes from the caller that defined the benchmark, not from the result.
    """
    if not isinstance(result, Mapping) or set(result) != _FIELDS or result["schema"] != RESULT_SCHEMA:
        raise _refuse("wrong fields or schema")
    if result["authority"] != RESULT_AUTHORITY or result["grants_execution_authority"] is not False:
        raise _refuse("a benchmark result cannot grant authority")
    for name in ("record_digest", "conditions_digest"):
        if not isinstance(result[name], str) or not _DIGEST.fullmatch(result[name]):
            raise _refuse(f"{name} must be a SHA-256 digest")
    if result["conditions_digest"] != conditions_digest:
        raise _refuse("the result belongs to other conditions")
    if result["status"] != "eligible":
        detail = f"{result['status']}: {result['detail']}" if result["detail"] else str(result["status"])
        return ProbeResult(status="unproven", duration_ms=duration_ms, detail=detail)
    identity = result["model"]
    if (
        not isinstance(identity, Mapping)
        or not (identity.get("requested") == identity.get("answered") == model)
        or not isinstance(identity.get("installed_digest"), str)
        or not _DIGEST.fullmatch(identity["installed_digest"])
    ):
        raise _refuse("the result does not identify the expected model")
    if not _number(result["quality_score"]) or not _number(result["cost_usd"]) or result["cost_usd"] < 0:
        raise _refuse("an eligible result needs a quality score and a cost")
    return ProbeResult(
        status="verified",
        duration_ms=duration_ms,
        validator_digest=result["record_digest"],
        cost=float(result["cost_usd"]),
        detail=f"bound benchmark, model {identity['installed_digest'][:19]}",
        quality_score=float(result["quality_score"]),
    )
