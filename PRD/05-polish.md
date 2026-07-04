# PRD 5 — Polish

**Time:** ~5 min · **Depends on:** all · **Priority:** cosmetic (first to cut)

## Objective
Make the loop legible in the terminal. Nothing here changes agent behavior.

## Items
- **System prompt:**
  ```
  SYSTEM = ("You are a small coding agent. Use tools to read, search, edit, and "
            "run commands. Delegate independent sub-tasks with spawn_agent.")
  ```
- **`print_assistant`:** colored role prefix + text blocks so assistant turns read distinctly from tool chatter:
  ```python
  def print_assistant(resp):
      text = "".join(b.text for b in resp.content if b.type == "text")
      print(f"\033[36massistant\033[0m {text}")
  ```
- **Tool trace:** one line per tool call so the loop is visible while it runs, e.g. `print(f"\033[90m→ {block.name} {block.input}\033[0m")` inside the dispatch loop.

## Acceptance
A multi-tool run shows a readable interleaving of `→ tool` trace lines and cyan `assistant` messages.

## Cut note
If time is short, drop the trace and color before dropping any tool (cut order, PRD 0).
