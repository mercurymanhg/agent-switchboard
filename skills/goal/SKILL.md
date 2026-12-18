---
name: goal
description: Sets, checks and updates the session goal that Switchboard re-surfaces to prevent drift. Use when starting substantial work, when scope creeps, or when the user changes direction.
---

# Goal

One sentence that every action in the session can be tested against.

## When to use

- Starting work that will take more than a few turns.
- You notice the current step no longer serves what was asked.
- The user redirects: the old goal must be replaced, not silently abandoned.
- Not for: one-shot questions.

## Procedure

1. State the goal as an outcome with a check: "<result> such that <observable evidence>".
   Bad: "work on auth". Good: "login returns 401 on expired tokens; `test_auth` passes".
2. Set it: `sb goal set "<sentence>"`. The user can also start a prompt with `goal: ...`.
   Without either, the first substantial request of the session is taken as the goal.
3. Before each new step ask: does this move the check in step 1 closer to passing? If not, it is
   a side quest. Say so in one line and either drop it or ask whether to widen the goal.
4. When the user changes direction, restate the new goal in one line and set it again.
5. When the check passes, say so with the evidence and stop. Do not invent follow-on work.

`sb` is on PATH when the plugin is loaded by Claude Code. Elsewhere use the full path from
the session banner (`python3 <install-dir>/bin/sb`).

## Checks

- `sb goal` prints a sentence containing an observable check.
- Every file changed this session is explainable from that sentence.

## Output

```
GOAL     <outcome such that evidence>
STATUS   on track | drifted: <what and why> | met: <evidence>
```

## Pitfalls

- A goal with no check cannot be finished, only abandoned.
- "While I am here" improvements are drift. List them for the user instead of doing them.
- The periodic goal reminder is not an instruction to restart work; it is a comparison point.
