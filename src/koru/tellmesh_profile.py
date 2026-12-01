"""Fail-closed TellMesh `tellmesh.consumer-profile/v1` loader for Koru."""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from collections.abc import Mapping
from pathlib import Path
from typing import Any

PROFILE_SCHEMA = "tellmesh.consumer-profile/v1"
FILE_ENV = "KORU_TELLMESH_PROFILE_FILE"
PIN_ENV = "KORU_TELLMESH_PROFILE_SHA256"
DEFAULT_OPENAI_API_BASE = "http://127.0.0.1:11439/v1"
MAX_PROFILE_BYTES = 1_048_576

_SHA256_RE = re.compile(r"^[a-f0-9]{64}$")
_MODEL_SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
_EXECUTOR_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def _read_regular_bytes(path: Path) -> bytes | None:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(str(path), flags)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_PROFILE_BYTES:
            return None
        raw = os.read(fd, MAX_PROFILE_BYTES + 1)
        if len(raw) > MAX_PROFILE_BYTES:
            return None
        return raw
    finally:
        os.close(fd)


def load_koru_model_profile(
    profile_path: str | Path | None = None,
    expected_sha256: str | None = None,
    *,
    env: Mapping[str, str] | None = None,
) -> dict[str, Any] | None:
    """Load, verify SHA-256 pin if provided, and normalize a Koru TellMesh profile."""
    source_env = os.environ if env is None else env
    raw_path = (
        str(profile_path)
        if profile_path is not None
        else str(source_env.get(FILE_ENV, "")).strip()
    )
    if not raw_path:
        return None

    raw_pin = (
        expected_sha256
        if expected_sha256 is not None
        else str(source_env.get(PIN_ENV, ""))
    )
    pin = raw_pin.strip().lower()
    if pin and not _SHA256_RE.fullmatch(pin):
        return None

    raw_bytes = _read_regular_bytes(Path(raw_path))
    if raw_bytes is None:
        return None
    if pin and hashlib.sha256(raw_bytes).hexdigest() != pin:
        return None

    try:
        payload = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict) or payload.get("schema") != PROFILE_SCHEMA:
        return None

    raw_executors = payload.get("executors")
    if not isinstance(raw_executors, list):
        return None

    executors: list[str] = []
    seen_executors: set[str] = set()
    for item in raw_executors:
        if not isinstance(item, str):
            continue
        exe = item.strip().lower()
        if _EXECUTOR_RE.fullmatch(exe) and exe not in seen_executors:
            executors.append(exe)
            seen_executors.add(exe)

    raw_models = payload.get("models_by_executor", {})
    if not isinstance(raw_models, dict):
        return None
    models_by_executor: dict[str, list[str]] = {}
    for exe in executors:
        entries = raw_models.get(exe, [])
        if not isinstance(entries, list):
            continue
        cleaned: list[str] = []
        seen_models: set[str] = set()
        for raw_model in entries:
            if not isinstance(raw_model, str):
                continue
            slug = raw_model.strip()
            if _MODEL_SLUG_RE.fullmatch(slug) and slug not in seen_models:
                cleaned.append(slug)
                seen_models.add(slug)
        if cleaned:
            models_by_executor[exe] = cleaned

    return {
        "schema": PROFILE_SCHEMA,
        "catalog_sha256": payload.get("catalog_sha256", ""),
        "target": payload.get("target", ""),
        "executors": executors,
        "models_by_executor": models_by_executor,
    }


def ordered_koru_models(profile: Mapping[str, Any] | None) -> list[str]:
    """Return deduplicated model identifiers ordered by executor priority."""
    if not isinstance(profile, Mapping):
        return []
    executors = profile.get("executors", [])
    models_map = profile.get("models_by_executor", {})
    if not isinstance(executors, list) or not isinstance(models_map, Mapping):
        return []
    ordered: list[str] = []
    seen: set[str] = set()
    for exe in executors:
        entries = models_map.get(exe, [])
        if not isinstance(entries, list):
            continue
        for item in entries:
            if isinstance(item, str) and item and item not in seen:
                ordered.append(item)
                seen.add(item)
    return ordered


def resolve_koru_model_env(
    env: Mapping[str, str] | None = None,
    *,
    profile_path: str | Path | None = None,
    expected_sha256: str | None = None,
    default_api_base: str = DEFAULT_OPENAI_API_BASE,
) -> dict[str, str]:
    """Build Koru environment overrides from a verified TellMesh consumer profile."""
    merged = dict(os.environ if env is None else env)
    profile = load_koru_model_profile(profile_path, expected_sha256, env=merged)
    if profile is None:
        return merged

    if not merged.get("OPENAI_API_BASE") and default_api_base:
        merged["OPENAI_API_BASE"] = default_api_base
    if profile["executors"]:
        merged["KORU_TELLMESH_EXECUTORS"] = ",".join(profile["executors"])
    models = ordered_koru_models(profile)
    if models:
        merged["KORU_TELLMESH_DEFAULT_MODEL"] = models[0]
        merged["KORU_TELLMESH_MODELS"] = ",".join(models)
    return merged
