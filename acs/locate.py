"""Locate a session file by id across Claude / Codex / Gemini stores.

IDs differ per tool and there is no reliable way to infer the source tool from
the id alone, so we just search every store. The id may be a full UUID or, for
Gemini, the short 8-char id embedded in the filename.
"""
from __future__ import annotations

import glob
import json
import os

TOOLS = ("claude", "codex", "gemini")


def _home(tool: str) -> str:
    if tool == "claude":
        return os.environ.get("CLAUDE_HOME") or os.path.expanduser("~/.claude")
    if tool == "codex":
        return os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex")
    return os.environ.get("GEMINI_HOME") or os.path.expanduser("~/.gemini")


def _claude_matches(sid: str) -> list[str]:
    root = _home("claude")
    return sorted(glob.glob(os.path.join(root, "projects", "*", f"{sid}.jsonl")))


def _codex_matches(sid: str) -> list[str]:
    root = _home("codex")
    pat = os.path.join(root, "sessions", "**", f"rollout-*-{sid}.jsonl")
    return sorted(glob.glob(pat, recursive=True))


def _gemini_matches(sid: str) -> list[str]:
    root = _home("gemini")
    hits = []
    for path in glob.glob(os.path.join(root, "tmp", "*", "chats", "session-*.json*")):
        base = os.path.basename(path)
        # short-id appears in the filename, e.g. session-...-1ca0e234.jsonl
        if f"-{sid}." in base or f"-{sid}-" in base or base.endswith(f"{sid}.jsonl") or base.endswith(f"{sid}.json"):
            hits.append(path)
            continue
        # otherwise compare the full sessionId in the header
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                head = fh.readline()
            if sid in head and json.loads(head).get("sessionId") == sid:
                hits.append(path)
        except (json.JSONDecodeError, OSError):
            continue
    return sorted(set(hits))


_FINDERS = {"claude": _claude_matches, "codex": _codex_matches, "gemini": _gemini_matches}


def all_sessions(source: str | None = None) -> list[tuple[str, str, float]]:
    """Cheaply enumerate session files as (tool, path, mtime) — no parsing."""
    patterns = {
        "claude": os.path.join(_home("claude"), "projects", "*", "*.jsonl"),
        "codex": os.path.join(_home("codex"), "sessions", "**", "rollout-*.jsonl"),
        "gemini": os.path.join(_home("gemini"), "tmp", "*", "chats", "session-*.json*"),
    }
    out: list[tuple[str, str, float]] = []
    for tool, pat in patterns.items():
        if source and tool != source:
            continue
        for path in glob.glob(pat, recursive=True):
            try:
                out.append((tool, path, os.path.getmtime(path)))
            except OSError:
                continue
    out.sort(key=lambda r: r[2], reverse=True)
    return out


def locate(sid: str, source: str | None = None) -> tuple[str, str]:
    """Return (tool, path) for the session id. Raise LookupError on miss/ambiguity."""
    tools = [source] if source else TOOLS
    found: list[tuple[str, str]] = []
    for tool in tools:
        for path in _FINDERS[tool](sid):
            found.append((tool, path))
    if not found:
        where = source or "any tool"
        raise LookupError(f"no session matching id '{sid}' found in {where}")
    if len(found) > 1 and source is None:
        listing = "\n".join(f"  {t}: {p}" for t, p in found)
        raise LookupError(
            f"id '{sid}' matched multiple sessions; pass --from <tool>:\n{listing}"
        )
    return found[0]
