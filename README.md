# Switchboard

**The intelligent layer between you and your AI coding agent.**

Switchboard sits in the hook points of Claude Code, Codex, Copilot CLI, Cursor and Gemini CLI.
It routes each prompt to the right skill, coaches vague prompts, keeps session memory in local
files so it survives compaction, watches the context budget, blocks commands that would leak a
credential, flags commands that waste tokens, and queues a review when a PR opens.

Every behaviour is behind a switch. The engine is about 1,800 lines of standard-library Python:
no model calls, no network, no dependencies, no telemetry.

```
you ── prompt ──▶ ┌───────────── Switchboard ─────────────┐ ──▶ agent
                  │ router · coach · goal · memory · kb    │
agent ── tool ──▶ │ secrets guard · token saver · budget   │ ──▶ tool
                  │ auto-review · verify gate              │
                  └──── sb on|off <switch> · sb stats ─────┘
```

## Why it is different

Most packs are a pile of skills, or one clever hook. Switchboard is the layer that decides what
reaches the model, and it is built around four rules.

1. **Say it once.** A skill route, a token tip and a budget warning are each delivered one time
   per session, not on every prompt. An always-on layer must not become the noise it removes.
2. **Deterministic, not another model.** Routing and guards are regular expressions and file
   reads. A hook adds tens of milliseconds and zero tokens of its own reasoning.
3. **One engine, every host.** Hosts disagree on event names, payload fields and reply shapes.
   An adapter normalises them, so the same features run everywhere. Where a host cannot accept
   context on an event, the note is queued and delivered on the next event that can.
4. **Measured, not claimed.** `sb stats` reports what the layer did in your repo. This README
   quotes no percentage savings, because none were measured on your workload.

## Install

**Claude Code**

```bash
claude plugin marketplace add mercurymanhg/agent-switchboard
claude plugin install switchboard@agent-switchboard
```

**Codex, Copilot CLI, Cursor, Gemini CLI**

```bash
git clone https://github.com/mercurymanhg/agent-switchboard ~/.switchboard/app
python3 ~/.switchboard/app/bin/sb install --host auto    # or codex | copilot | cursor | gemini | all
```

`sb install` writes the host's own hook file and links the skills into its skills folder. It
keeps hooks that are not its own, backs the file up once, and `sb uninstall` reverses it. Add
`--dry-run` to see the changes first.

**Any other agent that reads `AGENTS.md`**

```bash
python3 ~/.switchboard/app/bin/sb install --host codex --rules   # adds a managed block to ./AGENTS.md
```

**Skills only**, through the [skills CLI](https://github.com/vercel-labs/skills):
`npx skills add mercurymanhg/agent-switchboard`

Requires Python 3.10 or newer. Restart the agent after installing.

## Host support

| Host | Skills | Hooks | Status |
|---|---|---|---|
| Claude Code | plugin | plugin | Verified in a live session |
| Codex | `~/.agents/skills` | `~/.codex/hooks.json` | Built to the documented format; fixture-tested |
| Copilot CLI | `~/.copilot/skills` | `~/.copilot/hooks/switchboard.json` | Built to the documented format; fixture-tested |
| Cursor | `~/.cursor/skills` | `~/.cursor/hooks.json` | Built to the documented format; fixture-tested |
| Gemini CLI | `~/.gemini/skills` | `~/.gemini/settings.json` | Built to the documented format; fixture-tested |

"Fixture-tested" means the adapter is tested against payloads shaped as each vendor documents
them, not against the vendor's CLI. If a host behaves differently, please open an issue with
the payload. Details and known limits per host are in
[docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

## The switches

| Switch | What it does | Default |
|---|---|---|
| `router` | Suggests up to three matching skills for the prompt | on |
| `coach` | Asks for a goal and a success check when a prompt is vague or sprawling | on |
| `goal` | Keeps one session goal and re-surfaces it every few prompts | on |
| `memory` | Records prompts and edited files; restores them after compaction or restart | on |
| `kb` | Loads the repo knowledge-base index at session start | on |
| `budget` | Warns at 60% and 80% of the context window | on |
| `secrets_guard` | Denies shell commands that would print a credential | on |
| `noise_guard` | Flags unbounded commands before they run; costs oversized output after | on |
| `auto_review` | Queues a three-pass review after a PR is opened | on |
| `verify_gate` | Asks for test evidence before a turn ends, once per batch of edits | off |

```bash
sb status                          # what is on, and where config and state live
sb off coach                       # this project
sb off pack:trackers --global      # stop suggesting a whole skill pack, everywhere
sb profile lean                    # presets: lean | standard | full
sb set budget.window_tokens 1000000
sb stats                           # what the layer did here
sb route "fix the flaky upload"    # dry-run the router and coach
sb guard "cat .env"                # dry-run the guards
```

The agent can run these too: ask it to "turn the coach off" and the `switches` skill does it.
It cannot switch off `secrets_guard` without `--confirm`, which the skill reserves for an
explicit request from you; that guard is stored at user scope only, so no repo can lower it. Start a prompt with `!raw` to bypass the layer once, or set
`SWITCHBOARD_OFF=1` for a shell.

## Memory and knowledge

- **Session memory** is automatic. Goal, recent prompts and edited files are written to
  `~/.switchboard/state/` on every event and injected as a bounded digest after compaction, or
  at the start of the next session in the same project. Nothing is written into your repo
  unless you opt in.
- **`sb init`** creates `.switchboard/` in the project: `config.json`, `routes.json`,
  `kb/INDEX.md`, `memory/NOTES.md`. Commit it to share switches, routes and knowledge with the
  team.
- **Handoff**: the `handoff` skill writes `.switchboard/memory/HANDOFF.md`; the next session
  loads it at start.

## Skills

46 skills in six packs. Only their one-line descriptions are always in context (about 2,200
tokens for all of them, estimated at four characters per token); a body loads when it is used.

| Pack | Skills |
|---|---|
| **core** | `brief` `prompt-polish` `goal` `memory` `handoff` `context-diet` `fork` `kb` `switches` `watch` `web-research` `standards` `repo-onboarding` |
| **quality** | `debug` `test-strategy` `verify` `review` `security` `api-design` `sql-db` |
| **experts** | `principal-architect` `principal-engineer` `expert-panel` |
| **delivery** | `poc` `docker-local` `cloud-emulator` `deploy` `ci-cd` `devops-iac` `observability` `incident` |
| **trackers** | `work-tracker` `jira` `confluence` `azure-devops` `linear` `clickup` `github-issues` |
| **languages** | `frontend` `typescript` `python` `go` `cpp` `rust` `java-kotlin` `dotnet` |

Agents: `reviewer-correctness`, `reviewer-security`, `reviewer-tests` (three blind review
passes), `architect-hyperscale`, `architect-enterprise`, `architect-data` (the expert panel),
and `scout` (a cheap read-only code locator).

The expert lenses apply publicly documented practice (the Google SRE books, the Azure and AWS
Well-Architected Frameworks, Oracle Maximum Availability Architecture). They are not affiliated
with or endorsed by those companies.

## Make it yours

Add your own skill and teach the router about it in `.switchboard/routes.json`:

```json
[
  {"skill": "payments-domain", "pack": "core", "hint": "ledger rules and idempotency keys",
   "match": ["ledger", "payout", "idempotency key"]},
  {"skill": "jira", "disabled": true}
]
```

Entries override built-in routes by skill name. Project routes match whole keywords; routes in
`~/.switchboard/routes.json` may use regular expressions. Thresholds, review triggers and the
goal reminder interval are all config: see [docs/CONFIGURATION.md](docs/CONFIGURATION.md).

A repository is untrusted input. Its `.switchboard/` can tune the layer and add routes and
notes, but it cannot switch off `secrets_guard`, raise the output ceilings, supply regular
expressions, or have a symlinked file read into context.

## What the guards catch

```text
$ sb guard "cat .env"
secrets: DENY - reads an env file

$ sb guard 'curl -H "Authorization: Bearer $(gh auth token)" -s https://api.github.com/user'
secrets: allow                      # consumed inside $(...), never printed

$ sb guard "git log"
secrets: allow
noise:   unbounded `git log`; add `--oneline -n 20`
```

The secrets guard is a seatbelt against accidental leaks into a transcript, not a sandbox. It
matches known command shapes and can be evaded by a determined process. See
[SECURITY.md](SECURITY.md).

## How it works

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) covers the adapter, the pipeline and the state
files. [docs/RESEARCH.md](docs/RESEARCH.md) records the survey of existing packs and host
formats that shaped the design, with sources.

## Development

```bash
python3 -m unittest discover -s tests     # no dependencies
claude plugin validate .
```

The tests cover every host dialect, every guard rule, the installer against existing host
configs, and lint all shipped skills. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT
