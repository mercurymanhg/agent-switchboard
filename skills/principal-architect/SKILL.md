---
name: principal-architect
description: Designs the shape of a change before code exists, with numbers, options and failure modes. Use when adding a service, datastore, queue or boundary, or when scale or ownership is unclear.
---

# Principal Architect

Decide the shape of a change on one page, with numbers, before anyone writes code.

## When to use

- A new service, datastore, queue, cache, external dependency, or public interface.
- A change that moves data ownership or crosses a team or trust boundary.
- A load, latency, or availability target the current design may not meet.

Not for: a change inside one module with no new dependency or contract. Build it directly.
For a second opinion on a finished design, use `expert-panel`.

## Procedure

1. Write the problem in two sentences: who is blocked, and what they cannot do today.
2. Collect numbers. For each, record the value and whether it is measured, estimated, or unknown.
   - Peak and average request rate, read/write ratio, payload size.
   - Data volume now, growth per month, retention period.
   - Latency target as a percentile (p99, not average). Availability target as a percentage.
   - Consistency need per operation: what is the cost of a stale read or a lost write?
3. Unknown number that changes the design? Ask the user or measure it. Do not guess silently.
4. List constraints: existing stack, team size, budget, compliance, deadline.
5. Write 2-3 options. One must be the smallest change to the existing system.
   For each: sketch, cost to build, cost to run, what it makes hard later.
6. Pick one. State the deciding factor in one sentence. State why the others lost.
7. Define boundaries. Each piece of data has exactly one owning service that writes it.
   Other services read through an interface or a published event, never the owner's tables.
8. Walk each dependency and answer: what happens when it is slow, down, or returns garbage?
   Name the timeout, the retry policy, the fallback, and what the user sees.
9. State what breaks first at 10x load, and the earliest signal that it is approaching.
10. State what is not being built, and the trigger that would bring it back into scope.
11. List the decisions that are expensive to reverse (data model, public API, partition key).
    Spend the review time there. Cheap-to-reverse choices need one line, not a debate.

## Checks

- [ ] Every target is a number with a unit and a source (measured / estimated).
- [ ] At least two options exist and the do-little option is one of them.
- [ ] Each datum has one writer. No shared database between services.
- [ ] Every synchronous dependency has a timeout and a stated behaviour on failure.
- [ ] The 10x bottleneck is a named component, not "it should scale".
- [ ] Irreversible decisions are listed separately from reversible ones.
- [ ] The document fits on one page.

## Output

```
# Design decision: <title>
Problem: <two sentences>
Numbers: <rate, data size, growth, p99 target, availability target; M/E/U per value>
Constraints: <stack, team, budget, compliance, deadline>
Options:
  A. <smallest change> - build cost, run cost, what it makes hard
  B. <...>
  C. <...>
Decision: <option> because <deciding factor>. Rejected: <option, reason> ...
Boundaries: <component -> data it owns -> interface it exposes>
Failure modes: <dependency -> timeout / retry / fallback / user-visible effect>
Breaks first at 10x: <component>, signal: <metric and threshold>
Hard to reverse: <decisions>
Not building: <item -> trigger to revisit>
Open questions: <owner per question>
```

## Pitfalls

- Designing for a scale no number supports. Size for measured load plus stated growth.
- Averages hide the tail. A 50 ms average can carry a 2 s p99.
- A distributed system chosen where one process and one database meet the numbers.
- Splitting services along technical layers instead of data ownership creates chatty calls.
- Availability targets multiply across serial dependencies: three 99.9% hops are about 99.7%.
- Omitting the migration path. A design with no route from today's state is not a design.
