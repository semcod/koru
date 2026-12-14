"""Fail-closed loopback HTTP / local SSOT client for UriBench anomaly strategy routing."""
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
DEFAULT_URIBENCH_ROOT = Path("/home/tom/github/uri-pot/uribench")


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
    return {
        "schema": "wellmanifest.uribench/recommend-response/v1",
        "authority": "recommendation_only_not_execution_grant",
        "grants_execution_authority": False,
        "anomaly": cls_res,
        "recommendation": rec,
    }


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
        try:
            resp = _post_json(f"{base}/v1/recommend", payload, timeout=timeout)
            if isinstance(resp, dict) and "anomaly" in resp and "recommendation" in resp:
                return resp
        except (OSError, URLError, ValueError):
            pass
    root = Path(uribench_root or os.environ.get("URIBENCH_ROOT") or DEFAULT_URIBENCH_ROOT)
    return _local_consult(payload, root)


def record_execution_to_uribench(
    record: dict[str, Any],
    *,
    uribench_url: str | None = None,
    uribench_root: Path | None = None,
    timeout: float = 3.0,
) -> dict[str, Any] | None:
    """Send verified execution outcome (`uribench.execution-record/v1`) to UriBench SSOT."""
    payload = {"schema": "uribench.execution-record/v1", **record}
    raw_url = uribench_url if uribench_url is not None else os.environ.get("URIBENCH_URL", DEFAULT_URIBENCH_URL)
    base = validate_loopback_url(raw_url)
    if base:
        try:
            return _post_json(f"{base}/v1/executions", payload, timeout=timeout)
        except (OSError, URLError, ValueError):
            pass
    root = Path(uribench_root or os.environ.get("URIBENCH_ROOT") or DEFAULT_URIBENCH_ROOT)
    if not root.is_dir() and not _importable_uribench():
        return None
    try:
        from uribench import registry
        return registry.record_execution_record(root, payload)
    except Exception:  # noqa: BLE001
        return None
