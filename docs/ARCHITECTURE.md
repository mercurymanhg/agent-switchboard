# Architecture

## One sentence

A host fires a hook, an adapter turns its payload into one normalised event, a pipeline of
switchable features reacts, and the adapter renders the reply in that host's shape.

```
host hook ──stdin JSON──▶ hooks/run-hook.cmd ──▶ hooks/switchboard_hook.py
                                                      │
                                   switchboard/dispatch.py: handle()
                                                      │
        hosts.normalise() ─▶ Event ─▶ features.PIPELINE[event] ─▶ Reply ─▶ hosts.render()
                                          │                │
                                   config.load()     state (session, stats)
```

## Modules

| File | Responsibility |
|---|---|
| `switchboard/hosts.py` | Event-name map, payload normalisation, reply rendering, per-host capabilities |
| `switchboard/features.py` | The features and the pipeline that orders them |
| `switchboard/guards.py` | Shell-command analysis: credential exposure and unbounded output |
| `switchboard/config.py` | Switches: defaults, user config, project config, environment |
| `switchboard/state.py` | Session and stats files under the user's home |
| `switchboard/dispatch.py` | Hook entry point; fail-open error handling |
| `switchboard/cli.py` | `sb`: status, switches, dry-runs, watch, doctor |
| `switchboard/install.py` | Hook and skill wiring for hosts without plugin loading |
| `switchboard/routes.json` | Routing table: skill, pack, patterns, hint |

## Normalised events

| Canonical | Claude Code / Codex | Copilot CLI | Cursor | Gemini CLI |
|---|---|---|---|---|
| `session_start` | `SessionStart` | `sessionStart` | `sessionStart` | `SessionStart` |
| `prompt` | `UserPromptSubmit` | `userPromptSubmitted` | `beforeSubmitPrompt` | `BeforeAgent` |
| `pre_tool` | `PreToolUse` | `preToolUse` | `beforeShellExecution` | `BeforeTool` |
| `post_tool` | `PostToolUse` | `postToolUse` | `postToolUse` | `AfterTool` |
| `pre_compact` | `PreCompact` | `preCompact` | `preCompact` | `PreCompress` |
| `stop` | `Stop` | `agentStop` | `stop` | `AfterAgent` |

## Deferred context

Hosts differ on which events may add model-visible context. `hosts.CAN_INJECT` records this.
When a feature speaks on an event the host cannot inject on (a route suggestion on Copilot's
prompt event, for example), the dispatcher stores the note in the session's `pending` list and
delivers it on the next event that can carry it, normally the first tool result of the turn.
The queue is capped at six notes.

## The pipeline

Each canonical event has an ordered list of `(switch, handler)` pairs. A handler runs when its
switch is on; handlers with no switch are bookkeeping. A denial stops the pipeline.

```
session_start  banner, memory recall, knowledge-base index
prompt         goal, router, coach, budget, memory record, counters
pre_tool       secrets guard, noise guard
post_tool      noise guard, auto-review, memory record, counters, budget
pre_compact    reset once-per-session markers for budget and banner
stop           verify gate
```

Features are pure functions of `(event, config, session, reply, project root)`. None calls a
model or the network. "Say it once" is implemented by a `said` map in the session.

## Configuration precedence

```
built-in defaults
  < ~/.switchboard/config.json                  (sb ... --global)
  < <project>/.switchboard/config.json          (sb ...; untrusted, cannot lower a guard)
  < SWITCHBOARD_OFF, SWITCHBOARD_DISABLE        (environment)
```

The project root is the nearest ancestor of the working directory that contains `.git`; if
there is none, the nearest that contains a project `.switchboard/` directory.

## The secrets guard

`guards.secret_exposure` splits a command into pipeline segments on unquoted `;`, `|`, `&` and
newlines, keeping quotes and `$(...)` intact. Each segment is tokenised and judged by its own
command word: a reader given an env or credential file, an environment dump, a printer given a
secret-named variable, a CLI that prints a live token. A names-only form (`grep -c`,
`cut -d= -f1`) excuses only its own segment. `bash -c "..."` is unwrapped and checked.

## State

```
~/.switchboard/
  config.json
  errors.log                       hook failures, if any
  state/<project>-<hash>/
    sessions/<session-id>.json     goal, prompts (last 15), files (last 40), counters, pending
    stats.json                     counters shown by `sb stats`
```

State lives outside the repo so installing the layer never dirties a working tree. A project
opts in to repo-visible files with `sb init`; from then on a readable copy of the current
session is mirrored to `.switchboard/memory/SESSION.md` (gitignored by the generated
`.switchboard/.gitignore`).

Writes are atomic (temp file then rename) and last-writer-wins. Parallel tool hooks can drop a
counter increment. The data is advisory, so this is accepted rather than locked.

## Context budget

For hosts whose transcript is JSONL with usage records, the budget feature reads the last
record in the final 256 KB of the transcript and sums input, cache and output tokens. That is
the size of the last request, which is the context in use. When no usage record is found it
falls back to counting the characters the hooks themselves saw, and labels the figure as a
lower bound.

## Failure policy

A hook must never break the session it serves. Any exception is written to
`~/.switchboard/errors.log` and the hook exits 0 with no output. The launcher exits 0 when no
Python is found. The consequence is that the guards fail open: if the engine crashes, a command
the secrets guard would have denied is allowed. `sb doctor` reports a non-empty error log.

## Launcher

`hooks/run-hook.cmd` is one file read by two shells. `cmd.exe` runs the batch block at the top;
a POSIX shell treats that block as a heredoc and runs the lines after it. Both locate a
Python 3 and run `switchboard_hook.py`. There is no dependency on `jq`, Node or Git Bash.
