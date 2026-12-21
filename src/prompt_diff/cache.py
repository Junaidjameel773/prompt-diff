"""Disk cache for model outputs, one JSON file per completion."""

import contextlib
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from prompt_diff.providers import Provider


def cache_dir() -> Path:
    """Cache location from `PROMPT_DIFF_CACHE_DIR`, default `.prompt-diff/cache`."""
    return Path(os.environ.get("PROMPT_DIFF_CACHE_DIR") or ".prompt-diff/cache")


def cache_key(provider: str, model: str, prompt: str, params: dict[str, Any]) -> str:
    """sha256 of everything that affects the output."""
    blob = json.dumps(
        {"provider": provider, "model": model, "prompt": prompt, "params": params},
        sort_keys=True,
    )
    return hashlib.sha256(blob.encode()).hexdigest()


def cached_complete(
    provider: Provider,
    provider_name: str,
    model: str,
    prompt: str,
    params: dict[str, Any],
    directory: Path | None = None,
) -> str:
    """Return the cached output, calling `provider` only on a miss."""
    directory = directory or cache_dir()
    path = directory / f"{cache_key(provider_name, model, prompt, params)}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))["output"]
    except (OSError, ValueError, KeyError, TypeError):
        pass  # miss, or an unreadable entry: recompute and overwrite
    output = provider.complete(prompt, model, params)
    directory.mkdir(parents=True, exist_ok=True)
    entry = {"provider": provider_name, "model": model, "params": params, "output": output}
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(entry), encoding="utf-8")
    tmp.replace(path)  # atomic, so an interrupted run never leaves a half-written entry
    return output


def clear_cache(directory: Path | None = None) -> int:
    """Delete cache entries and the cache directory. Returns how many entries were removed.

    Only `*.json` / `*.tmp` files are deleted, so a misconfigured `PROMPT_DIFF_CACHE_DIR`
    pointing at a real folder never wipes unrelated files; the directory is removed if empty.
    """
    directory = directory or cache_dir()
    if not directory.is_dir():
        return 0
    entries = list(directory.glob("*.json"))
    for path in [*entries, *directory.glob("*.tmp")]:
        path.unlink()
    with contextlib.suppress(OSError):
        directory.rmdir()
    return len(entries)
