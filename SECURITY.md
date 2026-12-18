# Security

## What the secrets guard is

A check on shell commands before they run. It denies command shapes that print a credential
into the agent's transcript: reading env and credential files, dumping the environment, echoing
secret-named variables, and CLI calls that print a live token.

## What it is not

It is not a sandbox or a data-loss-prevention system.

- It recognises known command shapes, segment by segment. An unusual command, a script that
  reads the file itself, or an interpreter one-liner can get past it. Commands longer than
  20,000 characters are checked only up to that length.
- An agent that is determined to disable it can: it runs with your permissions and could edit
  your user config. The guard stops accidents, not adversaries.
- It inspects shell commands only. A host's file-read tool is governed by that host's own
  permission rules; configure those as well.
- It fails open. If the engine errors, the command is allowed and the error is logged to
  `~/.switchboard/errors.log`.

Use it to stop accidents. Keep real secrets out of reach with your host's permission settings
and a credential store.

## A repository is untrusted input

Files under `.switchboard/` come with whatever repository you open. The engine therefore:

- reads `secrets_guard` from your user config only, so a repo cannot switch it off, and picks
  the repository root (`.git`) over any nested `.switchboard/` directory;
- ignores config values of the wrong type instead of crashing on them;
- treats a repo's route patterns as literal keywords, never as regular expressions, and clips
  route names and hints;
- refuses to read `NOTES.md`, `HANDOFF.md` or `kb/INDEX.md`, or to write `SESSION.md`, through
  a symlink or outside the repository;
- caps how much repo text is injected and labels it as reference data, not instructions.

Text in those files still reaches the model, bounded and labelled. Treat a repository's
`.switchboard/` like its README: content from whoever wrote it.

## What the layer stores

Session state under `~/.switchboard/state/` holds the first 200 characters of the last 15
prompts, a goal of up to 240 characters, the paths of edited files, queued notes and counters.
Files are created readable by their owner only and are never sent anywhere. Sessions older
than 30 days are pruned. `sb memory clear` deletes sessions and counters for the current
project. If a project ran `sb init`, a copy of the current session is also written to
`.switchboard/memory/SESSION.md`, which the generated `.gitignore` excludes. Do not paste secrets into
prompts; they would be recorded there like any other text.

The engine makes no network calls and collects no telemetry.

## Reporting a problem

Please report a guard bypass that a reasonable user would hit by accident, or any way the
installer could damage a host's configuration, through a private security advisory on the
GitHub repository. Include the command or payload and the host.
