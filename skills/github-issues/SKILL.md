---
name: github-issues
description: Works with GitHub issues, pull requests, projects and CI through gh with bounded JSON output. Use when an issue or PR must be found, written, linked or its failing checks read.
---

# GitHub Issues

Drive issues, pull requests, and CI from the command line with output cut to named fields.

## When to use

- The tracker is GitHub Issues or a GitHub Project, or a `#123` reference appears.
- An issue or PR must be searched, read, created, commented on, or closed by a PR.
- A check failed and the cause must be read from the run log.
- Not for: local branching and commit hygiene, or trackers that merely mirror into GitHub.

## Procedure

1. Pick the access path in this order: a connected GitHub connector; the `gh` CLI (confirm
   with `gh auth status`); the REST API with a token read from an environment variable;
   otherwise produce the issue or PR text for the user to paste.
2. Bound every read with `--json <fields>` and, where useful, `--jq`, plus `--limit`:
   `gh issue list --search "timeout in:title is:open" --json number,title,labels --limit 10`
   `gh issue view 123 --json title,body,state,labels,milestone`
   Add `--comments` to `gh issue view` only when the discussion matters.
3. Search title-first, then widen. Useful qualifiers: `is:open`, `is:closed`, `in:title`,
   `in:body`, `label:bug`, `assignee:@me`, `author:<login>`, `no:assignee`,
   `milestone:"<name>"`, `sort:updated-desc`. The same qualifiers work in `gh pr list`.
4. Create an issue with explicit metadata, reading valid values first:
   `gh label list --limit 50 --json name --jq ".[].name"`
   `gh issue create --title "..." --body "..." --label bug --milestone "<name>"`
   Search for a duplicate by title before creating.
5. Comment: `gh issue comment 123 --body "..."`. Pass long bodies from a file with
   `--body-file` rather than a shell-quoted string.
6. Open a PR that closes its issue. Put a closing keyword in the body: `Closes #123`,
   `Fixes #123`, or `Resolves #123`. Cross-repository form: `Fixes owner/repo#123`.
   `gh pr create --title "..." --body-file <file> --base <branch> --draft`
   Use `Refs #123` when the PR is only part of the work.
7. Check a PR cheaply:
   `gh pr view 45 --json state,mergeable,reviewDecision,statusCheckRollup`
   `gh pr checks 45`
8. Read a CI failure, failed steps only:
   `gh run list --branch <branch> --limit 5 --json databaseId,name,conclusion`
   `gh run view <run-id> --log-failed`
   Pipe the log through a tail or a search for the first error; do not load it whole.
9. Projects: `gh project item-list <number> --owner <owner> --limit 20` to read,
   `gh project item-add <number> --owner <owner> --url <issue-or-pr-url>` to add. The token
   needs the `project` scope; if the call is refused, report that rather than retrying.
10. Before any create, comment, edit, close, or merge, show the exact command and body. Run it
    after confirmation, unless the user asked for that exact write.

## Checks

- Every list or view call named its JSON fields and set a limit of 20 or less.
- Labels and milestones used exist in the repository.
- The PR body contains a closing keyword only if the PR fully resolves the issue.
- Only failed-step logs were read, and the decisive error line is quoted.
- No token was printed; no secret or personal data went into an issue, PR, or comment.

## Output

```
Issue: #<number> - <title> [<state>] labels: <a, b> milestone: <name or none>
Acceptance criteria:
- <criterion>
PR: #<number> <URL> (<Closes | Refs> #<issue>) review: <decision> checks: <pass | fail>
CI: run <id> job "<name>" step "<name>": <first decisive error line>
Pending write: <exact command, or none>
```

## Pitfalls

- Closing keywords act only when the PR merges into the default branch.
- A keyword must precede each issue: `Fixes #1, fixes #2`, not `Fixes #1, #2`.
- `gh issue list` without `--json` prints a table that wraps and wastes context.
- Mentioning a user with `@login` in generated text notifies a real person. Avoid it unless
  the user asked for the mention.
- `--log-failed` on a matrix build still returns every failed job. Narrow to one job first.
- Issue and PR numbers share one sequence; `#45` may be either. Check before commenting.
