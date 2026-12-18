---
name: debug
description: Finds root cause by reproducing, minimising, testing one ranked hypothesis at a time and bisecting, then fixes at the narrowest layer. Use when a bug, test failure or regression has no known cause.
---

# Debug

Find the cause of a failure by evidence, fix it at the narrowest responsible layer, and leave a
test that would catch its return.

## When to use

- A failure whose cause is unknown, intermittent, or disputed.
- A fix was already attempted and did not hold.
- A regression: it worked before and the breaking change is not identified.

Do not use it when the cause is already proven. Then make the fix and run `verify`.

## Procedure

1. Capture the failure exactly: the command, the input, the full error line, the expected result
   and the actual result. Do not paraphrase the error.
2. Reproduce it. Get one command that fails on demand. For an intermittent failure, measure the
   failure rate over repeated runs so a later fix can be judged against it.
3. Minimise. Remove input, configuration and code paths until the failure disappears, then
   restore the last removal. The smallest failing case usually points at the cause.
4. List hypotheses, each with the evidence for it and the cheapest observation that would refute
   it. Rank by evidence, not by ease of fixing. Check recent changes to the failing path first.
5. Test one hypothesis at a time. Change one thing, predict the result before running, run, and
   compare. A wrong prediction means the model of the system is wrong: stop and re-read the code.
6. If the failure is a regression with a known good revision, bisect instead of reasoning:
   `git bisect start`, `git bisect bad`, `git bisect good <rev>`, and with a scripted reproduction
   `git bisect run <cmd>`. Finish with `git bisect reset`.
7. If nothing separates the hypotheses, add observation at the boundary between the suspect
   components (log inputs and outputs), not inside each one. Remove it afterwards.
8. State the root cause as a mechanism: this input or state reaches this code, which does this,
   producing the failure. If you cannot say why the old code failed, the cause is not found.
9. Fix at the narrowest layer responsible. Search for every caller of the function being changed.
   One correction in the shared path beats a guard in each caller.
10. Write a regression test that fails without the fix and passes with it. Confirm both states.
11. Run the original reproduction and the surrounding test suite.

Stop after three failed hypotheses. Summarise what was ruled out and re-examine the assumptions
the hypotheses shared, starting with "the code that runs is the code I am reading".

## Checks

- [ ] The failure was reproduced before any change to the code.
- [ ] The root cause is stated as a mechanism, and explains every observed symptom.
- [ ] The regression test was seen failing before the fix and passing after it.
- [ ] The diff contains only the fix and the test. Diagnostic changes are removed.
- [ ] Other callers of the changed code were checked.
- [ ] For an intermittent failure, the post-fix run count is high enough to beat the old rate.

## Output

```
SYMPTOM: <exact error or wrong result> from <command>
REPRO: <command> - fails <n>/<n> runs
ROOT CAUSE: <path:line> - <mechanism in one or two sentences>
RULED OUT: <hypothesis> - <evidence that refuted it>
FIX: <path:line> - <what changed and why at this layer>
REGRESSION TEST: <path::name> - failed before fix, passes after
VERIFIED: <command> - <decisive output line>
REMAINING RISK: <related paths not covered, or none>
```

## Pitfalls

- Shotgun edits: several changes at once, so a pass cannot be attributed to any of them.
- Fixing where the error surfaces instead of where the bad value is produced.
- Guarding against the symptom (null check, retry, catch-and-ignore) and calling it a fix.
- Declaring an intermittent failure fixed after one passing run.
- Debugging stale state. Check that the build, cache and running process match the source.
- Reading more code when one printed value would settle the question.
