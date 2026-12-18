---
name: prompt-polish
description: Rewrites a vague or typo-ridden prompt into a precise one, shows it, then acts on it without changing intent. Use when a request is ambiguous, misspelled, or lacks files and an acceptance check.
---

# Prompt Polish

Rewrite an unclear user prompt into a precise, checkable one, show the rewrite, and act on it.

## When to use

- The prompt has typos or shorthand that make a file, symbol or command name uncertain.
- It uses unresolved references ("that function", "the bug from before", "fix it").
- It gives no way to tell when the work is finished.

Do not use it when the prompt is already precise, when the user asked not to be rephrased, or as a
way to enlarge a small request. For multi-step work that needs scope and unknowns, use `brief`.

## Procedure

1. Restate the intent in one line, in the user's own terms. If two readings survive, choose the
   one most consistent with the repo state and the recent conversation, and record the other.
2. Resolve every reference to a real path or symbol with the cheapest lookup that settles it: a
   filename search first, then one content search. Do not read files to resolve a name.
3. Correct a misspelled identifier only when exactly one candidate in the repo matches. With two
   or more candidates, list them and choose by proximity to recently touched files.
4. Add one acceptance check: the command or observation that shows the request is satisfied.
5. Copy the user's stated constraints unchanged. Add a constraint only when the repo implies it
   (existing tests keep passing, the public signature stays).
6. Tag every element the user did not write with `[inferred]`, so a wrong guess is visible.
7. Show the corrected prompt in at most 10 lines, then act on it in the same turn.
8. Stop and ask only when the intent cannot be determined, or when the surviving readings lead to
   different destructive actions.

## Checks

- [ ] The intent line would be accepted by the user as "yes, that is what I meant".
- [ ] Every file and symbol named in the rewrite exists in the repo, or is marked as new.
- [ ] The acceptance check is runnable or observable.
- [ ] No requirement from the original is missing, and no requirement was added without a tag.
- [ ] The rewrite does not select a different technology, library or approach than the user named.
- [ ] The rewrite is shorter than 10 lines and the work started in the same turn.

## Output

```
ORIGINAL: <the user prompt, verbatim, first 200 characters>
INTENT: <one line>
CORRECTED PROMPT:
  Change: <what to do, naming path and symbol>
  Where: <files>
  Accept when: <command or observation>
  Constraints: <stated ones verbatim; inferred ones tagged [inferred]>
ALTERNATE READING: <the other reading, or none>
```

## Pitfalls

- Improving the request instead of clarifying it. "Fix the typo in the header" does not become
  "audit the header component".
- Fixing a typo into the wrong identifier because it was the first search hit.
- Dropping a constraint that looked odd. An odd constraint is still the user's constraint.
- Hiding guesses. An untagged inference reads as something the user said.
- Polishing a prompt that was already clear. That spends tokens and delays the work.
- Presenting the rewrite and then waiting. The rewrite is a visible checkpoint, not a gate.
