# Agent Harness — PRD Index

A small coding-agent harness: one Python file (~350 lines), one dependency (`anthropic`), a CLI REPL with an agentic loop, tool calls, sub-agents, and context compaction. Target build time: ~40 minutes.

Model: `claude-opus-4-8`. Manual agentic loop (not the SDK tool-runner) so sub-agents and compaction stay visible and hackable.

## PRDs (build in order — each depends on the previous)

| # | PRD | Time | Depends on |
|---|-----|------|------------|
| 0 | [00-scope.md](00-scope.md) — scope, constraints, cut order | — | — |
| 1 | [01-agentic-loop.md](01-agentic-loop.md) — the core loop | ~10m | — |
| 2 | [02-tools.md](02-tools.md) — read/write/run/search | ~10m | PRD 1 |
| 3 | [03-subagent.md](03-subagent.md) — sub-agents as recursion | ~5m | PRD 1, 2 |
| 4 | [04-compaction.md](04-compaction.md) — context management | ~10m | PRD 1 |
| 5 | [05-polish.md](05-polish.md) — system prompt + display | ~5m | all |

**Floor:** PRDs 1–3 are non-negotiable. PRD 4 degrades to truncation and PRD 5 is cosmetic — see the cut order in PRD 0.

## Definition of done
`python agent.py`, then: *"search the codebase for TODO, read the top hit, and summarize it with a sub-agent."* One run exercises loop + tools + search + read + sub-agent + assistant display.
