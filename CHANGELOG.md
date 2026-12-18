# Changelog

## 0.1.0

First release.

- Engine: host adapter for Claude Code, Codex, Copilot CLI, Cursor and Gemini CLI, with
  deferred delivery where a host cannot inject context on an event.
- Features behind switches: router, coach, goal, memory, kb, budget, secrets guard, noise
  guard, auto-review, verify gate.
- `sb` CLI: status, on/off, profiles, set, init, goal, memory, stats, route and guard dry-runs,
  watch, doctor, install and uninstall.
- 46 skills in six packs and 7 agents.
- Repositories are treated as untrusted input: project config cannot lower the secrets guard,
  project routes are keywords, and repo files are never read or written through symlinks.
