---
name: fork
description: Splits independent or context-heavy work into subagents or a fresh session with a written brief. Use when tasks are parallel, a side quest would bloat context, or the session should restart.
---

# Fork

Move work out of this context when it does not need this context.

## When to use

- Two or more tasks share no state and could run at once.
- A side investigation would fill the context with material the main task will not need.
- Context is near its limit and the task is not finished.
- Not for: a lookup of two or three tool calls, or steps that depend on each other's results.

## Procedure

1. Choose the kind of fork.
   - Subagent, when the host supports them: best for search, review, and parallel research.
     Only the conclusion comes back.
   - Fresh session: best when this context is full. Write a `handoff` first.
   - Isolated worktree (`git worktree add ../<name> -b <branch>`): when parallel work edits
     files, so the copies cannot collide.
2. Write the brief. It is the only context the fork has:
   ```
   GOAL        <outcome and how to know it is reached>
   ALREADY     <what is known or ruled out, so it is not redone>
   SCOPE       <files or directories; what must not be touched>
   RETURN      <exact shape of the answer, with a size limit>
   ```
3. Give a reviewer the artefact, never your conclusion. A fork handed a hypothesis returns it
   confirmed.
4. Launch independent forks together, not one after another.
5. Verify what comes back. A fork reports mistakes in the same confident tone as findings; check
   the load-bearing claim yourself before acting on it.
6. Do not redo the delegated work while waiting. Carry on with what does not depend on it.

## Checks

- Each fork could be understood by someone who never saw this conversation.
- No two forks write to the same files without separate worktrees.
- The returned claim you are about to rely on was checked against the code.

## Output

```
FORKED   <n> x <kind>: <one line each>
MERGED   <what each returned, what was verified>
```

## Pitfalls

- Forking costs a full context each time. Three agents for a job one grep would do is waste.
- Vague briefs produce confident, irrelevant answers.
- Hosts cannot be forced to fork from a hook. Switchboard advises; you make the call.
