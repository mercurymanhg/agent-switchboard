# Configuration

Config is JSON. `sb` writes it for you; editing by hand is fine.

- Project: `<project>/.switchboard/config.json` (written by `sb on|off|set|profile`)
- User: `~/.switchboard/config.json` (add `--global`)
- Project overrides user; both override the defaults below.

```json
{
  "features": {
    "router": true,
    "coach": true,
    "goal": true,
    "memory": true,
    "kb": true,
    "budget": true,
    "secrets_guard": true,
    "noise_guard": true,
    "auto_review": true,
    "verify_gate": false
  },
  "packs": {
    "core": true, "quality": true, "experts": true,
    "delivery": true, "trackers": true, "languages": true
  },
  "router": {"max_suggestions": 3},
  "goal": {"remind_every": 8},
  "budget": {"window_tokens": 200000, "warn_at": [60, 80]},
  "noise_guard": {"large_output_chars": 20000},
  "auto_review": {"on": ["pr"]},
  "memory": {"max_inject_chars": 1500, "stale_days": 7}
}
```

| Key | Meaning |
|---|---|
| `router.max_suggestions` | Most skills suggested for one prompt |
| `goal.remind_every` | Re-surface the goal every N prompts; `0` disables the reminder |
| `budget.window_tokens` | Your model's context window |
| `budget.warn_at` | Percentages that trigger a warning; the last one recommends a handoff |
| `noise_guard.large_output_chars` | Tool output above this size is costed and flagged |
| `auto_review.on` | `pr`, `commit`, or both |
| `memory.max_inject_chars` | Upper bound on the digest injected at session start |
| `memory.stale_days` | A previous session older than this is not recalled |

## Profiles

| Profile | Features on |
|---|---|
| `lean` | router, secrets guard, noise guard, budget |
| `standard` | everything except the verify gate |
| `full` | everything |

## Packs

Turning a pack off stops the router suggesting its skills, and `sb install` stops linking them
into hosts that take skills from a folder. In Claude Code, plugin skills stay listed by the
host; the pack switch only quiets the router.

## Routes

`<project>/.switchboard/routes.json` is a list. An entry with the name of a built-in skill
replaces that route; `"disabled": true` removes it.

```json
[{"skill": "my-skill", "pack": "core", "hint": "shown next to the suggestion",
  "match": ["keyword", "a phrase"]}]
```

A route's score is the number of its `match` entries that hit; the highest scores are
suggested.

- **Project routes** (`<project>/.switchboard/routes.json`) arrive with a cloned repo, so they
  are treated as untrusted: each `match` entry is a literal keyword or phrase, matched
  case-insensitively as a whole word. At most 60 routes, 12 keywords each; hints are clipped to
  80 characters.
- **User routes** (`~/.switchboard/routes.json`) are yours, so `match` entries are Python
  regular expressions, matched case-insensitively. Wrap one in `(?-i:...)` for case-sensitive.

## What a project config cannot do

Project config is read from the repository, which may not be yours. It can switch ordinary
features and packs and tune thresholds. It cannot:

- turn off `secrets_guard` (the guard is read from user config only; `sb off secrets_guard
  --confirm` always writes user scope),
- raise `memory.max_inject_chars` above 4,000 or `router.max_suggestions` above 5,
- set a value of the wrong type (such values are ignored).

## Environment

| Variable | Effect |
|---|---|
| `SWITCHBOARD_OFF=1` | Disable every feature for processes that inherit it |
| `SWITCHBOARD_DISABLE=a,b` | Disable the listed features |
| `SWITCHBOARD_HOME` | Where user config and state live (default `~/.switchboard`) |
