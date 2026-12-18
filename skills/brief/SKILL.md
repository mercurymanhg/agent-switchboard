---
name: brief
description: Turns a loose request into a one-screen brief with goal, done-when, constraints, out of scope and unknowns. Use when a task is substantial or ambiguous, before the first edit.
---

# Brief

Convert a loose request into a one-screen contract so the work is judged against stated criteria
instead of guesses.

## When to use

- The task touches more than one file, takes more than a few steps, or has two reasonable readings.
- The request names a symptom or a wish, not an outcome ("make it faster", "clean this up").
- Before delegating work: the brief is the handoff.

Skip it for one-line edits, pure questions, and tasks that already state their acceptance check.

## Procedure

1. Extract the outcome the user wants, not the mechanism they suggested.
2. Ground the brief with at most a few cheap lookups (a file listing, one search, the named file)
   so it cites real paths and symbols. Do not explore beyond what the brief needs.
3. Write GOAL as one sentence naming the observable change. Two goals means two briefs.
4. Write DONE WHEN as 1-4 checks, each with a command or observation that returns pass or fail.
   "Works correctly" is not a check. "Login with an expired token returns 401" is.
5. Write CONSTRAINTS: what must not change (public API, schema, dependencies, performance budget,
   style rules), taken from the request and from the repo.
6. Write OUT OF SCOPE: adjacent work you noticed and will not do.
7. Write UNKNOWNS: each question the repo cannot settle, paired with the assumption you will
   proceed on and what changes if the assumption is wrong.
8. Decide whether to stop. Wait for an answer only when an unknown gates an action that is
   destructive, irreversible, touches production or shared state, spends money, or would be mostly
   discarded if the assumption is wrong. Otherwise show the brief and proceed in the same turn.
9. Work against the brief. When new information invalidates a line, amend that line explicitly,
   then continue. At the end, report against each DONE WHEN item.

## Checks

- [ ] GOAL is one sentence and names an observable outcome.
- [ ] Every DONE WHEN item can be run or observed, and none restates the goal.
- [ ] Every UNKNOWN carries an assumption. None is a bare question.
- [ ] OUT OF SCOPE has at least one entry or says "nothing adjacent found".
- [ ] The brief fits on one screen (about 25 lines).
- [ ] Any stop-and-ask is justified by one of the conditions in step 8.

## Output

```
GOAL: <one sentence>
DONE WHEN:
  - <check> (verify: <command or observation>)
CONSTRAINTS:
  - <what must not change>
OUT OF SCOPE:
  - <adjacent work not being done>
UNKNOWNS:
  - <question> -> assuming <assumption>; if wrong, <what changes>
PROCEEDING: <yes | blocked on <unknown> because <condition from step 8>>
```

## Pitfalls

- Asking five clarifying questions where a stated assumption would do. A question costs a round
  trip. An assumption costs one line and is corrected just as easily.
- Done-when items only the author can judge ("code is clean").
- Copying the user's proposed mechanism into GOAL. If they said "add a cache" and the outcome is
  "p95 under 200 ms", the goal is the latency.
- Widening scope silently mid-task. Amend the brief or leave the work out.
- A brief longer than the change it describes.
