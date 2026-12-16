"""Loopback-only Ollama selector. Models see counters, never files or commands."""

from __future__ import annotations

import http.client
import json
import re

MAX_PARAMETERS = 8_000_000_000
MAX_REPLY = 1024 * 1024
MAX_CANDIDATES = 12


def post(route: str, data: dict) -> dict:
    """Request a bounded JSON object from the loopback daemon without redirects."""
    client = http.client.HTTPConnection("127.0.0.1", 11434, timeout=90)
    try:
        client.request("POST", route, json.dumps(data), {"Content-Type": "application/json"})
        response = client.getresponse()
        if response.status != 200:
            raise ValueError(f"Ollama returned HTTP {response.status}")
        raw = response.read(MAX_REPLY + 1)
        if len(raw) > MAX_REPLY:
            raise ValueError("Ollama response too large")
        result = json.loads(raw)
        if not isinstance(result, dict):
            raise ValueError("Invalid Ollama response")
        return result
    finally:
        client.close()


def inspect_model(model: str) -> int:
    """Verify local completion support and the exact model parameter count."""
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/-]{0,96}(:[a-zA-Z0-9._-]{1,48})?", model):
        raise ValueError("Expected an installed Ollama model name")
    info = post("/api/show", {"model": model})
    if info.get("remote_host") or info.get("remote_model") or "cloud" in model.lower():
        raise ValueError("Only local models are eligible")
    count = info.get("model_info", {}).get("general.parameter_count")
    if type(count) is not int or not 0 < count <= MAX_PARAMETERS:
        raise ValueError("Expected a verified parameter count of at most 8,000,000,000")
    if "completion" not in info.get("capabilities", []):
        raise ValueError("Model cannot generate text")
    return count


def select(model: str, candidates: list[dict]) -> int:
    """Return one observed index. Even valid JSON cannot introduce another action."""
    if not 0 < len(candidates) <= MAX_CANDIDATES:
        raise ValueError("Invalid candidate count")
    items = [{"id": i, "category": row["category"], "metrics": row["counters"]} for i, row in enumerate(candidates)]
    content = json.dumps(items, separators=(",", ":"), allow_nan=False)
    if len(content) > 3072:
        raise ValueError("Evidence budget exceeded")
    response = post(
        "/api/chat",
        {
            "model": model,
            "stream": False,
            "think": False,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Choose the first software maintenance task. Prefer confirmed failures, "
                        "then complexity risks, then candidates requiring review. Return its id."
                    ),
                },
                {"role": "user", "content": content},
            ],
            "format": {
                "type": "object",
                "properties": {"id": {"type": "integer", "enum": list(range(len(items)))}},
                "required": ["id"],
                "additionalProperties": False,
            },
            "options": {"temperature": 0, "num_ctx": 2048, "num_predict": 32},
        },
    )
    if response.get("done") is not True or response.get("model") != model:
        raise ValueError("Incomplete or mismatched inference")
    choice = json.loads(response["message"]["content"])
    if not isinstance(choice, dict) or set(choice) != {"id"}:
        raise ValueError("Invalid selection")
    index = choice["id"]
    if type(index) is not int or not 0 <= index < len(items):
        raise ValueError("Unobserved selection")
    return index


def prioritize(model: str, candidates: list[dict]) -> int:
    """Compare small batches, preserving original indices in each round."""
    pool = list(range(len(candidates)))
    if not pool:
        raise ValueError("No candidates")
    while len(pool) > MAX_CANDIDATES:
        winners = []
        for offset in range(0, len(pool), MAX_CANDIDATES):
            batch = pool[offset : offset + MAX_CANDIDATES]
            winner = select(model, [candidates[i] for i in batch]) if len(batch) > 1 else 0
            winners.append(batch[winner])
        pool = winners
    return pool[select(model, [candidates[i] for i in pool])]
