"""Deterministic, no-inference pruning of a Session.

We never summarize. We only drop structural noise that does not belong in a
cross-tool handoff: injected system/env preambles, internal reasoning (already
dropped by readers), exact duplicates, and oversized tool output (truncated, not
summarized). The actual user/assistant prose is preserved verbatim.
"""
from __future__ import annotations

from dataclasses import dataclass

from .model import Session, Event, SYSTEM, TOOL_CALL, TOOL_RESULT

# Text prefixes that mark machine-injected preambles rather than real dialogue.
_BOILERPLATE_PREFIXES = (
    "<permissions instructions>",
    "<environment_context>",
    "<session_context>",
    "<system-reminder>",
    "<INSTRUCTIONS>",
    "# AGENTS.md instructions",
    "# CLAUDE.md",
    "Codebase and user instructions are shown below",
    "Caveat: The messages below were generated",
    "This is the Gemini CLI. We are setting up",
    "<command-name>",
    "<command-message>",
    "<local-command-stdout>",
    "You are Codex",
    "You are Claude Code",
)


@dataclass
class PruneConfig:
    keep_system: bool = False
    drop_tools: bool = False
    max_tool_output: int = 800
    max_tool_input: int = 400


def _is_boilerplate(text: str) -> bool:
    s = text.lstrip()
    return any(s.startswith(p) for p in _BOILERPLATE_PREFIXES)


def _truncate(text: str, limit: int) -> str:
    text = text or ""
    if limit <= 0 or len(text) <= limit:
        return text
    head = text[:limit].rstrip()
    omitted = len(text) - len(head)
    return f"{head}\n… [{omitted} chars truncated]"


def prune(session: Session, cfg: PruneConfig | None = None) -> Session:
    cfg = cfg or PruneConfig()
    out = Session(source=session.source, session_id=session.session_id,
                  cwd=session.cwd, model=session.model, path=session.path)
    last_key = None
    for ev in session.events:
        if ev.is_empty():
            continue
        if ev.role == SYSTEM and not cfg.keep_system:
            continue
        if ev.role in (TOOL_CALL, TOOL_RESULT) and cfg.drop_tools:
            continue
        if ev.role not in (TOOL_CALL, TOOL_RESULT) and _is_boilerplate(ev.text):
            continue

        text = ev.text
        if ev.role == TOOL_RESULT:
            text = _truncate(text, cfg.max_tool_output)
        elif ev.role == TOOL_CALL:
            text = _truncate(text, cfg.max_tool_input)

        key = (ev.role, ev.tool_name, text)
        if key == last_key:  # collapse consecutive exact duplicates
            continue
        last_key = key
        out.events.append(Event(role=ev.role, text=text, tool_name=ev.tool_name, ts=ev.ts))
    return out
