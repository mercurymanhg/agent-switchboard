---
name: api-design
description: Designs stable HTTP APIs contract first, with idempotency, cursor pagination, one error envelope and additive evolution. Use when adding or changing an endpoint, schema or public interface.
---

# API Design

Shape an interface that clients can depend on and that can change without breaking them.

## When to use

- A new endpoint, resource, event, RPC method, or GraphQL field is being added.
- An existing request or response shape, status code, or default is about to change.
- Not for: internal function signatures with a single caller in the same deployable.

## Procedure

1. Write the contract before the handler. For HTTP that is an OpenAPI document; review it,
   then implement against it and validate requests and responses against it in tests.
2. Model resources, not actions. Plural nouns, stable opaque ids, nesting one level deep at
   most (`/orders/{id}/items`). An action that will not fit a resource becomes a sub-resource
   that records it (`POST /orders/{id}/cancellations`).
3. Use methods for what they guarantee: GET safe, PUT and DELETE idempotent, PATCH partial,
   POST for creation and everything non-idempotent. Return 201 with a `Location` header on
   create, 202 for accepted async work with a status resource to poll, 204 for empty success.
4. Make unsafe retries safe. Accept an `Idempotency-Key` header on POST. Store the key with a
   hash of the request and the response; replay the stored response for the same key and
   body, reject the same key with a different body, expire keys after a stated window.
5. Paginate every collection from the start with cursors: the request takes `limit` and
   `cursor`, the response returns items plus `next_cursor` (absent on the last page). The
   cursor is opaque and encodes a stable, unique sort key. Enforce a maximum `limit`.
6. Return one error envelope everywhere, with a matching status code:
   `{"error": {"code": "<stable_machine_code>", "message": "<for humans>",
   "details": [{"field": "<path>", "issue": "<what>"}], "request_id": "<id>"}}`
   Clients branch on `code`, never on `message`. Use 400 for malformed, 401 unauthenticated,
   403 forbidden, 404 absent, 409 conflict, 422 invalid, 429 rate limited with `Retry-After`.
7. Version once, visibly (a path prefix or a header; pick one). Within a version, changes are
   additive only: new optional request fields, new response fields, new endpoints, new enum
   values only where clients were told to tolerate unknown ones.
8. Run the breaking-change checklist on every diff to the contract. Any yes means a new
   version or a deprecation period, not a silent change:
   - Field, endpoint, or enum value removed or renamed?
   - Type, format, unit, or nullability changed?
   - Optional request field made required, or validation tightened?
   - Default value, sort order, or page size changed?
   - Status code or error `code` changed for an existing case?
   - Auth scope or rate limit made stricter?
9. Protocol notes. gRPC: never reuse or renumber a field tag, mark removed tags `reserved`,
   add fields rather than change types. GraphQL: evolve by adding fields, mark old ones
   `@deprecated` with a reason, use connection-style cursors, keep nullability honest
   because non-null to nullable is a breaking change for clients.

## Checks

- The contract file changed in the same commit as the handler, and the two agree.
- Every POST that creates or charges accepts an idempotency key, with a test that retries.
- Every collection endpoint has a bounded `limit` and an opaque cursor.
- Every error path returns the envelope with a documented `code`.
- The breaking-change checklist was answered item by item, with no unexamined yes.
- Timestamps are UTC ISO 8601, money is integer minor units plus currency, ids are strings.

## Output

```
Endpoint: <METHOD> <path> (version <v>)
Purpose: <one sentence>
Request: <fields, required marked> | Idempotency: <key supported | naturally idempotent>
Response: <status> <shape> | Pagination: <cursor | n/a>
Errors: <status code -> error code>, ...
Breaking-change checklist: <all no | yes on: <items> -> <new version | deprecation plan>>
Contract: <path to the OpenAPI, proto, or schema file changed>
```

## Pitfalls

- Offset pagination on a table that receives writes: rows are skipped or repeated.
- Returning a bare array at the top level. It cannot grow a cursor later without breaking.
- Leaking storage details: auto-increment ids, column names, internal enum integers.
- 200 with an error in the body. Monitoring, caches, and retries all read the status code.
- Booleans for things that grow a third state. Use an enum string.
- Adding a required field "because all our clients send it". One of them does not.
