---
name: jira
description: Reads and updates Jira Cloud issues with bounded JQL, field-limited fetches and transitions by id. Use when a Jira issue key appears or issues must be searched, created, linked or moved.
---

# Jira

Work with Jira Cloud issues while pulling only the fields the task needs.

## When to use

- An issue key such as `ABC-123` on an `atlassian.net` site must be read, updated, or linked.
- The user asks what is assigned, what is in a sprint, or wants a ticket written.
- Not for: Confluence pages (use `confluence`), or Jira Server/Data Center, whose API version
  and auth differ; confirm the deployment type before using the paths below.

## Procedure

1. Pick the access path in this order and stay on it for the session:
   1. A connected Jira connector on the host.
   2. An installed Jira CLI, if one is on the path. Read its help before use.
   3. REST v3 at `https://<site>.atlassian.net`, basic auth with account email and an API token
      read from environment variables. Never echo the token or write it into a file.
   4. None available: produce the JQL or the ticket text for the user to paste.
2. Fetch one issue with a field list, never the default full payload:
   `GET /rest/api/3/issue/{key}?fields=summary,status,assignee,description,issuelinks`
3. Search with JQL, title-first, small page:
   `GET /rest/api/3/search/jql?jql=<url-encoded>&fields=summary,status&maxResults=10`
   Older sites expose `/rest/api/3/search` instead; try that only if the first path is absent.
   JQL essentials:
   - `project = ABC AND status = "In Progress"`
   - `assignee = currentUser() AND statusCategory != Done ORDER BY updated DESC`
   - `summary ~ "login timeout"` first; widen to `text ~ "login timeout"` only if empty.
   - `issuekey in (ABC-1, ABC-2)` to batch known keys in one call.
4. Transitions are per workflow and addressed by id. List first, then post the id:
   `GET /rest/api/3/issue/{key}/transitions`
   `POST /rest/api/3/issue/{key}/transitions` with `{"transition": {"id": "<id>"}}`
   If the target status is not in the list, the workflow does not allow it from here. Say so.
5. Comment: `POST /rest/api/3/issue/{key}/comment`. In v3 the `body` is Atlassian Document
   Format, not a string. Minimal document:
   `{"body": {"type": "doc", "version": 1, "content": [{"type": "paragraph", "content":
   [{"type": "text", "text": "..."}]}]}}`
   The issue `description` field uses the same format on create and update.
6. Create: `POST /rest/api/3/issue` with `fields.project.key`, `fields.issuetype.name`,
   `fields.summary`, and an ADF `fields.description`. Required custom fields vary by project;
   on a 400, read the `errors` object and fill only what it names.
7. Link two issues: `POST /rest/api/3/issueLink` with a link type name plus `inwardIssue` and
   `outwardIssue` keys. Read an existing link on a nearby issue to get the exact type name.
8. Before any write, show the method, path, and body. Send only after confirmation, unless the
   user asked for that exact write.

## Checks

- Every read named its fields and capped `maxResults` at 20 or less.
- A transition was posted only with an id returned by the list call for that issue.
- Comment and description bodies are ADF documents with `type`, `version`, and `content`.
- The token never appeared in output, a file, or a literal command.
- Each write was confirmed or explicitly requested.

## Output

```
Issue: <KEY> - <summary>
Status: <status> | Assignee: <name or unassigned>
Acceptance criteria:
- <criterion>
Links: <KEY> (<link type>), ...
Action: <none | comment | transition to <status> (id <id>) | created <KEY>>
Payload: <method path + body, if a write is pending confirmation>
URL: https://<site>.atlassian.net/browse/<KEY>
```

## Pitfalls

- Posting a status name to the transitions endpoint. It takes a transition id, and ids differ
  between projects and issue types.
- Sending a plain string as `description` or comment `body` in v3. It is rejected.
- `text ~` on a large site returns noise. Scope by `project` and search `summary ~` first.
- Unquoted multi-word values in JQL. Quote statuses and phrases.
- Custom fields appear as `customfield_NNNNN`. Do not guess the number; read it from one issue
  fetched with that field visible, or ask.
- Pulling `comment` and `changelog` by default. Request them only when the task is about them.
