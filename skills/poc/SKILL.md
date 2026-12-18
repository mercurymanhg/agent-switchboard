---
name: poc
description: Builds a timeboxed proof of concept that tests one risky assumption end to end. Use when feasibility, performance or an integration is unproven and a decision depends on the answer.
---

# Proof of Concept

Answer one risky question with the least code that can answer it, then decide.

## When to use

- A decision is blocked on an unknown: can this library do X, is this fast enough, does this
  API behave as documented, do these two systems talk to each other.
- The cheapest way to find out is to run something, not to read more.

Not for: work whose outcome is already known, or a first production slice. If the code must
survive, build it properly with tests from the start.

## Procedure

1. State the assumption as one falsifiable sentence with a threshold.
   Example: "Service X returns search results for 1M documents in under 200 ms at p95."
2. Confirm with the user that this is the riskiest assumption. Testing a safe one wastes the box.
3. Set the timebox before writing code. Write down the stop time or step budget.
4. Write kill and continue criteria now, while unbiased:
   - Continue: the measurable result that makes the approach viable.
   - Kill: the result, or the timebox expiry, that ends it.
5. Build a walking skeleton: the thinnest path from real input to real output through the
   risky part. One input, one path, one output.
6. Hardcode everything not under test: config, auth, users, error handling, UI.
   Use real components only where the assumption lives. Fake the rest.
7. Keep it isolated: a separate directory or branch, clearly named as a PoC. No imports from
   it into production code, and no production secrets or production data.
8. Record each shortcut in a list as you take it. This list is a deliverable.
9. Measure against the criteria. Capture the raw numbers and how they were produced.
10. Write the demo steps: exact commands, expected output, time to run.
11. Report and stop. Recommend continue, kill, or one more bounded experiment.
12. If the decision is continue, the next step is a production design, not a cleanup of the PoC.

## Checks

- [ ] The assumption is one sentence with a number or a yes/no outcome.
- [ ] Kill and continue criteria were written before the first line of code.
- [ ] The result is measured, with the command that produced it.
- [ ] The shortcuts list exists and names every hardcoded value and skipped concern.
- [ ] The PoC lives apart from production code and is labelled as throwaway.
- [ ] The demo runs from a clean checkout with the documented commands.

## Output

```
# PoC: <name>
Assumption: <one falsifiable sentence with threshold>
Timebox: <budget> - used: <actual>
Continue if: <criterion>   Kill if: <criterion>

Result: <measured value> via `<command>`
Verdict: <continue | kill | one more experiment: <what, how long>>

Shortcuts taken (none of this is production-ready):
- <hardcoded / skipped item> - <what production needs instead>

Demo:
1. `<command>` -> <expected output>

Not proven: <what this PoC says nothing about>
If continuing: <what must be rebuilt, and what was learned that shapes the design>
```

## Pitfalls

- Proving the easy part. A PoC that avoids the risky component proves nothing.
- Scope growth: a second assumption needs its own PoC and its own timebox.
- Polishing. Error handling, tests, and structure in a PoC are cost with no information gain,
  except where they are the thing under test.
- Benchmarking on toy data. Latency on 100 rows says nothing about 100 million.
- Promotion by inertia. PoC code merged "temporarily" becomes production with every shortcut
  intact. Rebuild it; carry over the knowledge, not the files.
- Extending the timebox without a new decision from the user.
