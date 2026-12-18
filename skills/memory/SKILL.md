---
name: memory
description: Explains and manages the session memory Switchboard keeps in local files. Use when resuming work, after compaction, or when the user asks what was being done or to remember a decision.
---

# Memory

Context is temporary; these files are what a session can rely on after compaction or restart.

## When to use

- Resuming, or right after compaction, to rebuild state from files instead of re-deriving it.
- The user states a decision or constraint that must outlive this conversation.
- Not for: repo facts useful to every teammate (use `kb`), or end-of-session state (use
  `handoff`).

## What exists

| File | Written by | Holds |
|---|---|---|
| state dir (`sb memory path`) | hooks, automatically | goal, last prompts, edited files, per session |
| `.switchboard/memory/SESSION.md` | hooks, if the project ran `sb init` | readable copy of the above |
| `.switchboard/memory/NOTES.md` | you | durable decisions and constraints |
| `.switchboard/memory/HANDOFF.md` | you, via `handoff` | where to resume |

At session start the hooks inject a bounded digest: this session's record after compaction, or
the previous session's (if recent) on a fresh start, plus the head of HANDOFF and tail of NOTES.

## Procedure

1. To see what is recorded: `sb memory show`. Trust it over your recollection of a compacted
   conversation; verify file contents by reading the files it lists, not by assuming.
2. To keep a decision: append one dated-free line to `.switchboard/memory/NOTES.md`
   (run `sb init` first if the directory is missing):
   `- <decision or constraint> - why: <reason> - applies to: <scope>`
3. Record only what changes future behaviour: a choice made, an approach rejected and why, a
   constraint the code does not show. Skip anything the repo or git history already states.
4. When a note turns out wrong, delete it. A stale note costs more than a missing one.
5. To forget recorded sessions for this project: `sb memory clear`.

`sb` is on PATH when the plugin is loaded by Claude Code. Elsewhere use the full path from
the session banner (`python3 <install-dir>/bin/sb`).

## Checks

- A new note is one line, states the why, and is not derivable from the code.
- After compaction, the files you are about to edit were re-read, not remembered.

## Output

```
RECALLED  goal: <...> | files: <n> | last ask: <...>
NOTED     <line appended to NOTES.md>, or "nothing worth keeping"
```

## Pitfalls

- Never write secrets, tokens, personal data or customer data into memory files; they are plain
  text and may be committed.
- The digest is a pointer, not the truth. Code may have changed since it was recorded.
- A previous-session digest describes other work. Use it only if the user is continuing it.
