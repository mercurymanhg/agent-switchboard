---
name: linear
description: Reads and updates Linear issues through narrow GraphQL queries, team workflow states and PR magic words. Use when an identifier like ENG-123 on Linear must be fetched, created, moved or linked.
---

# Linear

Query exactly the issue fields needed and keep branches and PRs linked to the issue.

## When to use

- An identifier such as `ENG-123` belongs to a Linear workspace, or a `linear.app` URL appears.
- Issues must be listed, filtered, created, moved between states, or commented on.
- Not for: the same identifier shape on Jira. Confirm the product before the first call.

## Procedure

1. Pick the access path in this order: a connected Linear connector; an installed Linear CLI
   (read its help first); the GraphQL API at `https://api.linear.app/graphql` with an API key
   read from an environment variable and sent in the `Authorization` header; otherwise produce
   the issue text for the user to paste. Never print the key.
2. Know the model before querying:
   - Team: owns issues, has a short key (`ENG`) that prefixes identifiers.
   - Workflow state: belongs to a team, has a name and a type. Types are `triage`, `backlog`,
     `unstarted`, `started`, `completed`, `canceled`. Names differ per team; types do not.
   - Cycle: a time-boxed iteration for one team. Project: cross-team grouping.
3. Fetch one issue by identifier, selecting only what is needed:
   ```graphql
   query { issue(id: "ENG-123") {
     id identifier title description url branchName state { name type } } }
   ```
4. Filter issues with a small page. GraphQL returns only the selected fields, so keep the
   selection short and paginate with `first` and `after`:
   ```graphql
   query { issues(first: 10, filter: {
       team: { key: { eq: "ENG" } }, state: { type: { eq: "started" } } }) {
     nodes { identifier title state { name } }
     pageInfo { hasNextPage endCursor } } }
   ```
   Search by title before anything broader: `title: { containsIgnoreCase: "timeout" }`.
5. Before changing state, read the team's states and take the id of the target:
   `team(id: "<teamId>") { states { nodes { id name type } } }`
6. Write with mutations, always asking for `success` and the identifier back:
   - `issueCreate(input: { teamId, title, description }) { success issue { identifier url } }`
   - `issueUpdate(id: "<issueId>", input: { stateId: "<stateId>" }) { success }`
   - `commentCreate(input: { issueId, body }) { success }`
   Descriptions and comments are Markdown.
7. Name the branch from the issue's `branchName` field so the workspace's convention is
   respected. Any branch containing the identifier links automatically when the git
   integration is on.
8. In the PR title or body use a magic word: `Fixes ENG-123`, `Closes ENG-123`, or
   `Resolves ENG-123` move the issue as the PR progresses and close it on merge. Use
   `Ref ENG-123` or `Part of ENG-123` to link without closing.
9. Before any mutation, show the mutation and its variables. Send after confirmation, unless
   the user asked for that exact write.

## Checks

- Each query selected named fields and set `first` to 20 or less.
- A state change used a state id read from that issue's team.
- Mutations returned `success: true` and the response was checked, not assumed.
- The branch name or PR text contains the identifier in a form Linear links.
- The API key never appeared in output or in a literal command.

## Output

```
Issue: <IDENTIFIER> - <title> [<state name> / <state type>]
Team: <key> | Cycle: <name or none>
Acceptance criteria:
- <criterion>
Branch: <branchName>
PR line: <Fixes | Ref> <IDENTIFIER>
Pending write: <mutation + variables, or none>
URL: <issue url>
```

## Pitfalls

- A GraphQL response can be HTTP 200 and still carry an `errors` array. Read it.
- Deep selections (issues with comments with users) are rate-limited by complexity. Stay flat.
- Using a closing magic word on a PR that only partly delivers the issue. Use `Part of`.
- Reusing a state id across teams. Ids are per team even when names match.
- Mutations take the issue's UUID `id`; fetch it with the identifier first if unsure.
