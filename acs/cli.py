"""Command-line entry point for acs."""
from __future__ import annotations

import argparse
import datetime
import os
import sys

from .locate import locate, all_sessions, TOOLS
from .prune import prune, PruneConfig, _is_boilerplate
from .render import render
from .model import USER
from .readers import claude as r_claude, codex as r_codex, gemini as r_gemini

_READERS = {"claude": r_claude.read, "codex": r_codex.read, "gemini": r_gemini.read}


def _load(sid: str, source: str | None):
    tool, path = locate(sid, source)
    return tool, path, _READERS[tool](path)


def _summarize(tool: str, path: str) -> tuple[str, str, str]:
    """Return (session_id, cwd, first-user-line) for a listing row."""
    sess = _READERS[tool](path)
    sid = sess.session_id or os.path.basename(path).rsplit("-", 1)[-1].split(".")[0]
    cwd = sess.cwd
    if not cwd and tool == "gemini":  # gemini stores no cwd; use the project dir name
        parts = path.split(os.sep)
        if "tmp" in parts:
            cwd = parts[parts.index("tmp") + 1]
    first = ""
    for ev in sess.events:
        if ev.role == USER and ev.text.strip() and not _is_boilerplate(ev.text):
            first = " ".join(ev.text.split())[:70]
            break
    return sid, cwd, first


def _cmd_ls(args) -> int:
    rows = all_sessions(args.source)
    here = None if args.show_global else os.path.realpath(os.getcwd())
    shown = 0
    for tool, path, mtime in rows:
        if shown >= args.n:
            break
        sid, cwd, first = _summarize(tool, path)
        if here:
            same = os.path.realpath(cwd) == here if os.path.isabs(cwd) else os.path.basename(here) == cwd
            if not same:
                continue
        when = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
        print(f"{tool:<7} {sid:<36} {when}  {cwd}")
        if first:
            print(f"        └ {first}")
        shown += 1
    if shown == 0:
        print("(no sessions found)", file=sys.stderr)
    return 0


def _cmd_locate(args) -> int:
    tool, path = locate(args.id, args.source)
    print(f"{tool}\t{path}")
    return 0


def _cmd_render(args) -> int:
    tool, path, session = _load(args.id, args.source)
    cfg = PruneConfig(
        keep_system=args.full,
        drop_tools=args.no_tools,
        max_tool_output=10 ** 9 if args.full else args.max_tool_output,
        max_tool_input=10 ** 9 if args.full else args.max_tool_input,
    )
    text = render(prune(session, cfg))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(args.out)
    else:
        sys.stdout.write(text)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="acs",
        description="Reconstruct an agent session and re-emit it for another agent (no LLM).",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_common(sp):
        sp.add_argument("id", help="session id (full UUID, or Gemini short id)")
        sp.add_argument("--from", dest="source", choices=TOOLS, default=None,
                        help="restrict search to one tool (resolves ambiguity)")

    sp_ls = sub.add_parser(
        "ls", help="list recent sessions for the current dir (default) or everywhere (--global)")
    sp_ls.add_argument("--from", dest="source", choices=TOOLS, default=None,
                       help="only this tool")
    sp_ls.add_argument("-g", "--global", dest="show_global", action="store_true",
                       help="sessions from all directories, not just the current one")
    sp_ls.add_argument("-n", type=int, default=5, help="max rows (default 5)")
    sp_ls.set_defaults(func=_cmd_ls)

    sp_loc = sub.add_parser("locate", help="print the tool and file path for a session id")
    add_common(sp_loc)
    sp_loc.set_defaults(func=_cmd_locate)

    sp_ren = sub.add_parser("render", help="print the reconstructed transcript")
    add_common(sp_ren)
    sp_ren.add_argument("--full", action="store_true",
                        help="keep system preambles and do not truncate tool output")
    sp_ren.add_argument("--no-tools", action="store_true",
                        help="drop tool calls/results, keep only the conversation")
    sp_ren.add_argument("--max-tool-output", type=int, default=800,
                        help="truncate each tool result to N chars (default 800)")
    sp_ren.add_argument("--max-tool-input", type=int, default=400,
                        help="truncate each tool call's args to N chars (default 400)")
    sp_ren.add_argument("--out", help="write transcript to this file instead of stdout")
    sp_ren.set_defaults(func=_cmd_render)

    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except LookupError as exc:
        print(f"acs: {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(f"acs: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
