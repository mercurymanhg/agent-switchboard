# Compatibility

What was verified, what was built from documentation, and what each host cannot do.

Vendor documentation was read on 18 December 2026. Hook systems change quickly; if this page
disagrees with a host's current behaviour, the host is right and this is a bug to report.

## Verification status

| Host | How it was checked |
|---|---|
| Claude Code | Plugin loaded with `--plugin-dir` in headless sessions: session banner, routing, the token-saver tip and state files observed. `claude plugin validate` passes. |
| Codex | Not run. Adapter and installer tested against payloads shaped as the Codex hooks reference describes. |
| Copilot CLI | Not run. Same approach, from the Copilot hooks configuration reference. |
| Cursor | Not run. Same approach, from the Cursor hooks reference. |
| Gemini CLI | Not run. Same approach, from the Gemini CLI hooks reference. |

## What each host supports

| Capability | Claude Code | Codex | Copilot CLI | Cursor | Gemini CLI |
|---|---|---|---|---|---|
| Context at session start | yes | yes | yes | yes | yes |
| Context on prompt submit | yes | yes | deferred | deferred | yes |
| Deny a shell command | yes | yes | yes | yes | yes |
| Context before a tool runs | yes | yes | deferred | deferred | deferred |
| Context after a tool runs | yes | yes | yes | yes | yes |
| Continue the turn at stop (verify gate) | yes | yes | no | yes | yes |

"Deferred" means the note is queued and delivered with the next tool result. See
[ARCHITECTURE.md](ARCHITECTURE.md#deferred-context).

## Per host

### Claude Code

Installed as a plugin. `hooks/hooks.json` uses `${CLAUDE_PLUGIN_ROOT}`. The plugin's `bin/`
directory puts `sb` on the shell tool's PATH.

### Codex

`sb install --host codex` writes `~/.codex/hooks.json` and links skills into
`~/.agents/skills`. Codex uses the same event names, snake_case fields and
`hookSpecificOutput` reply shape as Claude Code, so both share one adapter dialect. File edits
arrive as the `apply_patch` tool; the edited path is parsed from the patch header.

Codex documents that it accepts Claude-compatible plugin manifests and sets
`CLAUDE_PLUGIN_ROOT` for plugin hooks, so loading this repository as a plugin may also work.
That path is untested here; `sb install` is the supported one.

### Copilot CLI

`sb install --host copilot` writes its own file, `~/.copilot/hooks/switchboard.json`, and
links skills into `~/.copilot/skills`. Copilot's prompt hook cannot add context, so routing and
coaching notes arrive with the first tool result of the turn. The stop event has no documented
way to continue the turn, so `verify_gate` has no effect.

Copilot CLI documents that it reads `.claude-plugin/plugin.json` and
`.claude-plugin/marketplace.json`, so `copilot plugin marketplace add` on this repository may
also work. Untested here.

### Cursor

`sb install --host cursor` merges into `~/.cursor/hooks.json` and links skills into
`~/.cursor/skills`. The shell guard uses `beforeShellExecution`. Prompt-time notes are
deferred to `postToolUse`. The verify gate uses `followup_message` on `stop`, which Cursor caps
with its own loop limit.

### Gemini CLI

`sb install --host gemini` merges into `~/.gemini/settings.json` and links skills into
`~/.gemini/skills`. The shell guard is registered for `run_shell_command`. Timeouts are in
milliseconds in this host's schema.

### Hosts without hooks

`sb install --host <any> --rules` writes a managed block into `./AGENTS.md` between
`<!-- switchboard:begin -->` and `<!-- switchboard:end -->`. It carries the same guidance as
always-on rules. Re-running replaces the block; `sb uninstall --rules` removes it.

## Platforms

Tested in CI on Linux, macOS and Windows with Python 3.10 and 3.14. On Windows without the
symlink privilege, skills are copied instead of linked and marked so `sb uninstall` can remove
them.

## Known limits

- The context window size is a setting (`budget.window_tokens`, default 200,000), not detected.
  Set it if your model's window differs.
- Session memory is keyed by the session id the host reports. A host that issues a new id after
  compaction is treated as a new session and gets the previous-session digest instead.
- Hooks cannot make a host compact or fork a conversation. The layer advises at the right
  moment; the agent or the user acts.
