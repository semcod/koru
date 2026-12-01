"""Tests for verified TellMesh consumer profile loading in Koru."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from koru.tellmesh_profile import (
    FILE_ENV,
    PIN_ENV,
    PROFILE_SCHEMA,
    load_koru_model_profile,
    ordered_koru_models,
    resolve_koru_model_env,
)


def _sample_profile() -> dict:
    return {
        "schema": PROFILE_SCHEMA,
        "catalog_sha256": "c" * 64,
        "target": "koru",
        "executors": ["agy", "claude", "agy", "subllm-aider", "bad exe!"],
        "models_by_executor": {
            "agy": ["gemini-4-neon-high", "bad model!", "gemini-4-hydrogen-medium"],
            "claude": ["claude-sonnet-5", "gemini-4-neon-high"],
            "subllm-aider": ["qwen/qwen3-coder-next", "glm-5.3-flash"],
        },
    }


def test_load_koru_model_profile_fail_closed(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv(FILE_ENV, raising=False)
    monkeypatch.delenv(PIN_ENV, raising=False)
    assert load_koru_model_profile() is None
    assert load_koru_model_profile(tmp_path / "missing.json") is None

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{broken", encoding="utf-8")
    assert load_koru_model_profile(bad_json) is None

    wrong_schema = tmp_path / "wrong.json"
    wrong_schema.write_text(json.dumps({"schema": "other/v1", "executors": ["agy"]}), encoding="utf-8")
    assert load_koru_model_profile(wrong_schema) is None

    real_file = tmp_path / "real.json"
    real_file.write_text(json.dumps(_sample_profile()), encoding="utf-8")
    symlink_file = tmp_path / "link.json"
    symlink_file.symlink_to(real_file)
    assert load_koru_model_profile(symlink_file) is None

    assert load_koru_model_profile(real_file, expected_sha256="bad-digest") is None
    assert load_koru_model_profile(real_file, expected_sha256="0" * 64) is None


def test_ordered_koru_models_and_resolve_env(tmp_path: Path) -> None:
    path = tmp_path / "koru-profile.json"
    raw = json.dumps(_sample_profile()).encode("utf-8")
    path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()

    profile = load_koru_model_profile(path, expected_sha256=digest)
    assert profile is not None
    assert profile["executors"] == ["agy", "claude", "subllm-aider"]
    assert ordered_koru_models(profile) == [
        "gemini-4-neon-high",
        "gemini-4-hydrogen-medium",
        "claude-sonnet-5",
        "qwen/qwen3-coder-next",
        "glm-5.3-flash",
    ]

    resolved = resolve_koru_model_env({FILE_ENV: str(path), PIN_ENV: digest})
    assert resolved["OPENAI_API_BASE"] == "http://127.0.0.1:11439/v1"
    assert resolved["KORU_TELLMESH_DEFAULT_MODEL"] == "gemini-4-neon-high"
    assert resolved["KORU_TELLMESH_EXECUTORS"] == "agy,claude,subllm-aider"
    assert resolved["KORU_TELLMESH_MODELS"].startswith("gemini-4-neon-high,gemini-4-hydrogen-medium")

    preserved = resolve_koru_model_env(
        {FILE_ENV: str(path), PIN_ENV: digest, "OPENAI_API_BASE": "http://127.0.0.1:11435/v1"}
    )
    assert preserved["OPENAI_API_BASE"] == "http://127.0.0.1:11435/v1"
