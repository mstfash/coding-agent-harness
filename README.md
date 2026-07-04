# coding-agent-harness

A tiny, hackable **coding agent** in a single Python file. It runs a manual
agentic loop against `claude-opus-4-8`: the model reads and writes files,
searches the codebase, runs shell commands, spawns sub-agents, and compacts its
own context when the conversation grows long — all from a CLI REPL.

The point of this repo is not the agent itself but *how it's specified and
built*. It's a worked example of driving a coding agent from a set of **PRDs**
(product requirement docs) plus an **AGENTS.md** contract, so the whole thing
can be (re)built in ~40 minutes by a person or by another agent.

## What's in here

| File / dir | What it is |
|------------|------------|
| `agent.py` | The harness itself — ~180 lines, one dependency. The reference implementation and ground truth. |
| `AGENTS.md` | The build contract: ground rules, the fixed shared interface, invariants that silently break the loop if violated, build order, and cut order. |
| `PROMPT.md` | The exact prompt to paste to Claude to (re)build `agent.py` from the specs. |
| `PRD/` | Six specs (`00`–`05`), one per section of `agent.py`. The code blocks in them *are* the spec. `PRD/README.md` indexes them. |
| `CLAUDE.md` | Points tooling at `AGENTS.md`. |
| `requirements.txt` | The single dependency: `anthropic`. |

## What the agent does

`agent.py` implements, in one file and with no framework:

- **A manual agentic loop** (`run_loop`) — calls the model and dispatches tool
  calls until the model stops asking for tools. The loop is deliberately
  *visible* (not the SDK tool-runner) so sub-agents and compaction stay
  hackable.
- **Five tools** (`dispatch`): `read_file`, `write_file`, `run_command`,
  `search_code` (shells out to `rg`, falls back to `grep`), and `spawn_agent`.
- **Sub-agents** (`spawn_agent`) — recursion into the same loop with a fresh
  message list, depth-capped so nesting can't run away.
- **Context compaction** (`maybe_compact`) — once input tokens cross a
  threshold, it summarizes older turns and keeps the recent ones, cutting
  **only at real user turns** so a tool-use/tool-result cycle is never split.
- **A CLI REPL** (`main`) with simple colorized assistant/trace output.

## Requirements

- Python 3
- An Anthropic API key
- `rg` (ripgrep) recommended for `search_code`; it falls back to `grep`.

## Install & run

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
python agent.py
```

You'll get a prompt. Type a message; the agent works and prints its reply.
`Ctrl-D` (or `Ctrl-C`) quits.

## Definition of done

The harness is "working" when a single run exercises the whole stack. Paste
this at the prompt:

> search the codebase for TODO, read the top hit, and summarize it with a sub-agent.

That one run should touch the loop + `search_code` + `read_file` + `spawn_agent`
+ assistant display.

## Rebuilding it from the specs

This repo is designed to be rebuilt from its PRDs, either by you or by a coding
agent. To do it with Claude, open the repo and paste the prompt from
`PROMPT.md` (Claude Code auto-reads `AGENTS.md`):

> Build the agent harness specified in `PRD/`. Read `AGENTS.md` first for the
> contract, build order, and invariants, then implement each PRD (00→05) in
> order into a single file `agent.py`. Also create `requirements.txt`. When
> done, run `python3 -m py_compile agent.py` to confirm it compiles.

Build order and the non-negotiable invariants live in `AGENTS.md`; read it
before touching `agent.py`. If a PRD snippet and `agent.py` ever disagree,
`agent.py` wins.

## Safety note

`run_command` executes model-generated shell commands **unsandboxed**. That's
fine for this local demo and intentionally out of scope to harden — do not run
it against anything you care about, and don't treat it as production-ready.
