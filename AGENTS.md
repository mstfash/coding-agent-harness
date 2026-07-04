# AGENTS.md

Build a small coding-agent harness: **one Python file `agent.py`**, ~350 lines, one dependency (`pip install anthropic`), a CLI REPL. Target build time ~40 minutes. Full specs live in `PRD/` — this file tells you how to execute them.

## Ground rules
- Language: Python 3. Dependency: `anthropic` only. No web server, no framework, no persistence.
- Model: `claude-opus-4-8`. Manual agentic loop — **do not** use the SDK tool-runner; the loop must be visible so sub-agents and compaction are hackable.
- Everything is one file. The PRDs describe sections of `agent.py`, not separate modules.
- Read the matching `PRD/0X-*.md` before writing each section; the code blocks there are the spec.

## Reference implementation
`agent.py` at the repo root is the **complete, syntax-checked assembly** of all
PRDs. It is the ground truth: if a PRD snippet and `agent.py` ever disagree,
`agent.py` wins. You may build straight from it, or follow the PRDs and use it to
verify each section.

## The shared contract (fixed by PRD 1 — do not change it)
Every other section builds against these three symbols. Lock them first:
- `history` — `list[{"role", "content"}]`; assistant turns store the **full** `resp.content` (not just text).
- `run_loop(history, depth=0) -> resp` — calls the model, dispatches tool calls until `stop_reason != "tool_use"`, returns the final response. Carries `depth` for sub-agents.
- `dispatch(name, input, depth) -> str` — executes one tool, returns a string (errors return an error string, never raise).

Invariants that silently break the loop if violated:
1. Append full `resp.content`, so `tool_use` blocks survive the round-trip.
2. All `tool_result` blocks go in **one** user message per turn.
3. Each `tool_result` carries the matching `tool_use_id`.
4. **Compaction cuts only at real user turns** (`content` is a `str`, not a `list`). Slicing mid-tool-cycle produces an invalid sequence and a hard **400**. See PRD 4.
5. **Sub-agents are depth-capped** (`MAX_DEPTH`, checked in `dispatch`) so nesting can't run away. See PRD 3.
6. **Tool loops have a fuse** (`MAX_TOOL_TURNS`) and must still close the active `tool_use` blocks with matching `tool_result` blocks before forcing a final no-tool answer.

## Build order & dependency graph
```
        ┌── PRD 2 tools ──┐
PRD 1 ──┤                 ├── PRD 3 subagent
loop    └─────────────────┘
PRD 1 ──── PRD 4 compaction
(all) ──── PRD 5 polish
```
- **PRD 1 is the foundation — build it first, alone, and verify it with `TOOLS=[]` before anything else.** Nothing parallelizes with it.
- PRD 2 → PRD 3 are a **chain**: PRD 3 adds `spawn_agent` to the same `TOOLS` list and `dispatch()` body PRD 2 creates. Same agent owns both.
- PRD 4 only wraps the REPL turn with `maybe_compact(history, resp.usage)` — never touches `TOOLS`/`dispatch`.
- PRD 5 is cosmetic: `SYSTEM` string, `print_assistant`, trace lines.

## Parallelization (after PRD 1 lands)
Fan out **3 sub-agents**, one per independent track. Do not split PRD 2 from PRD 3.

| Track | PRD(s) | Owns (disjoint symbols) |
|-------|--------|-------------------------|
| A (critical path) | 02 → 03 | `TOOLS`, `dispatch()`, `spawn_agent()` |
| B | 04 | `maybe_compact()` + one REPL call site |
| C | 05 | `SYSTEM`, `print_assistant()`, trace print |

Merge order: **A → B → C** (A defines the most surface; B and C are additive and conflict-free). Wall-clock ≈ PRD 1 (10m) + track A (15m); B and C finish underneath A. If you drive only one track yourself, drive A.

## Cut order (when time runs short)
1. PRD 4 compaction → degrade to boundary-safe truncation at real user turns, keep the trigger.
2. PRD 2 `search_code` stays `rg` — never build an indexer.
3. Drop PRD 5 trace/color before dropping any tool.
4. **Floor:** PRD 1, the four core tools (PRD 2), and the sub-agent (PRD 3) are never cut.

## Definition of done
`python agent.py`, then: *"search the codebase for TODO, read the top hit, and summarize it with a sub-agent."* One run must exercise loop + tools + search + read + sub-agent + assistant display.

## Notes
- `run_command` executes model output unsandboxed — fine for this local demo, not production. Don't add auth/sandbox layers; it's out of scope.
- Return tool errors as strings (`f"ERROR: {e}"`) so the model recovers — do not let handlers raise into the loop.
