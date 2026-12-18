---
name: cloud-emulator
description: Tests cloud-dependent code against local emulators with a guard that fails closed on real endpoints. Use when code calls AWS, Azure or Google Cloud APIs and needs local or CI testing.
---

# Cloud Emulator

Exercise cloud SDK code locally, with a guarantee that no test can reach a real account.

## When to use

- Integration tests for code that calls object storage, queues, pub/sub, or NoSQL APIs.
- Local development without cloud credentials, cost, or shared-environment collisions.

Not for: validating IAM policy, quotas, latency, or managed-service behaviour. Emulators do
not model those. Test them in a real, isolated sandbox account.

## Procedure

1. Pick the narrowest emulator that covers the APIs in use.
   - AWS, multiple services: LocalStack. Default endpoint `http://localhost:4566`.
   - DynamoDB only: DynamoDB Local (`amazon/dynamodb-local`, port 8000).
   - S3-compatible storage only: MinIO (API on port 9000).
   - Azure Blob, Queue, Table: Azurite (ports 10000, 10001, 10002).
   - Google Cloud: `gcloud beta emulators pubsub start`, `firestore start`, `bigtable start`.
2. Run it as a container with a pinned tag and a healthcheck. See `docker-local`.
3. Point the SDK at the emulator through configuration, never by editing call sites.
   - AWS: set an endpoint override on the client, or `--endpoint-url` on the CLI. Recent SDKs
     and CLI v2 also read `AWS_ENDPOINT_URL`. Use dummy credentials such as `test` / `test`
     and set a region.
   - S3 on LocalStack or MinIO: enable path-style addressing.
   - Azurite: connection string `UseDevelopmentStorage=true`.
   - Google Cloud: set `PUBSUB_EMULATOR_HOST`, `FIRESTORE_EMULATOR_HOST`, or
     `BIGTABLE_EMULATOR_HOST`. The client libraries detect these.
4. Add the fail-closed guard. It runs once, before any test:
   - Assert the resolved endpoint host is `localhost`, `127.0.0.1`, or the emulator's
     service name. Abort the run otherwise.
   - Unset real credential variables and profile selection in the test process, then set
     the dummy ones. A missing override must cause an auth failure, not a real call.
   - Where the test runner allows it, block outbound network except to the emulator.
5. Create resources (buckets, tables, topics) in test setup, with unique names per run.
6. Prove the guard works: remove the endpoint override once and confirm the suite aborts
   before sending a request.
7. List what the emulator does not cover, and name where that gets tested instead.

## Checks

- [ ] The guard aborts the run when the endpoint override is absent.
- [ ] No real credential, profile, or account id appears in test config or environment.
- [ ] The endpoint comes from configuration; production code paths are unchanged.
- [ ] Emulator image tag is pinned and the emulator is healthy before tests start.
- [ ] Each test creates and removes its own resources.
- [ ] Parity gaps are written down with a plan to cover them.

## Output

```
Emulator: <name, image tag, endpoint>
Services covered: <list>
SDK wiring: <env var or client option used>
Guard: <where it lives; result of the remove-override test>
Tests: `<command>` -> <passed/failed>
Not covered by emulation: <IAM, quotas, service X feature Y>
Covered instead by: <sandbox account test | manual check | nothing yet>
```

## Pitfalls

- Default credential chains. With no override, the SDK may pick up real credentials from a
  profile, environment, or instance metadata and succeed against production.
- Emulators accept requests real IAM would deny. A green local run says nothing about
  permissions.
- Feature coverage varies by service and by emulator edition. Verify the specific API call
  before relying on it; an unimplemented call may return a stub success.
- Consistency and limits differ: emulators are usually immediate, unthrottled, and unsized.
  Code that passes locally can still fail on eventual consistency or item-size limits.
- Virtual-hosted S3 URLs do not resolve against `localhost`. Use path-style.
- The Google Cloud emulators need `gcloud` components installed, and some need a Java runtime.
- Emulator state persisting between runs hides setup bugs. Start empty.
