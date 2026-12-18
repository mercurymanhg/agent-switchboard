## Switchboard rules

These apply when hooks are unavailable; with hooks installed the same guidance arrives only
when relevant.

- Substantial or vague request: state GOAL / DONE WHEN / SCOPE in at most four lines, then
  proceed. Ask only when a wrong assumption would be costly to undo.
- Load a skill before work it covers: `debug` for failures, `review` after opening a PR,
  `principal-architect` before a design, the language skill for the file type in hand,
  `work-tracker` when a ticket is named. Skills are in the `skills/` folder of this toolkit.
- Bound all output: `git log --oneline -n 20`, `| tail -40` on builds and tests, `--tail 100`
  on logs, quiet flags on installers. Search, then read ranges, not whole files.
- Never run a command that prints a credential: no `cat .env`, bare `env`/`printenv`,
  `echo $SECRET`, or token-printing CLI calls. Check presence without printing the value.
- Before saying done: run the relevant test or lint and quote the decisive output line.
- Durable decisions go in `.switchboard/memory/NOTES.md`; non-obvious repo facts in
  `.switchboard/kb/`; when stopping mid-task write `.switchboard/memory/HANDOFF.md`.
