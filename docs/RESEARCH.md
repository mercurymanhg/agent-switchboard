# Research notes

The survey that shaped the design. Sources were read on 18 December 2026. Star counts come
from aggregator pages that disagree with each other and are given only as rough scale.

## Question

What do existing agent plugin and skill packs do, how do the hosts differ, and what is missing
that a new layer should provide?

## Findings

### 1. Skills are portable; hooks are not

- `SKILL.md` is an open format: a folder with a `SKILL.md` file. It was released by Anthropic
  in December 2025 and is described at [agentskills.io](https://agentskills.io/). Adoption
  counts vary by source from 16 to more than 30 tools
  ([DEV guide, March 2026](https://dev.to/serenitiesai/ai-agent-skills-guide-2026-build-skills-for-16-ai-tools-1jea),
  [noqta, April 2026](https://www.noqta.tn/en/news/skill-md-open-standard-30-ai-coding-tools-adoption-2026)).
- Plugin manifests are converging. Codex documents a portable root `plugin.json` and states it
  "also accepts legacy and Claude-compatible manifests"
  ([OpenAI: build plugins](https://developers.openai.com/codex/plugins/build)). Copilot CLI
  reads `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`
  ([GitHub: CLI plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference)).
  Cursor loads spec-conformant Agent Plugins ([Cursor: plugins](https://cursor.com/docs/plugins)).
- Hooks have no interoperability specification. Event names, payload fields and reply shapes
  differ per host: `UserPromptSubmit` / `userPromptSubmitted` / `beforeSubmitPrompt` /
  `BeforeAgent` are the same moment
  ([Codex hooks](https://learn.chatgpt.com/docs/hooks.md),
  [Copilot hooks](https://docs.github.com/en/copilot/reference/hooks-configuration),
  [Gemini CLI hooks](https://geminicli.com/docs/hooks/reference/),
  [hook convergence write-up](https://codex.danielvaughan.com/2026/06/25/agent-hook-convergence-codex-cli-claude-code-gemini-cli-kiro-opencode-portable-governance/)).
- Hosts also differ in what a hook may do. Copilot's prompt hook cannot add context; its
  `sessionStart` and `postToolUse` can. Cursor's `beforeSubmitPrompt` can block but not inject.

**Consequence for the design:** ship skills in the open format, and put one adapter in front of
one engine for hooks, with a per-host capability table and a queue for context that cannot be
delivered on the event where it was produced.

### 2. The popular packs each solve one axis

| Pack | Axis | Approximate scale |
|---|---|---|
| obra/superpowers | Development methodology as skills | about 330k stars |
| caveman | Terse output to cut output tokens | about 99k stars |
| addyosmani/agent-skills | Engineering-practice skills | about 89k stars |

Sources: [DeployHQ roundup, checked 3 December 2026](https://www.deployhq.com/blog/best-claude-code-skills-plugins),
[aimultiple directory](https://aimultiple.com/claude-plugins),
[firecrawl list](https://www.firecrawl.dev/blog/best-claude-code-plugins).

Each adds instructions on its own axis. Rationing what reaches the model across several
installed packs is outside the scope of any one of them.

### 3. Gaps

1. **No arbiter.** Nothing deduplicates or rations what several stacked packs inject.
2. **No cross-host hook layer.** Hook-based features are usually written for one host.
3. **Memory without a model.** Memory tools were not surveyed in depth here. The design bet is
   that a deterministic journal covers the common case, "what was I doing before compaction",
   at no cost.
4. **Switches are per-pack.** Disabling one behaviour usually means uninstalling a plugin.
5. **Claims are unmeasured.** Token-saving figures are quoted without a way to check them
   locally.

## Design decisions that follow

| Decision | Reason |
|---|---|
| Deterministic engine, no model call in any hook | Latency and cost of the layer itself must be near zero |
| Each note once per session | An always-on layer must ration its own output |
| Adapter with a capability table and deferred delivery | One feature set across hosts with different hook powers |
| State under the home directory, repo files only on opt-in | Installing a layer must not dirty a working tree |
| Every feature behind a switch, project and user scope | Teams and individuals tune without forking |
| `sb stats` instead of headline percentages | Report what happened in this repo |
| Guards fail open | A layer that can break a session gets uninstalled |

## Confidence and gaps

- High: the Claude Code path, verified in live sessions.
- Medium: other hosts. Built from vendor references and tested against fixtures, not run on
  the vendors' CLIs. Codex's user skills directory is given as both `~/.agents/skills` and
  `~/.codex/skills` by different secondary sources; this project uses `~/.agents/skills`.
- Unresolved: whether a Claude-format `hooks/hooks.json` inside a plugin is executed unchanged
  by Codex and Copilot CLI when the repository is added as a plugin. Their docs imply
  compatibility without stating it.
