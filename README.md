# acs — agent context sharing

Switch between **Claude Code**, **Codex CLI**, and **Gemini CLI** without losing
your place. Give `acs` the *other* agent's session id and it reconstructs that
session's conversation from its on-disk log and feeds it to the agent you're now
in — so it picks up where the last one left off.

The conversion is **pure code — no LLM, no tokens, no summarization.** `acs`
parses the native session file, drops only structural noise (internal
reasoning, injected system/env preambles, exact duplicates, oversized tool
output), and re-emits the real user/assistant text verbatim as a transcript.
That transcript is what enters the new agent's context window (that part, by
definition, costs inference — but the *reconstruction* does not).

## Install

```bash
./install.sh
```

This symlinks the `acs` CLI into `~/.local/bin` and drops an `/acs` command into
every agent it finds (`~/.claude/commands`, `~/.codex/prompts`,
`~/.gemini/commands`). Re-runnable and non-destructive. Honors `CLAUDE_HOME`,
`CODEX_HOME`, `GEMINI_HOME`, and `ACS_BIN_DIR`.

## Use

### Finding a session id

```bash
acs ls                  # sessions started in THIS dir (default), 5 most recent
                        #   each row: tool · id · time · cwd · first line
acs ls -n 20            # show more
acs ls --global         # every directory, not just the current one
acs ls --from codex     # only one tool
```

Native pickers also work: `claude --resume`, `codex resume`, `gemini --list-sessions`.

### Importing

You were working in Codex, now you want to continue in Claude:

1. Grab the Codex session id (`acs ls` is the quickest — it lists this dir's sessions).
2. In Claude Code, run:
   ```
   /acs 019eda0c-a99d-7c20-a4d6-762195ec5247
   ```
   The transcript is injected into the prompt; Claude continues the work.

It's symmetric — use `/acs <claude-id>` inside Codex or Gemini, etc. The source
tool is **auto-detected** from the id, so you don't say where it came from.

### CLI directly

```bash
acs ls [--global] [-n N] [--from TOOL]   # list sessions (current dir by default)
acs locate <id>                 # -> "<tool>\t<path>"
acs render <id>                 # print the reconstructed transcript
acs render <id> --from codex    # disambiguate if an id matches >1 tool
acs render <id> --no-tools      # conversation only, drop tool calls/results
acs render <id> --full          # keep system preambles, no truncation
acs render <id> --out ctx.md    # write to a file
```

Start a *fresh* agent already primed with the context:

```bash
claude  "$(acs render <id>)"
codex   "$(acs render <id>)"
gemini -i "$(acs render <id>)"
```

## How it maps each format

| Tool   | Session location | Notes |
|--------|------------------|-------|
| Claude | `~/.claude/projects/<enc-cwd>/<id>.jsonl` | Anthropic blocks; `thinking` dropped |
| Codex  | `~/.codex/sessions/Y/M/D/rollout-*-<id>.jsonl` | OpenAI items; `reasoning` dropped |
| Gemini | `~/.gemini/tmp/<proj>/chats/session-*.jsonl\|.json` | event-sourced `$set`; accepts the short id |

All three normalize to one intermediate representation
(`user` / `assistant` / `tool_call` / `tool_result`), then prune → render.

## Uninstall

```bash
rm -f ~/.local/bin/acs ~/.claude/commands/acs.md \
      ~/.codex/prompts/acs.md ~/.gemini/commands/acs.toml
```

## Layout

```
acs/            conversion engine (zero deps, stdlib only)
  readers/      claude.py · codex.py · gemini.py
  locate.py     find a session by id across all three stores
  prune.py      deterministic, no-inference noise removal
  render.py     IR -> transcript
integrations/   the /acs command for each agent
install.sh      one-shot installer
```
