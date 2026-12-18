---
name: ci-cd
description: Designs and repairs CI/CD pipelines for fast feedback, least privilege and reproducibility. Use when writing or editing pipeline config, or when a job is failing, slow or flaky.
---

# CI/CD

Build pipelines that fail fast, leak nothing, and can be debugged from the last error line.

## When to use

- Creating or changing pipeline configuration (GitHub Actions, GitLab CI, Azure Pipelines).
- A job fails, hangs, is slow, or passes only on retry.

Not for: the release procedure itself (`deploy`) or infrastructure changes (`devops-iac`).

## Procedure

Fixing a failing job:

1. Read the cheapest evidence first: the name of the failing step, then the last 50 lines
   of that step only. Do not fetch the full log of the whole run.
   With the GitHub CLI: `gh run view <run-id> --log-failed`.
2. Classify: code failure, test failure, environment or dependency failure, config error,
   timeout, or flake.
3. Reproduce locally with the same command and versions before editing the pipeline.
4. Flake triage: re-run once. If it passes, it is a flake, not fixed. Find the cause
   (shared state, ordering, time, network) or quarantine the test with a tracked issue.
   Never add blanket retries to make a job green.

Designing or changing a pipeline:

5. Order stages by cost and signal: format and lint, then type check and unit tests, then
   build, then integration tests, then deploy. Cheap failures stop expensive stages.
6. Run independent jobs in parallel. Cancel superseded runs on the same branch.
7. Cache dependencies keyed on the lockfile hash. Never cache build outputs that depend on
   source without including the source in the key.
8. Use a matrix only for combinations that are supported and can differ. Each cell costs.
9. Set a timeout on every job. The platform default is usually hours.
10. Least privilege: declare token permissions explicitly, read-only by default, write only
    on the job that needs it. Prefer short-lived OIDC federation over stored cloud keys.
11. Pin third-party actions and reusable components to a full commit SHA, not a tag or
    branch. Pin container images by digest and tool versions exactly.
12. Secrets: from the platform's secret store only. Never echo them, never pass them on a
    command line, never expose them to jobs triggered by untrusted forks.
13. Mark the checks that gate merge as required, and protect the default branch.
14. Validate the config before pushing where a linter or dry-run exists.

## Checks

- [ ] The failing step and its error line are quoted, not paraphrased.
- [ ] The fix was reproduced locally or the reason it could not be is stated.
- [ ] Every job has a timeout and an explicit permissions block.
- [ ] No third-party action is referenced by mutable tag or branch.
- [ ] No secret is printed, and fork-triggered jobs cannot read secrets.
- [ ] Cache keys include the lockfile hash.
- [ ] Time to first failure signal is stated, before and after the change.

## Output

```
Pipeline: <file path, platform>
Problem: <failing step> - `<exact error line>`
Class: <code | test | environment | config | timeout | flake>
Cause: <mechanism>
Change: <diff summary>
Verified: <local repro command and result | re-run result>
Security: <permissions, pinning, secrets exposure reviewed: findings>
Timing: <first-failure time and total time, before -> after>
Left open: <quarantined tests, follow-ups>
```

## Pitfalls

- Workflows that run on pull requests from forks with write tokens or secrets in scope let
  untrusted code exfiltrate them. Check which trigger grants what.
- Interpolating untrusted input (branch names, PR titles) into a shell step is injection.
  Pass it through an environment variable instead.
- A cache restored from a broad fallback key can mask a missing dependency.
- `continue-on-error` and retry wrappers turn real failures into green builds.
- Tags are mutable. A pinned tag can change content without the config changing.
- CI passing on the merge commit is not the same as passing on the branch head.
- Debugging by pushing commits is slow and noisy. Reproduce locally first.
