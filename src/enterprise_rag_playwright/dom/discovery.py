from __future__ import annotations

from pathlib import Path
from urllib.parse import urljoin, urlparse

import orjson
import yaml


def load_seed_urls(seed_file: Path | None, base_url: str) -> list[str]:
    if not seed_file or not seed_file.exists():
        return []
    text = seed_file.read_text(encoding="utf-8").strip()
    if not text:
        return []
    if seed_file.suffix.lower() == ".json":
        payload = orjson.loads(text.encode("utf-8"))
        items = payload.get("seed_urls", payload if isinstance(payload, list) else [])
    elif seed_file.suffix.lower() in {".yaml", ".yml"}:
        payload = yaml.safe_load(text) or {}
        items = payload.get("seed_urls", payload if isinstance(payload, list) else [])
    else:
        items = [line.strip() for line in text.splitlines() if line.strip()]

    parsed = urlparse(base_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    results: list[str] = []
    for item in items:
        absolute = urljoin(origin, item)
        if absolute.startswith(origin):
            results.append(absolute)
    return results


def load_click_plan(click_plan_file: Path | None) -> list[dict]:
    if not click_plan_file or not click_plan_file.exists():
        return []
    text = click_plan_file.read_text(encoding="utf-8").strip()
    if not text:
        return []
    if click_plan_file.suffix.lower() == ".json":
        payload = orjson.loads(text.encode("utf-8"))
    else:
        payload = yaml.safe_load(text)
    if isinstance(payload, dict):
        return payload.get("plans", [])
    if isinstance(payload, list):
        return payload
    return []
