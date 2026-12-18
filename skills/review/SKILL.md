---
name: review
description: Reviews a diff in three independent blind passes for correctness, security and tests-and-scale, then merges them into one ranked ship or no-ship verdict. Use when reviewing a change before merge.
---

# Review

Review a change with three independent passes that cannot see each other, then issue one ranked
verdict.

## When to use

- A diff, branch or merge request is ready and has not been reviewed.
- The user asks for a review, a second opinion, or "what did I miss".
- Before merging your own change. The author's confidence is not evidence.

Do not use it for style-only feedback (run the formatter and linter) or for changes with no
diff yet.

## Procedure

1. Produce the diff once, against the merge base: `git diff <base>...HEAD`. Include the list of
   changed files. If the diff is very large, split it by directory and review each part.
2. If the host supports subagents, dispatch three in parallel: `reviewer-correctness`,
   `reviewer-security`, `reviewer-tests`. Give each ONLY the diff and the repository path.
   Never pass the conversation, the author's explanation, your own opinion of the change, or
   another reviewer's findings. Independence is the reason for three passes.
3. If the host does not support subagents, do three sequential passes yourself. Before each
   pass, set aside earlier findings and start from the diff with only that pass's checklist:
   - Correctness: does each hunk do what it claims; edge cases and error paths; callers and
     contracts of changed symbols; backward compatibility of APIs, schemas and stored data.
   - Security: untrusted input reaching queries, shells, paths, templates or deserialisers;
     missing or misplaced authorisation; secrets and personal data in code, logs or errors;
     widened permissions; new dependencies.
   - Tests and scale: would the tests fail if the change were broken; untested branches;
     behaviour at production volume (unbounded queries and loops, N+1 access, missing indexes,
     memory growth, missing timeouts, retries and concurrency).
4. Every finding needs a concrete failure scenario: this input or state leads to this wrong
   result. Discard findings that have no scenario, and findings about style or preference.
5. Merge. Deduplicate findings that share a root cause and keep the clearest statement. Verify
   each blocker yourself by reading the cited lines. Drop any that do not hold.
6. Assign severity:
   - blocker: wrong results, data loss, a security hole, or a broken contract on a real path.
   - major: fails under plausible conditions, or a guarded behaviour has no effective test.
   - minor: real but low impact. Safe to fix later.
7. Rank by severity, then by likelihood. Verdict is no-ship with any blocker, ship otherwise.
   List majors as conditions on the ship verdict.

## Checks

- [ ] Each pass received only the diff. No pass saw another's findings before the merge.
- [ ] Every finding has file:line, severity and a failure scenario.
- [ ] Every blocker was confirmed against the actual code.
- [ ] No finding is a style or naming preference.
- [ ] A pass with nothing to report says "no findings" explicitly.
- [ ] The verdict follows from the severities listed.

## Output

```
VERDICT: <ship | ship with conditions | no-ship>
FINDINGS (ranked):
  1. [blocker] <path:line> - <title> (pass: <correctness | security | tests>)
     Scenario: <input or state> -> <wrong result>
     Fix: <smallest change that removes the failure>
  2. [major] ...
PASSES: correctness <n findings> | security <n findings> | tests-and-scale <n findings>
NOT REVIEWED: <files or concerns outside the diff, or none>
```

## Pitfalls

- Briefing reviewers with what the change is meant to do. They then confirm the intent instead
  of reading the code.
- One combined pass labelled as three. Later axes inherit the first pass's blind spots.
- Padding the list with minors so the review looks thorough. A short list of real findings wins.
- Forwarding subagent findings unverified. They report mistakes in the same tone as facts.
- Reviewing only added lines. Deleted checks and changed callers are where regressions hide.
- Editing the code during review. Report, then fix in a separate step.
