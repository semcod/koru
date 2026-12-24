"""Fail-closed loopback HTTP / explicit local SSOT client for UriBench anomaly strategy routing."""
from __future__ import annotations

import ipaddress
import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

DEFAULT_URIBENCH_URL = "http://127.0.0.1:18795"
RECOMMEND_RESPONSE_SCHEMA = "wellmanifest.uribench/recommend-response/v1"
RECOMMEND_AUTHORITY = "recommendation_only_not_execution_grant"
EXECUTION_RECORD_SCHEMA = "uribench.execution-record/v1"
EXECUTION_RECORD_AUTHORITY = "observation_only_no_execution_grant"


def validate_loopback_url(raw_url: str | None) -> str | None:
    """Return canonical loopback URL or raise ValueError on non-loopback targets."""
    clean = str(raw_url or "").strip().rstrip("/")
    if not clean:
        return None
    parsed = urlparse(clean)
    host = (parsed.hostname or "").strip().lower()
    if parsed.scheme not in ("http", "https") or not host:
        raise ValueError(f"Invalid URIBENCH_URL: {raw_url!r}")
    if host == "localhost":
        return clean
    try:
        if ipaddress.ip_address(host).is_loopback:
            return clean
    except ValueError:
        pass
    raise ValueError(f"Refusing non-loopback URIBENCH_URL: {raw_url!r}")


def _resolve_explicit_root(uribench_root: Path | None) -> Path | None:
    """Resolve only an explicitly supplied UriBench root; never guess a machine-local path."""
    if uribench_root is not None:
        return Path(uribench_root)
    env_root = os.environ.get("URIBENCH_ROOT", "").strip()
    if not env_root:
        return None
    return Path(env_root)


def _is_str_sequence(value: Any) -> bool:
    return isinstance(value, (list, tuple)) and all(isinstance(item, str) for item in value)


def validate_recommend_response(resp: Any) -> dict[str, Any]:
    """Validate canonical UriBench recommendation envelope before routing."""
    if not isinstance(resp, dict):
        raise ValueError("URIBENCH_INVALID_ENVELOPE: response must be a JSON object")
    if resp.get("schema") != RECOMMEND_RESPONSE_SCHEMA:
        raise ValueError(
            f"URIBENCH_INVALID_ENVELOPE: expected schema {RECOMMEND_RESPONSE_SCHEMA!r}, got {resp.get('schema')!r}"
        )
    if resp.get("authority") != RECOMMEND_AUTHORITY:
        raise ValueError(
            f"URIBENCH_INVALID_ENVELOPE: expected authority {RECOMMEND_AUTHORITY!r}, got {resp.get('authority')!r}"
        )
    if resp.get("grants_execution_authority") is not False:
        raise ValueError("URIBENCH_INVALID_ENVELOPE: grants_execution_authority must be false")

    anomaly = resp.get("anomaly")
    if not isinstance(anomaly, dict):
        raise ValueError("URIBENCH_INVALID_ENVELOPE: anomaly must be an object")
    anomaly_class = anomaly.get("anomaly_class")
    if not isinstance(anomaly_class, str) or not anomaly_class.strip():
        raise ValueError("URIBENCH_INVALID_ENVELOPE: anomaly.anomaly_class must be a non-empty string")
    if type(anomaly.get("fail_closed_halt")) is not bool:
        raise ValueError("URIBENCH_INVALID_ENVELOPE: anomaly.fail_closed_halt must be a boolean")

    recommendation = resp.get("recommendation")
    if not isinstance(recommendation, dict):
        raise ValueError("URIBENCH_INVALID_ENVELOPE: recommendation must be an object")
    paradigm = recommendation.get("recommended_paradigm")
    if paradigm is not None and (not isinstance(paradigm, str) or not paradigm.strip()):
        raise ValueError("URIBENCH_INVALID_ENVELOPE: recommendation.recommended_paradigm must be null or string")
    for field in ("escalation_chain", "evidence_uris"):
        if field in recommendation and not _is_str_sequence(recommendation[field]):
            raise ValueError(f"URIBENCH_INVALID_ENVELOPE: recommendation.{field} must be a list of strings")
    return resp


def build_execution_record_payload(record: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and enforce canonical execution-record schema and authority without override."""
    if not isinstance(record, Mapping):
        raise ValueError("URIBENCH_INVALID_RECORD: record must be a mapping")
    if "schema" in record and record["schema"] != EXECUTION_RECORD_SCHEMA:
        raise ValueError(
            f"URIBENCH_INVALID_RECORD: schema override forbidden (expected {EXECUTION_RECORD_SCHEMA!r})"
        )
    if "authority" in record and record["authority"] != EXECUTION_RECORD_AUTHORITY:
        raise ValueError(
            f"URIBENCH_INVALID_RECORD: authority override forbidden (expected {EXECUTION_RECORD_AUTHORITY!r})"
        )
    if "grants_execution_authority" in record and record["grants_execution_authority"] is not False:
        raise ValueError("URIBENCH_INVALID_RECORD: grants_execution_authority must be false")
    for required in ("ticket_id", "paradigm", "verdict"):
        val = record.get(required)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"URIBENCH_INVALID_RECORD: {required} must be a non-empty string")
    return {
        **dict(record),
        "schema": EXECUTION_RECORD_SCHEMA,
        "authority": EXECUTION_RECORD_AUTHORITY,
        "grants_execution_authority": False,
    }


def _post_json(url: str, payload: dict[str, Any], timeout: float = 2.5) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _local_consult(payload: dict[str, Any], root: Path) -> dict[str, Any] | None:
    src = root / "src"
    if not root.is_dir() and not _importable_uribench():
        return None
    import sys

    if src.is_dir() and str(src) not in sys.path:
        sys.path.insert(0, str(src))
    try:
        from uribench import anomalies, uri
    except ImportError:
        return None
    cls_res = anomalies.classify_anomaly(
        payload.get("ticket") or {},
        test_cmd=payload.get("test_cmd") or "",
        base_test=payload.get("base_test"),
    )
    anom = cls_res["anomaly_class"]
    obj = payload.get("objective") or "quality_first"
    rec = uri.resolve_uri(
        f"uribench://recommend/query/best?anomaly_class={anom}&objective={obj}",
        uribench_root=root,
    )
    return validate_recommend_response(
        {
            "schema": RECOMMEND_RESPONSE_SCHEMA,
            "authority": RECOMMEND_AUTHORITY,
            "grants_execution_authority": False,
            "anomaly": cls_res,
            "recommendation": rec,
        }
    )


def _importable_uribench() -> bool:
    try:
        import uribench  # noqa: F401
        return True
    except ImportError:
        return False


def _task_to_recommend_payload(task: Any, raw_task: Mapping | None, objective: str) -> dict[str, Any]:
    raw = dict(raw_task) if isinstance(raw_task, Mapping) else {}
    ticket = {
        "id": str(raw.get("id") or raw.get("ticket_id") or getattr(task, "key", "KORU-TASK")),
        "name": str(raw.get("name") or raw.get("title") or getattr(task, "reason", "") or ""),
        "description": str(raw.get("description") or raw.get("_description") or ""),
    }
    test_cmd = str(raw.get("test_command") or raw.get("verify_command") or "")
    if not test_cmd and getattr(task, "kind", None) == "ruff":
        test_cmd = "ruff check"
    base_test = raw.get("base_test") if isinstance(raw.get("base_test"), dict) else None
    return {"ticket": ticket, "test_cmd": test_cmd, "base_test": base_test, "objective": objective}


def consult_uribench(
    task: Any,
    *,
    raw_task: Mapping | None = None,
    objective: str = "quality_first",
    uribench_url: str | None = None,
    uribench_root: Path | None = None,
    timeout: float = 2.5,
) -> dict[str, Any] | None:
    """Query UriBench SSOT for anomaly class, paradigm, and fail-closed halt status."""
    payload = _task_to_recommend_payload(task, raw_task, objective)
    raw_url = uribench_url if uribench_url is not None else os.environ.get("URIBENCH_URL", DEFAULT_URIBENCH_URL)
    base = validate_loopback_url(raw_url)
    if base:
        resp: Any = None
        try:
            resp = _post_json(f"{base}/v1/recommend", payload, timeout=timeout)
        except (OSError, URLError, json.JSONDecodeError):
            resp = None
        if resp is not None:
            return validate_recommend_response(resp)
    root = _resolve_explicit_root(uribench_root)
    if root is None:
        return None
    return _local_consult(payload, root)


def record_execution_to_uribench(
    record: dict[str, Any],
    *,
    uribench_url: str | None = None,
    uribench_root: Path | None = None,
    timeout: float = 3.0,
) -> dict[str, Any] | None:
    """Send verified execution outcome (`uribench.execution-record/v1`) to UriBench SSOT."""
    payload = build_execution_record_payload(record)
    raw_url = uribench_url if uribench_url is not None else os.environ.get("URIBENCH_URL", DEFAULT_URIBENCH_URL)
    base = validate_loopback_url(raw_url)
    if base:
        try:
            return _post_json(f"{base}/v1/executions", payload, timeout=timeout)
        except (OSError, URLError, json.JSONDecodeError):
            pass
    root = _resolve_explicit_root(uribench_root)
    if root is None or (not root.is_dir() and not _importable_uribench()):
        return None
    try:
        from uribench import registry
        return registry.record_execution_record(root, payload)
    except Exception:  # noqa: BLE001
        return None
