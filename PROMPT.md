# Build Prompt

Paste this to Claude (Claude Code auto-reads `AGENTS.md`) to build the harness from the specs in `PRD/`.

## Prompt

> Build the agent harness specified in `PRD/`. Read `AGENTS.md` first for the contract, build order, and invariants, then implement each PRD (00→05) in order into a single file `agent.py`. Follow the code blocks in the PRDs as the spec and honor every invariant in AGENTS.md — especially the compaction boundary rule and the tool-turn fuse. Also create `requirements.txt`. When done, run `python3 -m py_compile agent.py` to confirm it compiles, and tell me the exact command to run it.

## Shorter version

> Implement the agent harness per `PRD/` and `AGENTS.md` into `agent.py`, plus `requirements.txt`. Compile-check when done.

## Optional — parallel sub-agent build

Append this to fan the work out (only worth it to exercise the parallel workflow; sequential is faster for one file this size):

> After PRD 1 is in place and compiles, fan out sub-agents per the Parallelization table in AGENTS.md — track A (PRD 2→3), track B (PRD 4), track C (PRD 5) — then merge A→B→C.

## Notes
- Don't over-specify. Opus 4.8 follows instructions literally and the PRDs are already prescriptive; piling on "be careful / handle everything" tends to reduce quality. Point it at the spec and let it execute.
- Keep a copy of the reference `agent.py` (in git or outside the folder) before deleting it, so you can diff the rebuild against ground truth.
