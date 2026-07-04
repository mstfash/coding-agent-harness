# PRD 4 — Compaction / Context Management

**Time:** ~10 min · **Depends on:** PRD 1 · **Priority:** degradable (see fallback)

## Objective
Keep long sessions inside the context window. Read `resp.usage.input_tokens` after each top-level turn; past a threshold (~50k), summarize all-but-last-N messages into one synthetic user message.

## CRITICAL boundary rule (this is the one bug that 400s)
The API requires every assistant `tool_use` to be immediately followed by a user
`tool_result`. A blind index slice (`history[:-4]`) can cut a tool cycle in half,
producing an invalid message sequence → **HTTP 400 on the next call**. You must
cut **only at real user turns**.

Discriminator (reliable given how the loop builds messages): a **real user turn
stores a `str`**; a **tool_result turn stores a `list`**. Cut only where
`content` is a `str`.

## Implementation
```python
def maybe_compact(history, last_usage):
    if last_usage.input_tokens < 50_000:
        return history
    boundaries = [i for i, m in enumerate(history)
                  if m["role"] == "user" and isinstance(m["content"], str)]
    if len(boundaries) < 3:            # need history before the last 2 real turns
        return history
    cut = boundaries[-2]               # keep the last 2 real user turns intact
    head, tail = history[:cut], history[cut:]
    s = create_message(
        head + [{"role":"user",
                 "content":"Summarize the conversation so far so it can continue "
                           "seamlessly: decisions made, files touched, open threads."}],
        max_tokens=1500,
        allow_tools=False,
    )
    summary = "".join(b.text for b in s.content if b.type == "text")
    return [{"role":"user","content":f"[Earlier context summary]\n{summary}"}] + tail
```
Why it's safe: `head` ends on an assistant text turn (real user turns are always
preceded by a completed assistant turn), so appending the summary request is valid;
`tail` starts on a real user turn, so no dangling `tool_result`. The leading
`[user(summary), user(real)...]` double-user is fine — the API merges consecutive
same-role messages.

`create_message(..., allow_tools=False)` still sends `tools=TOOLS` while setting
`tool_choice={"type":"none"}`. That matters because `head` can contain historical
`tool_use` / `tool_result` blocks, and the Messages API validates those against
the request's tool definitions even though the summarizer should not call tools.

Wire it into the REPL after each top-level turn:
```python
resp = run_loop(history)
history = maybe_compact(history, resp.usage)
```

## Fallback (apply if time runs out — this is cut #1)
Plain truncation, but still boundary-safe (same `str`-vs-`list` rule):
```python
def maybe_compact(history, last_usage):
    if last_usage.input_tokens < 50_000:
        return history
    boundaries = [i for i, m in enumerate(history)
                  if m["role"] == "user" and isinstance(m["content"], str)]
    return history[boundaries[-2]:] if len(boundaries) >= 2 else history
```
Do **not** use `history[-8:]` — it can split a tool cycle and 400.

## Acceptance
Force the threshold low (e.g. 500 tokens) temporarily; confirm `history` shrinks to summary + tail after a few turns and the conversation still continues coherently.
