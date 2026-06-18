"""Intermediate representation shared by all readers/renderers.

A Session is a flat, ordered list of Events. Readers translate each tool's
native session format into this IR *faithfully* (no summarization). Pruning and
rendering happen later, so readers stay simple and testable.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Event roles
USER = "user"
ASSISTANT = "assistant"
TOOL_CALL = "tool_call"
TOOL_RESULT = "tool_result"
SYSTEM = "system"  # injected preambles (env/permissions/AGENTS.md); usually pruned


@dataclass
class Event:
    role: str
    text: str = ""
    tool_name: str = ""
    ts: str = ""  # ISO timestamp if known

    def is_empty(self) -> bool:
        return not self.text.strip() and not self.tool_name


@dataclass
class Session:
    source: str  # 'claude' | 'codex' | 'gemini'
    session_id: str = ""
    cwd: str = ""
    model: str = ""
    path: str = ""
    events: list[Event] = field(default_factory=list)

    def add(self, role: str, text: str = "", tool_name: str = "", ts: str = "") -> None:
        self.events.append(Event(role=role, text=text or "", tool_name=tool_name, ts=ts))
