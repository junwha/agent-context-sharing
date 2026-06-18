"""Reader for Codex CLI sessions.

Format: JSONL at ~/.codex/sessions/YYYY/MM/DD/rollout-<ts>-<uuid>.jsonl
Each line is {timestamp, type, payload}. Conversation lives in
type=="response_item"; payload.type is one of:
  message            -> role developer/user/assistant, content[]{input_text|output_text}
  reasoning          -> encrypted chain-of-thought (dropped)
  function_call      -> {name, arguments(json str), call_id}
  function_call_output
  custom_tool_call / custom_tool_call_output
session_meta payload carries id + cwd.
"""
from __future__ import annotations

from ..model import Session, USER, ASSISTANT, SYSTEM, TOOL_CALL, TOOL_RESULT
from . import iter_jsonl, as_text, compact_json

_ROLE = {"user": USER, "assistant": ASSISTANT, "developer": SYSTEM, "system": SYSTEM}


def read(path: str) -> Session:
    sess = Session(source="codex", path=path)
    for obj in iter_jsonl(path):
        typ = obj.get("type")
        payload = obj.get("payload")
        if not isinstance(payload, dict):
            continue
        ts = obj.get("timestamp", "")

        if typ == "session_meta":
            sess.session_id = sess.session_id or payload.get("id", "")
            sess.cwd = sess.cwd or payload.get("cwd", "")
            sess.model = sess.model or payload.get("model", payload.get("model_provider", ""))
            continue
        if typ != "response_item":
            continue

        pt = payload.get("type")
        if pt == "message":
            role = _ROLE.get(payload.get("role"), USER)
            sess.add(role, text=as_text(payload.get("content")), ts=ts)
        elif pt == "reasoning":
            pass  # encrypted_content — dropped
        elif pt in ("function_call", "custom_tool_call"):
            name = payload.get("name", "tool")
            args = payload.get("arguments", payload.get("input", ""))
            sess.add(TOOL_CALL, text=compact_json(args), tool_name=name, ts=ts)
        elif pt in ("function_call_output", "custom_tool_call_output"):
            out = payload.get("output", "")
            sess.add(TOOL_RESULT, text=as_text(out) if not isinstance(out, str) else out, ts=ts)
    return sess
