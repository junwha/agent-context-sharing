"""Reader for Claude Code sessions.

Format: JSONL at ~/.claude/projects/<encoded-cwd>/<session-id>.jsonl
Lines have a top-level "type". We care about "user" and "assistant"; their
"message.content" is either a string or a list of Anthropic content blocks
(text / thinking / tool_use / tool_result).
"""
from __future__ import annotations

from ..model import Session, USER, ASSISTANT, TOOL_CALL, TOOL_RESULT
from . import iter_jsonl, as_text, compact_json


def read(path: str) -> Session:
    sess = Session(source="claude", path=path)
    for obj in iter_jsonl(path):
        t = obj.get("type")
        if t not in ("user", "assistant"):
            continue
        sess.cwd = sess.cwd or obj.get("cwd", "")
        sess.session_id = sess.session_id or obj.get("sessionId", "")
        ts = obj.get("timestamp", "")
        msg = obj.get("message")
        if not isinstance(msg, dict):
            continue
        sess.model = sess.model or msg.get("model", "")
        content = msg.get("content")

        # String content => a plain message of the line's role.
        if isinstance(content, str):
            sess.add(t, text=content, ts=ts)
            continue
        if not isinstance(content, list):
            continue

        for blk in content:
            if not isinstance(blk, dict):
                if isinstance(blk, str):
                    sess.add(t, text=blk, ts=ts)
                continue
            bt = blk.get("type")
            if bt == "text":
                sess.add(t, text=blk.get("text", ""), ts=ts)
            elif bt == "thinking":
                pass  # internal reasoning — dropped, never crosses tools
            elif bt == "tool_use":
                name = blk.get("name", "tool")
                sess.add(TOOL_CALL, text=compact_json(blk.get("input", {})),
                         tool_name=name, ts=ts)
            elif bt == "tool_result":
                sess.add(TOOL_RESULT, text=as_text(blk.get("content")), ts=ts)
    return sess
