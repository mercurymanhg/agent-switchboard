---
name: handoff
description: Writes a handoff file that lets a fresh session resume without the conversation. Use when context is nearly full, before compacting, when stopping mid-task, or when passing work on.
---

# Handoff

Everything the next session needs, and nothing it can read from the repo.

## When to use

- The budget warning fired, or you are about to compact or start a new session.
- Stopping mid-task, or handing the work to another person or agent.
- Not for: finished work. Say it is done, with evidence, instead.

## Procedure

1. Run `sb init` if `.switchboard/memory/` is missing.
2. Collect facts, not recollection: `git status --short`, `git diff --stat`, the last test
   command and its decisive line.
3. Write `.switchboard/memory/HANDOFF.md` using the template below, replacing the old one.
4. Keep it under about 40 lines. Reference files by path and line; do not paste code.
5. Tell the user it is written and how to resume: start a session and say "continue from the
   handoff". The session-start hook loads the file automatically.

## Checks

- A reader with only the repo and this file could take the next step without asking anything.
- "Next step" is one concrete action, not a theme.
- Every "done" item cites evidence; unverified items sit under "not verified".

## Output

```
# Handoff
Goal: <outcome and its check>
State: <branch>, <clean|uncommitted: files>
Done (verified): <item - evidence>
Not verified: <item - what would verify it>
Next step: <one action, with file:line or command>
Decisions: <choice - why - rejected alternative>
Traps: <what failed and should not be retried>
Open questions for the user: <or none>
```

## Pitfalls

- A summary of the conversation is not a handoff. The next session needs state, not history.
- Omitting failed approaches guarantees they are tried again.
- Never include secrets or personal data; the file is plain text in the repo.
