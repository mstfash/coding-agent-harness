"""A small coding-agent harness: agentic loop, tools, sub-agents, compaction.

Reference implementation for the PRDs in ./PRD. One file, one dependency.
Run:  ANTHROPIC_API_KEY=... python agent.py
"""
import subprocess

import anthropic

MODEL = "claude-opus-4-8"
COMPACT_THRESHOLD = 50_000      # input tokens; lower temporarily to test compaction
MAX_DEPTH = 2                   # sub-agent nesting cap (prevents runaway recursion)
MAX_TOOL_TURNS = 20             # fuse for repeated tool-use cycles in one run_loop

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment

SYSTEM = (
    "You are a small coding agent. Use tools to read, search, edit, and run "
    "commands. Delegate independent sub-tasks with spawn_agent."
)

TOOLS = [
    {"name": "read_file", "description": "Read a file from disk",
     "input_schema": {"type": "object",
                      "properties": {"path": {"type": "string"}},
                      "required": ["path"]}},
    {"name": "write_file", "description": "Write content to a file",
     "input_schema": {"type": "object",
                      "properties": {"path": {"type": "string"},
                                     "content": {"type": "string"}},
                      "required": ["path", "content"]}},
    {"name": "run_command", "description": "Run a shell command",
     "input_schema": {"type": "object",
                      "properties": {"cmd": {"type": "string"}},
                      "required": ["cmd"]}},
    {"name": "search_code", "description": "Regex-search the codebase",
     "input_schema": {"type": "object",
                      "properties": {"pattern": {"type": "string"}},
                      "required": ["pattern"]}},
    {"name": "spawn_agent",
     "description": "Delegate an independent sub-task to a fresh agent; "
                    "returns only its final answer.",
     "input_schema": {"type": "object",
                      "properties": {"prompt": {"type": "string"}},
                      "required": ["prompt"]}},
]


def create_message(history, max_tokens=8000, allow_tools=True):
    """Call the model. Keep tools defined when history contains tool blocks."""
    kwargs = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "system": SYSTEM,
        "tools": TOOLS,
        "messages": history,
    }
    if not allow_tools:
        kwargs["tool_choice"] = {"type": "none"}
    return client.messages.create(**kwargs)


def dispatch(name, inp, depth):
    """Execute one tool. Always returns a string; never raises into the loop."""
    try:
        if name == "read_file":
            return open(inp["path"], encoding="utf-8", errors="replace").read()
        if name == "write_file":
            with open(inp["path"], "w", encoding="utf-8") as f:
                f.write(inp["content"])
            return "ok"
        if name == "run_command":
            r = subprocess.run(inp["cmd"], shell=True, capture_output=True,
                               text=True, timeout=30)
            return (r.stdout + r.stderr) or "(no output)"
        if name == "search_code":
            for cmd in (["rg", "-n", "--", inp["pattern"], "."],
                        ["grep", "-rn", "--", inp["pattern"], "."]):
                try:
                    r = subprocess.run(cmd, capture_output=True, text=True,
                                       timeout=30)
                except FileNotFoundError:
                    continue
                out = r.stdout + r.stderr
                if r.returncode in (0, 1):
                    return out or "no matches"
                return f"ERROR: search failed ({r.returncode}): {out or '(no output)'}"
            return "ERROR: neither rg nor grep is installed"
        if name == "spawn_agent":
            if depth >= MAX_DEPTH:
                return "ERROR: max sub-agent depth reached"
            return spawn_agent(inp["prompt"], depth + 1)
        return f"ERROR: unknown tool {name}"
    except Exception as e:                       # tool errors return as tool_result
        return f"ERROR: {e}"


def run_loop(history, depth=0):
    """Drive the model until it stops asking for tools; return the final response."""
    tool_turns = 0
    while True:
        resp = create_message(history)
        history.append({"role": "assistant", "content": resp.content})  # full content
        if resp.stop_reason != "tool_use":
            print_assistant(resp)
            return resp
        tool_turns += 1
        results = []
        for block in resp.content:
            if block.type == "tool_use":
                if tool_turns > MAX_TOOL_TURNS:
                    out = "ERROR: max tool turns reached"
                else:
                    print(f"\033[90m→ {block.name} {block.input}\033[0m")
                    out = dispatch(block.name, block.input, depth)
                results.append({"type": "tool_result",
                                "tool_use_id": block.id, "content": str(out)})
        history.append({"role": "user", "content": results})   # ALL results, one msg
        if tool_turns > MAX_TOOL_TURNS:
            resp = create_message(history, allow_tools=False)
            history.append({"role": "assistant", "content": resp.content})
            print_assistant(resp)
            return resp


def spawn_agent(prompt, depth):
    """A sub-agent is recursion into the same loop with a fresh message list."""
    sub_history = [{"role": "user", "content": prompt}]
    resp = run_loop(sub_history, depth)
    return "".join(b.text for b in resp.content if b.type == "text") or "(no output)"


def maybe_compact(history, last_usage):
    """Summarize old turns once context grows large.

    Cuts ONLY at real user turns (content is a str). A tool_result turn stores a
    list, so this guarantees a tool_use/tool_result cycle is never split — an
    unbalanced cut would make the next API call 400.
    """
    if last_usage.input_tokens < COMPACT_THRESHOLD:
        return history
    boundaries = [i for i, m in enumerate(history)
                  if m["role"] == "user" and isinstance(m["content"], str)]
    if len(boundaries) < 3:            # need history before the last 2 real turns
        return history
    cut = boundaries[-2]               # keep the last 2 real user turns intact
    head, tail = history[:cut], history[cut:]
    s = create_message(
        head + [{"role": "user",
                 "content": "Summarize the conversation so far so it can continue "
                 "seamlessly: decisions made, files touched, and open threads."}],
        max_tokens=1500,
        allow_tools=False,
    )
    summary = "".join(b.text for b in s.content if b.type == "text")
    return [{"role": "user",
             "content": f"[Earlier context summary]\n{summary}"}] + tail


def print_assistant(resp):
    text = "".join(b.text for b in resp.content if b.type == "text")
    if text:
        print(f"\033[36massistant\033[0m {text}")


def main():
    history = []
    print("small-agent — type a message, Ctrl-D to quit")
    while True:
        try:
            line = input("\033[32myou\033[0m ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        history.append({"role": "user", "content": line})
        resp = run_loop(history)
        history = maybe_compact(history, resp.usage)


if __name__ == "__main__":
    main()
