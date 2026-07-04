# PRD 0 — Scope & Constraints

## Objective
Define the boundaries so the 40-minute build holds and the cuts are deliberate, not accidental.

## In scope
- Single Python file `agent.py`, ~350 lines.
- One dependency: `pip install anthropic`.
- CLI REPL. No web server, no framework, no persistence beyond the process.
- Model `claude-opus-4-8`, manual agentic loop.
- Capabilities: agentic loop, tool calls, sub-agents, read/write files, codebase search, run-command, assistant-message display, context compaction.

## Out of scope (explicit cuts)
- No streaming, no adaptive-thinking config, no prompt caching.
- "Assistant message" = printing assistant text turns distinctly. Not a rendering layer.
- `search_code` shells out to `rg` — no custom indexer, ever.
- `run_command` executes model output unsandboxed — acceptable for a local demo, called out as not production-safe.

## Cut order (apply when a milestone overruns)
1. **Compaction (PRD 4)** degrades to boundary-safe truncation at real user turns — keep the trigger.
2. **search_code (PRD 2)** stays `rg`; never upgrade to an indexer.
3. Drop the tool trace and color (PRD 5) before dropping any tool.
4. **Floor:** the loop (PRD 1), the four core tools (PRD 2), and the sub-agent (PRD 3) do not get cut.

## Success criteria
See Definition of Done in [README.md](README.md).
