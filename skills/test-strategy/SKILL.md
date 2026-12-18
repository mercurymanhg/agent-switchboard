---
name: test-strategy
description: Decides what to test and at which level, then proves each test would fail if the code broke using a hand mutation check. Use when adding tests, judging coverage, or triaging a flaky test.
---

# Test Strategy

Choose the smallest set of tests that would catch real breakage, and prove each one can fail.

## When to use

- New or changed behaviour needs tests and the right level is unclear.
- Existing tests pass but confidence in them is low.
- A test is flaky, slow, or fails only in CI.

Do not use it for pure renames, formatting, or generated code.

## Procedure

1. List the behaviours the change must guarantee, as observable outcomes at a public boundary.
   Test those. Do not test private helpers, framework code, or the mock.
2. Pick the lowest level that can observe each behaviour:
   - Unit: pure logic, branching, parsing, calculation. Most tests belong here.
   - Integration: anything whose risk is at a seam: database queries, serialisation, HTTP
     contracts, queues, file system. Use the real component where the repo's setup allows.
   - End to end: a few critical user paths only. Never for branch coverage.
3. Enumerate edge cases per input, then keep the ones the code can actually mishandle:
   empty, single, many; zero, negative, maximum, off by one at each boundary; null or missing;
   duplicates; unicode and whitespace; malformed and oversized input; time zones, daylight
   saving and month ends; concurrency and repeated delivery; partial failure and timeout;
   unauthorised and cross-tenant access.
4. Write each test with one reason to fail, and a name that states the behaviour and condition.
5. Mutation check by hand, for every new test of non-trivial logic:
   a. Break the code under test in the way the test claims to guard: invert the condition, shift
      the boundary by one, return a constant, delete the call.
   b. Run that test. It must fail, with a message that points at the behaviour.
   c. Restore the code and confirm the test passes. Confirm the diff holds no mutation.
   A test that survives the mutation asserts nothing useful. Fix the assertion or delete it.
6. Flaky test triage. Run it repeatedly in isolation, then in the suite, then in reverse or
   random order if the runner supports it. Classify by what changes the outcome:
   - Fails alone: time, randomness, network, or an unawaited asynchronous operation.
   - Fails only in the suite: shared state, test ordering, leaked fixtures, port or file reuse.
   - Fails only in CI: resource limits, parallelism, locale, time zone, missing service.
   Fix the cause. Retries and longer sleeps hide it. Quarantine only with a recorded reason.
7. Run the full affected suite once and record the result.

## Checks

- [ ] Each test maps to a listed behaviour. Each listed behaviour has a test or a stated reason.
- [ ] Every new test was seen failing against mutated or pre-fix code.
- [ ] Assertions check outcomes, not that a mock was called with what the test itself supplied.
- [ ] No test depends on wall-clock time, test order, or an external network.
- [ ] Boundary values on both sides of each limit are covered.
- [ ] The working tree contains no leftover mutation.

## Output

```
BEHAVIOURS:
  - <behaviour> -> <unit | integration | e2e> -> <test path::name>
EDGE CASES COVERED: <list>
EDGE CASES SKIPPED: <case> - <why the code cannot mishandle it>
MUTATION CHECK:
  - <test> | mutation: <what was broken> | <failed as expected | SURVIVED>
FLAKY: <test> | class: <alone | suite | CI> | cause: <cause> | fix: <fix>
RUN: <command> - <passed>/<failed>/<skipped>
GAPS: <behaviour not tested and the risk accepted>
```

## Pitfalls

- Coverage as the goal. A line executed without a meaningful assertion is not tested.
- Mocking the thing under test, or mocking so much that the test restates the implementation.
- Snapshot assertions nobody reads, approved on every change.
- One test asserting ten things, so a failure does not say which behaviour broke.
- End-to-end tests for logic a unit test covers in milliseconds.
- Skipping the mutation check because the test "obviously" works.
