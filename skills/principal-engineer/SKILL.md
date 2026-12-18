---
name: principal-engineer
description: Reviews a diff or plan for behaviour under production load, failure and change. Use when code touches a hot path, concurrency, external calls, queues, schemas or rollout.
---

# Principal Engineer

Apply a staff-level scalability and operability checklist to a concrete diff or plan.

## When to use

- A diff or plan touching request paths, background jobs, external calls, or stored data.
- Before merge of anything that runs at production volume or cannot be trivially reverted.

Not for: style, naming, or formatting review. Not for choosing the architecture; use
`principal-architect` first when the shape itself is in question.

## Procedure

1. Read the whole diff and every caller of each changed function. Do not review from a summary.
2. Establish volume: calls per second on this path, rows per table, items per batch.
   Unknown? Ask, or read it from metrics. Mark findings that depend on an assumed volume.
3. Walk the checklist. Skip an item only when it clearly does not apply.
   - Hot path: work inside loops, allocations per request, synchronous I/O, lock scope.
   - Queries: N+1 patterns, missing index for each new predicate, unbounded result sets.
   - Pagination: every list endpoint and batch read has a limit. Prefer keyset over offset.
   - Concurrency: shared mutable state, check-then-act races, lock ordering, pool exhaustion.
   - Idempotency: every operation that can be retried or redelivered is safe to run twice.
     Look for an idempotency key or a unique constraint, not a hope.
   - Timeouts: every network call has one, and it is shorter than the caller's timeout.
   - Retries: bounded count, exponential backoff with jitter, only on retryable errors,
     at one layer only. Stacked retries multiply load during an outage.
   - Backpressure: bounded queues and pools, a defined behaviour when full (reject or shed).
   - Failure handling: partial failure in a batch, poison messages, dead-letter path.
   - Schema evolution: old code runs against new schema and new code against old schema.
     New columns nullable or defaulted. No rename or drop in the same release as the code.
   - Rollout: flag or staged exposure, and a rollback that works after data has been written.
   - Operability: log line with a correlation id at the failure point, a metric for the new
     path, config changeable without a deploy where that matters.
4. For each finding, write the concrete failure scenario: trigger, mechanism, consequence.
   No scenario means no finding. Drop it.
5. Rank: data loss or corruption, then outage, then degraded performance, then toil.
6. Give the smallest fix per finding. Do not redesign what you were asked to review.

## Checks

- [ ] Every changed function's callers were read.
- [ ] Each finding names file, line, trigger, and consequence.
- [ ] Every new network call has a timeout visible in the diff or in a cited default.
- [ ] Every new query has an index that covers its predicate, or a stated row bound.
- [ ] A rollback path exists that tolerates data written by the new code.
- [ ] Findings that depend on assumed volume say so.

## Output

```
Verdict: <ship | ship after fixes | do not ship>
Volume assumed: <rate, row counts; measured or estimated>

Findings (ranked):
1. [data-loss|outage|perf|toil] <file:line> <one-line title>
   Scenario: <trigger> -> <mechanism> -> <consequence>
   Fix: <smallest change>
2. ...

Checked and clean: <checklist items that passed>
Not checked: <items skipped and why>
Rollback: <how, and what data state it leaves>
```

## Pitfalls

- Retrying a non-idempotent write. The first attempt may have succeeded before the timeout.
- Offset pagination on a large table: cost grows with the page number and rows shift mid-scan.
- A timeout on the client but none on the pool acquire or the DNS lookup.
- Holding a lock or a transaction open across a network call.
- Unbounded in-memory queue: it converts overload into an out-of-memory crash.
- Fan-out without a concurrency limit turns one slow request into a dependency outage.
- Reporting twenty low-value findings buries the one that loses data. Cut to what matters.
