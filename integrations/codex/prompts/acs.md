Run this shell command and read its **full** output verbatim:

```
acs render $ARGUMENTS
```

It prints a faithful, code-reconstructed transcript of a prior coding-agent session
(produced deterministically by `acs`, no summarization). The working directory and git
state are shared, so the repo already reflects this work. After reading it, continue the
work from where that session left off. Do not re-do steps that were already completed.

Usage: `/acs <session-id> [--from codex|claude|gemini] [--no-tools] [--full]`
