#!/usr/bin/env bash
# Install acs: put the CLI on PATH and drop the /acs command into every
# detected agent (Claude Code, Codex, Gemini CLI). Idempotent; safe to re-run.
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
BIN_DIR="${ACS_BIN_DIR:-$HOME/.local/bin}"
CLAUDE_HOME="${CLAUDE_HOME:-$HOME/.claude}"
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
GEMINI_HOME="${GEMINI_HOME:-$HOME/.gemini}"

green() { printf '\033[32m%s\033[0m\n' "$*"; }
yellow() { printf '\033[33m%s\033[0m\n' "$*"; }

command -v python3 >/dev/null 2>&1 || { echo "error: python3 is required" >&2; exit 1; }

link() { # link <src> <dest>
  mkdir -p "$(dirname "$2")"
  ln -sfn "$1" "$2"
  green "  linked $2"
}

echo "Installing acs from $REPO"

# 1) CLI on PATH
chmod +x "$REPO/bin/acs"
link "$REPO/bin/acs" "$BIN_DIR/acs"
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) yellow "  note: $BIN_DIR is not on your PATH — add it, e.g.:";
     yellow "        export PATH=\"$BIN_DIR:\$PATH\"" ;;
esac

# 2) Per-tool /acs command (only where the tool's home exists)
installed=()
if [ -d "$CLAUDE_HOME" ] || command -v claude >/dev/null 2>&1; then
  link "$REPO/integrations/claude/commands/acs.md" "$CLAUDE_HOME/commands/acs.md"
  installed+=("Claude: /acs")
fi
if [ -d "$CODEX_HOME" ] || command -v codex >/dev/null 2>&1; then
  link "$REPO/integrations/codex/prompts/acs.md" "$CODEX_HOME/prompts/acs.md"
  installed+=("Codex: /acs")
fi
if [ -d "$GEMINI_HOME" ] || command -v gemini >/dev/null 2>&1; then
  link "$REPO/integrations/gemini/commands/acs.toml" "$GEMINI_HOME/commands/acs.toml"
  installed+=("Gemini: /acs")
fi

echo
green "Done. Installed: ${installed[*]:-none (no agent homes found)}"
echo
echo "Find a session:   acs ls               # current dir; add --global for all, -n N for more"
echo "Inspect it:       acs render <id>      # the reconstructed transcript (no LLM)"
echo "In an agent:      /acs <id>            # auto-detects the source tool and imports it"
