"""Reader for Gemini CLI sessions.

Location: ~/.gemini/tmp/<project>/chats/session-<ts>-<shortid>.jsonl|.json
Two on-disk shapes:
  * .json   -> single object {sessionId, projectHash, messages:[...], summary}
  * .jsonl  -> header line {sessionId,...} then event-sourced lines, each a
               Mongo-style {"$set": {"messages": [...]}} carrying the *full*
               current messages array (later lines supersede earlier ones).
Messages: {id, timestamp, type, content[, toolCalls]} where type is
  user   -> content is [{text}] or a string
  gemini -> content is a string; toolCalls[] carry {name, args, result/resultDisplay}
  info/error/... -> dropped
"""
from __future__ import annotations

import json

from ..model import Session, USER, ASSISTANT, TOOL_CALL, TOOL_RESULT
from . import as_text, compact_json


def _load(path: str) -> tuple[dict, list]:
    """Return (header, messages). Handles both .json and event-sourced .jsonl."""
    text = open(path, "r", encoding="utf-8", errors="replace").read()
    stripped = text.lstrip()
    # Single JSON object (.json variant)
    if stripped.startswith("{"):
        try:
            obj = json.loads(text)
            if isinstance(obj, dict) and isinstance(obj.get("messages"), list):
                return obj, obj["messages"]
        except json.JSONDecodeError:
            pass
    # Event-sourced JSONL
    header: dict = {}
    messages: list = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        if "sessionId" in obj and "messages" not in obj:
            header = obj
        if isinstance(obj.get("$set"), dict) and isinstance(obj["$set"].get("messages"), list):
            messages = obj["$set"]["messages"]
        elif isinstance(obj.get("messages"), list):
            messages = obj["messages"]
        elif obj.get("type") in ("user", "gemini"):
            messages.append(obj)
    return header, messages


def _tool_output(tc: dict) -> str:
    rd = tc.get("resultDisplay")
    if isinstance(rd, str) and rd.strip():
        return rd
    res = tc.get("result")
    if isinstance(res, list):
        for r in res:
            try:
                out = r["functionResponse"]["response"].get("output")
                if isinstance(out, str):
                    return out
            except (KeyError, TypeError, AttributeError):
                continue
    return compact_json(res) if res is not None else ""


def read(path: str) -> Session:
    header, messages = _load(path)
    sess = Session(source="gemini", path=path)
    sess.session_id = header.get("sessionId", "")
    for m in messages:
        if not isinstance(m, dict):
            continue
        mt = m.get("type")
        ts = m.get("timestamp", "")
        if mt == "user":
            sess.add(USER, text=as_text(m.get("content")), ts=ts)
        elif mt == "gemini":
            sess.model = sess.model or m.get("model", "")
            sess.add(ASSISTANT, text=as_text(m.get("content")), ts=ts)
            for tc in m.get("toolCalls") or []:
                if not isinstance(tc, dict):
                    continue
                sess.add(TOOL_CALL, text=compact_json(tc.get("args", {})),
                         tool_name=tc.get("name", "tool"), ts=ts)
                out = _tool_output(tc)
                if out:
                    sess.add(TOOL_RESULT, text=out, ts=ts)
        # info / error / about / stats / compression -> dropped
    return sess
