"""Render a (pruned) Session into the transcript that gets fed to the target LLM."""
from __future__ import annotations

from .model import Session, USER, ASSISTANT, TOOL_CALL, TOOL_RESULT, SYSTEM

_LABEL = {
    USER: "USER",
    ASSISTANT: "ASSISTANT",
    SYSTEM: "SYSTEM",
}

_HEADER = (
    "You are resuming work that was started in another AI coding agent "
    "(`{source}`). Below is a faithful, code-reconstructed transcript of that "
    "session — no summarization was applied; only internal reasoning and "
    "redundant system/boilerplate lines were removed. The working directory and "
    "git state are shared, so the repo already reflects this work. Read it, then "
    "continue from where it left off."
)


def render(session: Session) -> str:
    lines: list[str] = []
    lines.append(f"# Imported session context (from {session.source})")
    meta = [f"source: {session.source}"]
    if session.session_id:
        meta.append(f"session: {session.session_id}")
    if session.cwd:
        meta.append(f"cwd: {session.cwd}")
    if session.model:
        meta.append(f"model: {session.model}")
    meta.append(f"events: {len(session.events)}")
    lines.append("<!-- " + " | ".join(meta) + " -->")
    lines.append("")
    lines.append("> " + _HEADER.format(source=session.source))
    lines.append("")
    lines.append("---")
    lines.append("")

    for ev in session.events:
        if ev.role == TOOL_CALL:
            lines.append(f"### 🔧 tool call: {ev.tool_name}")
            if ev.text:
                lines.append(f"`{ev.text}`")
        elif ev.role == TOOL_RESULT:
            lines.append("### ↳ tool result")
            lines.append("```")
            lines.append(ev.text)
            lines.append("```")
        else:
            lines.append(f"### {_LABEL.get(ev.role, ev.role.upper())}")
            lines.append(ev.text)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
