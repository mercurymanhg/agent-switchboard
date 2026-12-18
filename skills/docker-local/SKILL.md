---
name: docker-local
description: Runs services and tests locally in containers with healthchecks, ephemeral data and cleanup. Use when code needs a database, broker or other dependency to run or be tested locally.
---

# Docker Local

Run dependencies and tests in containers so results are reproducible and nothing leaks.

## When to use

- Tests or a local run need a database, cache, broker, or another service.
- "Works on my machine" differences between developers or between local and CI.

Not for: pure unit tests with no I/O; run them directly. Not for cloud provider APIs; use
`cloud-emulator`.

## Procedure

1. Look for an existing compose file and reuse it. Do not write a second one.
2. Define dependencies only, pinned to an explicit image tag. Never `latest`.
3. Give every dependency a `healthcheck` that proves readiness, not just a running process
   (for example a real query, not a port probe). Set `interval`, `timeout`, `retries`.
4. Order startup with `depends_on` and `condition: service_healthy`. Do not use `sleep`.
5. Start and block until healthy:
   `docker compose up -d --wait`
6. Keep test data ephemeral: no named volume for test databases, or use `tmpfs` for the data
   directory. Each run starts from an empty store and applies migrations.
7. Avoid port conflicts: do not publish ports the tests do not need from the host. When
   publishing, let the engine choose (`"5432"` with no host part) and read it back with
   `docker compose port <service> <port>`. Use `-p <project>` to isolate parallel runs.
8. Run the suite one of two ways, and say which:
   - Against containers: tests on the host, connecting to published ports.
   - Inside a container: `docker compose run --rm <service> <test command>`, connecting to
     dependencies by service name on the compose network, not `localhost`.
9. On failure, read bounded evidence in this order:
   `docker compose ps`, then `docker compose logs --tail 50 <service>`,
   then `docker inspect <container>` for health status and exit code.
10. Clean up every time, including after failure:
    `docker compose down -v --remove-orphans`

## Checks

- [ ] `docker compose ps` shows every service healthy before tests start.
- [ ] No `sleep` is used to wait for readiness.
- [ ] Image tags are pinned.
- [ ] Two consecutive runs pass without manual cleanup between them.
- [ ] After `down -v`, `docker compose ps -a` lists nothing for the project.
- [ ] No credential in the compose file is a real one.

## Output

```
Stack: <services and image tags>
Mode: <tests on host against containers | tests inside container>
Start: `docker compose up -d --wait` -> <healthy | failed: service, reason>
Tests: `<command>` -> <passed/failed counts>
Failure evidence: <service, last relevant log lines, exit code>
Cleanup: `docker compose down -v --remove-orphans` -> <done>
Notes: <port mappings, platform overrides, anything a second run needs>
```

## Pitfalls

- `localhost` inside a container is the container itself. Use the service name.
- An amd64-only image on an arm64 host runs under emulation: slow, and some binaries crash.
  Prefer a multi-arch tag. Force with `platform: linux/amd64` only as a last resort.
- `down` without `-v` keeps volumes, so the next run inherits old data and passes or fails
  for the wrong reason.
- `-v` deletes named volumes. Confirm with the user if the project keeps data worth saving
  in one.
- Unbounded `docker compose logs` can dump megabytes. Always use `--tail`.
- A healthcheck command missing from the image (no `curl` in a slim image) reports unhealthy
  forever.
- Bind-mounted source trees are slow on non-Linux hosts and can shadow files built into
  the image.
- Exit code 137 usually means the container was killed for exceeding its memory limit.
