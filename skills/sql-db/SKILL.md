---
name: sql-db
description: Handles relational database work read-only by default, with schema inspection, EXPLAIN-led tuning and safe migrations. Use when querying data, fixing a slow query or changing a schema.
---

# SQL Database

Query, tune, and change relational databases without surprising whoever is on call.

## When to use

- Data must be inspected, a query written or debugged, or a slow query explained.
- A table, column, index, or constraint is being added, changed, or removed.
- Not for: document or key-value stores, or analytics warehouses whose cost model and locking
  differ; state the engine before applying engine-specific advice.

## Procedure

1. Establish where you are: engine and version, which environment, which role. Default to a
   read-only role or a read-only transaction. Treat any connection as production until
   proven otherwise. Never print the connection string or password.
2. Inspect the schema before querying. Read column types, nullability, keys, and indexes for
   the tables involved from the catalog (`information_schema.columns` is portable). Do not
   infer the schema from the ORM model or from a guess.
3. Put `LIMIT` (or the engine's equivalent) on every exploratory query. Select named columns,
   not `*`. Count with a bounded predicate before pulling rows.
4. Before optimising, run `EXPLAIN` and read it: scan type per table, estimated against
   actual rows, sort and join methods. Variants that execute the statement to get real
   timings must not be run on a write outside a transaction that is rolled back.
5. Design indexes from the query, not the table:
   - Equality columns first, then the range or sort column.
   - A composite index serves its leftmost prefixes only.
   - Wrapping the column in a function or implicit cast disables a plain index on it.
   - Every index slows writes. Remove one that no query uses before adding another.
6. Detect N+1: one query for a list followed by one query per row. Confirm by counting
   statements for a single request. Fix with a join, an `IN` batch, or the ORM's eager load.
7. Transactions: keep them short, never hold one across a network call or user wait. Pick the
   isolation level deliberately; the default often permits non-repeatable reads. Take locks
   in a consistent order and retry on serialisation or deadlock errors.
8. Migrate in expand-then-contract steps, each deployable alone:
   1. Expand: add the new column or table as nullable or with a cheap default.
   2. Write to both old and new from the application.
   3. Backfill in small batches by key range, committing each batch, with a pause between.
   4. Switch reads to the new shape and verify.
   5. Contract: drop the old shape in a later release.
   Avoid long locks: set a lock timeout, build indexes with the engine's online option, add
   constraints as not-validated and validate separately where the engine supports it.
9. Destructive SQL (`DROP`, `TRUNCATE`, `DELETE` or `UPDATE` without a narrow `WHERE`, schema
   changes on a shared database) is never run without explicit confirmation. Show the exact
   statement, the row count it will touch from a prior `SELECT COUNT(*)`, and the rollback.

## Checks

- The environment and role were stated before the first statement.
- Every exploratory query had a row limit and a column list.
- An optimisation claim is backed by before and after plans, not by intuition.
- Each migration step is reversible, or its irreversibility is stated and confirmed.
- Backfills are batched and resumable; no single statement rewrites the whole table.
- No destructive statement ran without the user confirming that exact statement.

## Output

```
Engine / environment / role: <engine> / <env> / <read-only | read-write>
Schema facts used: <table(columns, keys, indexes)>
Query: <the SQL>
Plan: <before -> after: scan type, rows, cost or time>
Change: <index or migration step, with the lock it takes and for how long>
Rollback: <statement or step>
Awaiting confirmation: <exact destructive statement + affected row count, or none>
```

## Pitfalls

- `SELECT *` in application code: breaks on column changes and defeats covering indexes.
- `NOT IN` against a subquery that can return `NULL` matches nothing.
- `OFFSET` pagination on deep pages scans and discards every skipped row. Use keyset.
- Adding a `NOT NULL` column with a volatile default, or changing a column type, can rewrite
  the table under an exclusive lock.
- Renaming a column in one step breaks every running instance of the old code.
- A plan measured on a small development dataset says little about production.
- An `UPDATE` tested with a `SELECT` using a different `WHERE` clause.
