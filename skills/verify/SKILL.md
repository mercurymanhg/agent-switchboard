---
name: verify
description: Requires fresh evidence before any claim of done by running the real command and quoting the decisive output line. Use when about to say done, fixed, passing, or ready to merge.
---

# Verify

Before claiming completion, run the command that proves it and report what actually happened.

## When to use

- About to say done, fixed, working, passing, complete, or ready.
- Before a commit, a merge request, a handoff, or a report to the user.
- After a subagent or another tool reports success. Its report is a claim, not evidence.

Do not skip it because the change is small. Small changes break builds too.

## Procedure

1. Name the claim in one sentence ("the expired-token bug is fixed and no test regressed").
2. For each part of the claim, name the command whose output would show it false. If no such
   command exists, the claim cannot be verified: say so.
3. Run the real command, in full, now. Not a narrower one, not a dry run, not a run from before
   the last edit. Any edit after a run invalidates that run.
4. Read the exit status and the summary line. Check the counts: tests run, failed, skipped. Zero
   tests run is a failure of the check, not a pass.
5. Quote the decisive output line verbatim: the summary line, the exit status, or the response.
   One or two lines per command. Do not paste whole logs.
6. For a bug fix, also show that the original reproduction now succeeds, and that the regression
   test fails when the fix is reverted or was seen failing before the fix.
7. For behaviour a user sees, exercise it the way a user would: call the endpoint, run the CLI,
   load the page. Passing unit tests do not show that the feature is wired in.
8. Walk the done checklist below. Label every item with exactly one status:
   - PASSED: ran in this session after the last edit, output quoted.
   - FAILED: ran, did not pass, output quoted.
   - NOT RUN: with the reason (no environment, too slow, needs credentials, not applicable).
9. State the claim only as far as the evidence reaches. With any FAILED or NOT RUN item, report
   the status as partial and say what remains.

## Checks

Done checklist. Each item is PASSED, FAILED or NOT RUN:

- [ ] The acceptance check from the request or brief.
- [ ] Tests for the changed code, including any new test.
- [ ] The wider test suite the project runs in CI.
- [ ] Lint, format and type checks.
- [ ] Build or compile.
- [ ] The original reproduction, for a bug fix.
- [ ] The diff, re-read once: only intended changes, no debug output, no stray files, no secrets.
- [ ] Every requirement in the request is addressed or explicitly listed as not done.

## Output

```
CLAIM: <what is being asserted>
EVIDENCE:
  - <command> | PASSED | "<decisive output line>"
  - <command> | FAILED | "<decisive output line>"
  - <check> | NOT RUN | <reason>
REQUIREMENTS:
  - <requirement> - <met | not met | partly: detail>
STATUS: <verified | partial | not verified>
REMAINING: <what is unverified and how to verify it, or none>
```

## Pitfalls

- "Should work", "looks correct", "tests should pass". These report an expectation, not a result.
- Reporting a run from before the final edit.
- Running a subset and reporting it as the suite.
- Treating a clean compile or lint as proof of behaviour.
- Reading only the last line of output when failures were printed above it.
- Reporting NOT RUN items as passed by omission. Silence reads as success.
- Trusting a delegate's "all green" without checking its output or rerunning the command.
