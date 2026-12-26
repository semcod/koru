"""Verify compiled wellmanifest/registry Policy DSL projections for semcod/koru."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def _verify_projection(proj_path: Path) -> dict:
    meta_path = Path(f"{proj_path}.meta.json")
    assert proj_path.is_file() and not proj_path.is_symlink()
    assert meta_path.is_file() and not meta_path.is_symlink()
    raw = proj_path.read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if doc.get("authority") != "catalog_only_no_execution_grant" or doc.get("grants_execution_authority") is not False:
        raise ValueError("REG-AUTH-001: projection cannot grant execution authority")
    actual_sha = f"sha256:{hashlib.sha256(raw).hexdigest()}"
    if meta.get("artifactSha256") != actual_sha:
        raise ValueError(f"REG-DRIFT-001: artifactSha256 mismatch ({meta.get('artifactSha256')} != {actual_sha})")
    if meta.get("specSha256") != doc.get("spec_sha256"):
        raise ValueError("REG-DRIFT-002: specSha256 mismatch")
    return doc


def test_koru_ai_tools_and_interfaces_parity() -> None:
    gen = ROOT / "src" / "registry" / "generated"
    assert (gen / "ai-tools-registry.toon").is_file()

    tools_doc = _verify_projection(gen / "ai-tools-registry.json")
    iface_doc = _verify_projection(gen / "koru-interfaces.json")

    tools_src = yaml.safe_load((ROOT / "docs" / "ai-tool-registry-2026.yaml").read_text(encoding="utf-8"))
    iface_path = ROOT / "docs" / "interfaces" / "koru-interface-registry.yaml"
    iface_src = yaml.safe_load(iface_path.read_text(encoding="utf-8"))

    assert sorted(e["id"] for e in tools_doc["entries"]) == sorted(t["id"] for t in tools_src["tools"])
    assert sorted(e["id"] for e in iface_doc["entries"]) == sorted(i["id"] for i in iface_src["interfaces"])


def test_koru_projection_rejects_tamper_and_authority(tmp_path: Path) -> None:
    src_proj = ROOT / "src" / "registry" / "generated" / "ai-tools-registry.json"
    dst_proj = tmp_path / "ai-tools-registry.json"
    shutil.copy2(src_proj, dst_proj)
    shutil.copy2(Path(f"{src_proj}.meta.json"), Path(f"{dst_proj}.meta.json"))

    dst_proj.write_bytes(dst_proj.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="REG-DRIFT-001"):
        _verify_projection(dst_proj)

    doc = json.loads(src_proj.read_text(encoding="utf-8"))
    doc["grants_execution_authority"] = True
    dst_proj.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="REG-AUTH-001"):
        _verify_projection(dst_proj)
