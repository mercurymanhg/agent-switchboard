---
name: repo-onboarding
description: Builds a one-screen map of an unfamiliar repo from manifests, CI, entry points and one test run, without reading the whole tree. Use when starting work in a codebase you have not seen.
---

# Repo Onboarding

Get productive in an unfamiliar repository with the fewest reads, and leave a one-screen map.

## When to use

- First task in a repo, or in a part of a monorepo, that you have not worked in.
- Before estimating or planning a change whose location is unknown.

Do not use it when a current map already exists in the conversation or in agent instruction
files, or for a question a single search answers.

## Procedure

1. Read agent and contributor instructions first if present: agent instruction files at the root,
   the contributing guide, then the first screen of the README. They override anything you infer.
2. List the top two directory levels only. Ignore dependency, build output and vendored
   directories. Note the size of each top-level directory by file count, not by reading it.
3. Read the manifests: package or build file, lockfile name (not contents), language version
   file, container and compose files. Extract language, framework, package manager, scripts.
4. Read the CI configuration. It is the authoritative list of commands that must pass: install,
   lint, type-check, test, build. Prefer CI commands over README commands when they differ.
5. Find entry points: the main or server start file, the CLI entry, the route or handler
   registration, the job or worker registration, and the schema or migration directory.
6. Run the test command once. Record the pass, fail and skip counts and the duration. Failures
   that exist before your change are the baseline. Do not fix them unasked.
7. Trace one representative request or command from entry point to storage or output, reading
   only the files on that path. This yields the layering and the naming scheme.
8. Select the 5-10 files a change is most likely to touch or depend on, and write one line each.
9. Stop. Write the map. Read further only when a specific task requires a specific file.

Budget: roughly 15 file reads and one test run. If the budget runs out, write the map with the
gaps marked.

## Checks

- [ ] Install, test, lint and build commands are recorded and taken from CI or the manifest.
- [ ] The test command was run and the baseline result is recorded, or the blocker is stated.
- [ ] Every entry point listed is a real path.
- [ ] The key-file list has 5-10 entries, each with a reason.
- [ ] The map fits on one screen (about 40 lines).
- [ ] No directory was read file by file.

## Output

```
REPO: <name> - <one-line purpose>
STACK: <language and version> | <framework> | <package manager> | <datastore>
COMMANDS: install <cmd> | test <cmd> | lint <cmd> | build <cmd> | run <cmd>
BASELINE: <passed>/<failed>/<skipped> in <duration>, or not run because <reason>
LAYOUT:
  <dir>/ - <role>
ENTRY POINTS:
  <path> - <what starts here>
KEY FILES:
  <path> - <why it matters>
FLOW: <entry> -> <layer> -> <layer> -> <storage or output>
CONVENTIONS: <naming, error handling, test location, anything enforced by lint>
GAPS: <what was not examined>
```

## Pitfalls

- Reading the tree top to bottom. Most files are irrelevant to the first task.
- Trusting the README over CI. README commands rot. CI commands run on every change.
- Skipping the test run, then being unable to tell your failures from existing ones.
- Mapping generated or vendored code as if it were authored here.
- Treating the map as documentation to commit. It is working context unless the user asks.
- Continuing to explore after the map is sufficient for the task at hand.
