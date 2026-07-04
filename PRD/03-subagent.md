# PRD 3 — Sub-agent

**Time:** ~5 min · **Depends on:** PRD 1, PRD 2 · **Priority:** floor (the punchline)

## Objective
A sub-agent is **just recursion into the same loop with a fresh message list**, returning only the final text. One function, one tool. The child's full transcript stays out of the parent's context — that *is* context management by isolation.

## Implementation
```python
MAX_DEPTH = 2   # module-level cap; dispatch checks it before calling spawn_agent

def spawn_agent(prompt, depth):
    sub_history = [{"role":"user","content":prompt}]
    resp = run_loop(sub_history, depth)       # fresh context, same TOOLS + loop
    return "".join(b.text for b in resp.content if b.type == "text") or "(no output)"
```

The depth guard lives in `dispatch` (PRD 2) so runaway nesting is capped before the
call: `if depth >= MAX_DEPTH: return "ERROR: max sub-agent depth reached"`. This is
what stops a sub-agent from endlessly spawning sub-agents (it shares the same `TOOLS`,
`spawn_agent` included).

Add to `TOOLS`:
```python
{"name":"spawn_agent","description":
  "Delegate an independent sub-task to a fresh agent; returns only its final answer.",
 "input_schema":{"type":"object","properties":{"prompt":{"type":"string"}},
                 "required":["prompt"]}}
```

## Notes
- The sub-agent shares the same `TOOLS` and `run_loop` — including the ability to spawn its own sub-agents. Fine for a demo; add a depth guard only if you see runaway nesting.
- The parent only ever sees the returned string, never the child's tool chatter.

## Acceptance
"Use a sub-agent to summarize `README.md`" produces a summary in the parent transcript with the child's intermediate steps absent from parent history.
