---
name: kb
description: Maintains a per-repo knowledge base of hard-won facts in .switchboard/kb with a small always-loaded index. Use when something non-obvious is learned, or before re-investigating a known trap.
---

# Knowledge base

Pay for a discovery once: write it where the next session will find it.

## When to use

- You learned something the code does not show: a trap, an environment quirk, why an obvious
  approach fails, how to run something that took several tries.
- Before investigating: check whether the index already answers it.
- Not for: session state (`memory`, `handoff`), or facts already in README or code comments.

## Layout

```
.switchboard/kb/
  INDEX.md        one line per entry; loaded at every session start, so keep it short
  <slug>.md       one fact per file; read only when its index line is relevant
```

Create it with `sb init`. Commit it to share with the team, or gitignore it to keep it local.

## Procedure

1. Check first: read the index already in context. Open an entry only if its line matches the
   task.
2. Decide whether the finding qualifies. It must be non-obvious, durable for weeks, and likely to
   be needed again. If unsure, do not save it.
3. Write `<slug>.md`:
   ```
   # <fact as a statement>
   Symptom: <what you see when you hit it>
   Cause: <why>
   Do: <the working approach, with the exact command>
   Verified by: <the command or file that proves it>
   ```
4. Add one index line: `- [<fact>](<slug>.md) - <when it matters>`.
5. Update rather than duplicate. Delete entries that are no longer true.

## Checks

- The entry states how it was verified; an unverified guess is not knowledge.
- INDEX.md stays under about 40 lines. Merge or prune before adding past that.
- No secrets, tokens, hostnames of private systems, or personal data.

## Output

```
KB  added|updated|removed <slug>.md - <index line>
```

## Pitfalls

- An index that grows without pruning becomes a tax on every session.
- Narrative ("first I tried...") belongs nowhere. Keep the fact, the cause and the command.
- Knowledge rots. When an entry contradicts the code, the code wins and the entry is fixed.
