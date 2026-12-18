---
name: work-tracker
description: Detects the team tracker and routes to the matching skill, with one shared ticket workflow. Use when work references a ticket id or a ticket must be fetched, written, linked or updated.
---

# Work Tracker

Find out which tracker the team uses, hand off to its skill, and keep code tied to the ticket.

## When to use

- A ticket id appears in the request, branch, or commit history.
- The user says "the ticket", "the story", "the board" without naming a product.
- A ticket must be written, linked to a branch or PR, or moved at the end of work.
- Not for: a tracker the user already named (go straight to that skill), or work with no ticket
  where the user has not asked for one.

## Procedure

1. Detect the tracker from local evidence, cheapest first. Stop at the first strong signal.
   - Current branch name and the last 20 commit subjects: `ABC-123` means Jira or Linear,
     `AB#123` means Azure DevOps, `#123` means GitHub Issues, `CU-<id>` means ClickUp.
   - PR and issue templates, contributing guide, CI config: look for tracker hostnames
     (`atlassian.net`, `dev.azure.com`, `linear.app`, `app.clickup.com`, `github.com/.../issues`).
   - The git remote host: an Azure Repos remote implies Azure Boards.
   - Connectors the host has connected and CLIs on the path.
2. `ABC-123` is ambiguous between Jira and Linear. Resolve it with a hostname or a connected
   connector. If still ambiguous, ask one question; do not guess.
3. Route: `jira`, `azure-devops`, `linear`, `clickup`, or `github-issues`. That skill owns
   access order, query syntax, and field names.
4. Before coding, fetch the ticket: title, description, acceptance criteria, status, and linked
   items only. Restate the acceptance criteria as a checklist. If there are none, write them
   and get the user to agree before starting.
5. Link the work: put the ticket id in the branch name and in the PR title or body, using the
   tracker's own linking syntax so the link is created automatically.
6. At the end, update the ticket with evidence: what changed, the PR link, how it was verified,
   and each acceptance criterion marked met or not met. Then propose the status move.
7. Every write goes through the confirmation rule in the tracker skill: show the exact payload,
   then wait, unless the user already asked for that specific write.
8. When writing a new ticket in any tracker, use this template:

```
Title: <verb + object, under 70 chars>

Problem
<what is wrong or missing, for whom, and how it shows up. One short paragraph.>

Acceptance criteria
- [ ] <observable behaviour, testable by someone who did not write the code>
- [ ] <one behaviour per line>

Out of scope
- <the adjacent thing a reader would assume is included>

Notes
<links, repro steps, constraints. No secrets, no personal data.>
```

## Checks

- The tracker was identified from evidence, and the evidence can be named.
- Acceptance criteria existed, or were agreed, before the first edit.
- The branch or PR carries the ticket id in the form the tracker auto-links.
- The final ticket update cites evidence for each criterion, not just "done".
- No write was sent without the payload being shown or explicitly requested.

## Output

```
Tracker: <name> (evidence: <branch name | template | remote | connector>)
Ticket: <id> - <title> [<status>]
Acceptance criteria:
- [x] <criterion> - <evidence>
- [ ] <criterion> - <why not met>
Linked: <branch> / <PR URL>
Proposed update: <comment text and status move, awaiting confirmation | sent>
```

## Pitfalls

- Fetching the whole board to find one ticket. Fetch by id, or search by title with a small page.
- Treating the ticket title as the requirement. The criteria are the requirement.
- Moving a ticket to done because the code merged. Done means the criteria are verified.
- Pasting logs, tokens, customer names, or stack traces with data into a ticket.
- Detecting once and assuming it holds for a monorepo. Different directories can use different
  trackers; re-check when the ticket id format changes.
