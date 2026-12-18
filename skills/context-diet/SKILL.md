---
name: context-diet
description: Cuts token use by bounding reads and command output, delegating searches, and compacting at the right time. Use when context is filling, a session is long or costly, or output is noisy.
---

# Context diet

Tokens are spent three ways: what you read, what tools print, and what you write. Cut all three.

## When to use

- The budget warning fired, or the session is long.
- A command or file read returned far more than was needed.
- Not for: skipping reading the code a change depends on. Understanding is never the saving.

## Procedure

1. Read less, on purpose.
   - Search before reading: find the symbol, then read that range, not the file.
   - Never re-read a file you just wrote or edited.
   - Prefer the cheapest evidence that settles the question: a type signature over an
     implementation, a test name over a test body.
2. Bound every command.
   - `git log --oneline -n 20`, `git diff --stat` before a full diff
   - `| tail -40` on builds and tests; quiet flags on installers (`-q`, `--silent`)
   - `--tail 100` on logs; `-s` and `| jq '<fields>'` on HTTP calls
   - Run one targeted test while iterating; the whole suite once at the end.
3. Delegate breadth. For "where is X used" across many files, use a subagent if the host
   supports them (the `scout` agent is built for this) and keep only its conclusion.
4. Write less. No recap of what the user just read, no restating tool output, no option lists you
   will not pursue.
5. Compact at a boundary, not in the middle: finish the step, write a `handoff`, then compact or
   start fresh. After compaction, re-read the files you are about to edit.
6. Check what the session cost: `sb stats` shows oversized outputs and the tokens they burned.

## Checks

- No tool result in the last ten calls was larger than it needed to be.
- Anything needed after compaction is in a file, not only in the conversation.

## Output

```
CUT      <what was bounded or delegated>
KEPT     <what was deliberately read in full, and why>
NEXT     compact now | continue | fresh session with handoff
```

## Pitfalls

- Truncating the one line that mattered. Bound with `tail`/`grep` aimed at the failure, and
  widen once if it missed, rather than dumping everything.
- Compacting mid-edit loses the reasoning behind a half-made change.
- Saving tokens by guessing instead of reading costs more in rework than it saved.
