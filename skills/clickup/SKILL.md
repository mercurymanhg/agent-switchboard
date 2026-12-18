---
name: clickup
description: Reads and updates ClickUp tasks through API v2 with per-list statuses and bounded filters. Use when a ClickUp task id, custom id or list must be fetched, filtered, created or updated.
---

# ClickUp

Reach the right task through the hierarchy and write only with statuses that list accepts.

## When to use

- A ClickUp task id, a custom id such as `DEV-42`, or an `app.clickup.com` URL appears.
- Tasks in a list must be filtered, created, updated, or commented on.
- Not for: docs, goals, or time tracking; this skill covers tasks only.

## Procedure

1. Pick the access path in this order: a connected ClickUp connector; an installed CLI (read
   its help first); API v2 at `https://api.clickup.com/api/v2` with a token read from an
   environment variable and sent in the `Authorization` header; otherwise produce the task
   text for the user to paste. Never print the token.
2. Know the hierarchy: workspace > space > folder > list > task. Lists can also sit directly
   under a space. The API calls a workspace a `team`. Walk down only as far as needed:
   - `GET /team` for workspaces
   - `GET /team/{team_id}/space`
   - `GET /space/{space_id}/folder` and `GET /space/{space_id}/list` (folderless lists)
   - `GET /folder/{folder_id}/list`
   Prefer taking the list id from a URL the user already has over walking the tree.
3. Get one task: `GET /task/{task_id}`. For a custom id add
   `?custom_task_ids=true&team_id={team_id}`; without both parameters the lookup fails.
4. Read the list's statuses before any write: `GET /list/{list_id}` returns its `statuses`.
   Status names are defined per list and matched by name. Use the exact name returned.
5. Filter tasks in a list: `GET /list/{list_id}/task` with query parameters such as
   `statuses[]=<name>`, `assignees[]=<user_id>`, `include_closed=true`, and `page=0`.
   Pages are fixed-size and zero-indexed; stop at the first page unless the answer is missing.
   Filter on the server; do not fetch a whole list to filter locally.
6. Create: `POST /list/{list_id}/task` with JSON `name`, `description`, `status`,
   `assignees` (user ids), and optionally `priority` (1 urgent to 4 low).
7. Update: `PUT /task/{task_id}` with only the fields that change.
8. Comment: `POST /task/{task_id}/comment` with `comment_text`.
9. Responses are large. Keep only id, name, status, assignees, url, and the description, and
   drop the rest before reasoning over it.
10. Before any create, update, or comment, show the method, path, and JSON body. Send after
    confirmation, unless the user asked for that exact write.

## Checks

- The status sent in a write appears verbatim in that list's `statuses`.
- Custom id lookups carried both `custom_task_ids=true` and `team_id`.
- List reads were filtered server-side and stopped at one page where possible.
- Update bodies contained only changed fields.
- The token never appeared in output or in a literal command.
- Each write was confirmed or explicitly requested.

## Output

```
Task: <id or custom id> - <name> [<status>]
Location: <space> > <folder or none> > <list>
Assignees: <names or none>
Acceptance criteria:
- <criterion>
Allowed statuses: <name>, <name>, ...
Pending write: <method path + JSON body, or none>
URL: <task url>
```

## Pitfalls

- Assuming "in progress" or "done" exists. Each list defines its own names; a wrong name is
  rejected or lands the task somewhere unintended.
- Treating a custom id as a task id. They are different namespaces.
- Using a space or folder id where a list id is required. Tasks are created in lists only.
- Paging through a large list to find one task. Ask for the id or filter by status and
  assignee first.
- Sending the full fetched task back on update. Unchanged fields can be overwritten.
- Subtasks are omitted from list reads unless requested; say so if the count looks low.
