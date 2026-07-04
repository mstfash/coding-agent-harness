# PRD 2 — Tools

**Time:** ~10 min · **Depends on:** PRD 1 · **Priority:** floor

## Objective
Four tools that give the agent real leverage. Each = a name + JSON schema in `TOOLS`, plus a ~5-line handler in `dispatch()`. Handlers return a string; failures return an error string (the model recovers from it as a normal `tool_result`).

## Tools
- `read_file(path)` → file text.
- `write_file(path, content)` → write, return `"ok"`.
- `run_command(cmd)` → `subprocess.run(shell=True, capture_output=True, timeout=30)`; return stdout+stderr.
- `search_code(pattern)` → shell out to `rg -n <pattern> .` (fallback `grep -rn`). No indexer.

```python
TOOLS = [
  {"name":"read_file","description":"Read a file from disk","input_schema":
    {"type":"object","properties":{"path":{"type":"string"}},"required":["path"]}},
  {"name":"write_file","description":"Write content to a file","input_schema":
    {"type":"object","properties":{"path":{"type":"string"},"content":{"type":"string"}},
     "required":["path","content"]}},
  {"name":"run_command","description":"Run a shell command","input_schema":
    {"type":"object","properties":{"cmd":{"type":"string"}},"required":["cmd"]}},
  {"name":"search_code","description":"Regex-search the codebase","input_schema":
    {"type":"object","properties":{"pattern":{"type":"string"}},"required":["pattern"]}},
  # spawn_agent added in PRD 3
]

def dispatch(name, inp, depth):        # depth is passed through for spawn_agent (PRD 3)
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
        if name == "search_code":      # rg, falling back to grep if rg is absent
            for cmd in (["rg","-n","--",inp["pattern"],"."],
                        ["grep","-rn","--",inp["pattern"],"."]):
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
        if name == "spawn_agent": return spawn_agent(inp["prompt"], depth + 1)   # PRD 3
        return f"ERROR: unknown tool {name}"
    except Exception as e:
        return f"ERROR: {e}"       # returned as tool_result; model recovers
```

## Security note
`run_command` executes model output unsandboxed. Fine for a local demo; call this out, do not ship to production as-is.

## Acceptance
"Read `agent.py` and tell me its line count" and "search for `def ` in this folder" both work end to end.
