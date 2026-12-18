# Contributing

## Ground rules

- Standard library only. No runtime dependencies, no network calls, no model calls in hooks.
- A feature must be switchable and must say each thing at most once per session unless it is
  denying a call.
- A hook must never break a session: unknown input ends in exit 0 with no output.
- Tests first for behaviour changes. `python3 -m unittest discover -s tests` must pass.

## Adding a skill

1. Create `skills/<name>/SKILL.md` with `name` and a one-line `description` (at most 220
   characters, containing "Use when", no colon or double quote). The description is always in
   context, so it is the most expensive line in the file.
2. Add a route in `switchboard/routes.json` with a pack, a hint and patterns.
3. Add the skill to the table in `README.md`.
4. Add a router case to `tests/test_features.py`: one prompt that should match and, if a
   pattern is a common word, one that should not.

Keep skills tool-agnostic: say "a subagent, if the host supports them", not a host's tool name.
Include only commands and flags you have verified.

## Adding a feature

1. Write the handler in `switchboard/features.py` and add it to `PIPELINE`. Anything read from
   the repository is untrusted: bound it, never follow a symlink, never let it lower a guard.
2. Add its switch to `DEFAULTS["features"]` in `switchboard/config.py`.
3. Document it in the README switch table, the `switches` skill and `docs/CONFIGURATION.md`.
4. Test it end to end in `tests/test_dispatch.py`.

## Adding a host

1. Map its event names in `hosts.CANON`, its capabilities in `hosts.CAN_INJECT`, and its reply
   shape in `hosts.render`.
2. Add its hook file, skills folder and event names to `switchboard/install.py`.
3. Add fixture tests with payloads copied from the vendor's documentation, and record in
   `docs/COMPATIBILITY.md` whether it was run on the real CLI.

## Reporting a host mismatch

Open an issue with the host, its version, the event name and the JSON payload (redact
anything private). That payload becomes a test fixture.

## Pull requests

`main` is protected: changes arrive by pull request, the `ci` check must pass, history stays
linear (squash or rebase), and a code owner reviews. Keep a PR to one concern.
