"""acs — agent context sharing.

Deterministically reconstruct a coding-agent session (Claude Code / Codex /
Gemini CLI) from its on-disk log and re-emit it as a transcript that another
agent can ingest. No LLM/inference is involved in the conversion.
"""
__version__ = "0.1.0"
