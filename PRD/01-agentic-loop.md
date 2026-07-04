# PRD 1 — Agentic Loop

**Time:** ~10 min · **Depends on:** none · **Priority:** floor (build first)

## Objective
The core loop everything else hangs off. Get it running with **zero tools** before adding any.

## Behavior
1. REPL reads a user line, appends `{"role":"user","content":line}` to `history`.
2. `run_loop(history)` calls the model; while `stop_reason == "tool_use"`, dispatch each tool block and feed results back; otherwise print the assistant text and return.

```python
import subprocess
import anthropic

client = anthropic.Anthropic()          # reads ANTHROPIC_API_KEY
SYSTEM = "You are a small coding agent." # refined in PRD 5
TOOLS = []                               # filled in PRD 2/3
MAX_TOOL_TURNS = 20                      # fuse for repeated tool-use cycles

def create_message(history, max_tokens=8000, allow_tools=True):
    kwargs = {
        "model": "claude-opus-4-8", "max_tokens": max_tokens,
        "system": SYSTEM, "tools": TOOLS, "messages": history,
    }
    if not allow_tools:
        kwargs["tool_choice"] = {"type": "none"}
    return client.messages.create(**kwargs)

def run_loop(history, depth=0):          # depth threads through for sub-agents (PRD 3)
    tool_turns = 0
    while True:
        resp = create_message(history)
        history.append({"role": "assistant", "content": resp.content})  # full content
        if resp.stop_reason != "tool_use":
            print_assistant(resp)          # assistant message display (PRD 5)
            return resp
        tool_turns += 1
        results = []
        for block in resp.content:
            if block.type == "tool_use":
                if tool_turns > MAX_TOOL_TURNS:
                    out = "ERROR: max tool turns reached"
                else:
                    out = dispatch(block.name, block.input, depth)   # PRD 2 / PRD 3
                results.append({"type": "tool_result",
                                "tool_use_id": block.id, "content": str(out)})
        history.append({"role": "user", "content": results})   # ALL results, one msg
        if tool_turns > MAX_TOOL_TURNS:
            resp = create_message(history, allow_tools=False)
            history.append({"role": "assistant", "content": resp.content})
            print_assistant(resp)
            return resp

def main():                              # the REPL
    history = []
    print("small-agent — type a message, Ctrl-D to quit")
    while True:
        try:
            line = input("you ").strip()
        except (EOFError, KeyboardInterrupt):
            print(); break
        if not line:
            continue
        history.append({"role": "user", "content": line})
        resp = run_loop(history)
        history = maybe_compact(history, resp.usage)   # PRD 4

if __name__ == "__main__":
    main()
```
Note: `run_loop` carries `depth` and `dispatch` takes it as a 3rd arg — fixed now so
PRD 3's sub-agent guard drops in without touching this signature. Until PRD 4 exists,
stub `def maybe_compact(h, u): return h`.

## Invariants (these silently break agent loops if wrong)
- Append the full `resp.content` (not just text) so `tool_use` blocks survive the round-trip.
- All `tool_result` blocks go in **one** user message — splitting them trains the model to stop making parallel calls.
- Each `tool_result` carries the matching `tool_use_id`.
- If the tool-turn fuse trips, close the active `tool_use` blocks with error `tool_result`s, then force one final no-tool response. Never leave a dangling `tool_use` in `history`.

## Acceptance
With an empty `TOOLS = []`, a plain chat turn returns and prints. No tool path exercised yet.
