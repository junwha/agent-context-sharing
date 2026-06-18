"""Per-tool session readers. Each exposes read(path) -> Session."""
from __future__ import annotations

import json
from typing import Iterator


def iter_jsonl(path: str) -> Iterator[dict]:
    """Yield parsed JSON objects from a JSONL file, skipping blank/garbage lines."""
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def as_text(content) -> str:
    """Flatten a variety of message-content shapes into plain text.

    Handles: a bare string; a list of blocks where each block is a string or a
    dict carrying text under "text"/"input_text"/"output_text".
    """
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        for k in ("text", "input_text", "output_text", "content"):
            v = content.get(k)
            if isinstance(v, str):
                return v
        return ""
    if isinstance(content, list):
        parts = []
        for blk in content:
            if isinstance(blk, str):
                parts.append(blk)
            elif isinstance(blk, dict):
                t = blk.get("type")
                if t in (None, "text", "input_text", "output_text"):
                    v = blk.get("text") or blk.get("input_text") or blk.get("output_text")
                    if isinstance(v, str):
                        parts.append(v)
        return "\n".join(p for p in parts if p)
    return ""


def compact_json(obj, limit: int = 600) -> str:
    """Render a JSON-ish value as a compact single string, truncated."""
    if isinstance(obj, str):
        s = obj
    else:
        try:
            s = json.dumps(obj, ensure_ascii=False)
        except (TypeError, ValueError):
            s = str(obj)
    s = " ".join(s.split())
    if len(s) > limit:
        s = s[:limit] + " …(truncated)"
    return s
