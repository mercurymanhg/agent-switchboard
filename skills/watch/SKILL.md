---
name: watch
description: Polls a command on an interval and reports only when the result changes, instead of burning a turn per check. Use when waiting on CI, a deploy, a build, a queue, or a service to come up.
---

# Watch

One call that waits, instead of ten that ask "is it done yet".

## When to use

- Waiting for something external: a CI run, a deployment, a container to become healthy, a
  queue to drain, a file to appear.
- Not for: work the host already notifies you about when it finishes (background tasks), or
  waits longer than the host's command timeout. For those use the host's scheduler or loop.

## Procedure

1. Write a check that exits 0 exactly when the wait is over, and prints little.
   - CI: `gh run view <id> --json status --jq .status | grep -q completed`
   - Service: `curl -sf http://localhost:8080/health`
   - Container: `docker inspect -f '{{.State.Health.Status}}' <name> | grep -q healthy`
2. Pick the interval from how fast the thing changes, not from impatience. A ten-minute build
   deserves 60 seconds, not 5.
3. Run it:
   ```
   sb watch --every 30 --timeout 900 --until success -- <check command>
   ```
   `--until success` stops on exit 0, `fail` on non-zero, `change` when output or exit code
   differs from the previous run. It prints the first result, each change, and the end.
4. Set `--timeout` below the host's own command limit; run it in the background if the host
   supports that, and continue other work.
5. On exit 124 (timed out) report the last state. Do not silently start another watch.
6. For recurring checks across sessions, use the host's own facility (a loop or scheduled task
   in hosts that have one, or cron) to invoke the same check command.

`sb` is on PATH when the plugin is loaded by Claude Code. Elsewhere use the full path from
the session banner (`python3 <install-dir>/bin/sb`).

## Checks

- The check command was run once by hand and its exit code means what you think.
- The timeout is finite and the interval is not shorter than the thing can change.

## Output

```
WATCHED  <what> every <n>s
RESULT   met after <n> runs | timed out, last state: <...>
```

## Pitfalls

- A check that greps for a word that also appears in the failure message never ends correctly.
- Polling a rate-limited API every few seconds gets the token throttled.
- Do not use watch to retry a failing command hoping it passes. That is a bug, not a wait.
