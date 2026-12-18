---
name: azure-devops
description: Works with Azure DevOps Boards, Repos and Pipelines through the az CLI with bounded output. Use when a work item, AB#123 link, Azure Repos pull request or failed pipeline run is involved.
---

# Azure DevOps

Read and update work items, pull requests, and pipeline runs without flooding the context.

## When to use

- The remote is on `dev.azure.com` or `visualstudio.com`, or a commit mentions `AB#123`.
- A work item must be fetched, queried, created, or moved; a PR opened; a failed run read.
- Not for: Azure resource management, or repositories hosted on GitHub with no Boards link.

## Procedure

1. Pick the access path in this order: a connected Azure DevOps connector; the `az` CLI with
   the `azure-devops` extension (`az extension add --name azure-devops`); the REST API under
   `https://dev.azure.com/{organization}`; otherwise produce text for the user to paste.
   For unattended CLI use the extension reads a personal access token from the
   `AZURE_DEVOPS_EXT_PAT` environment variable. Never print it.
2. Set defaults once so later commands stay short:
   `az devops configure --defaults organization=https://dev.azure.com/<org> project=<project>`
3. Bound every command with the global `--query` (JMESPath) and `-o tsv` or `-o json`.
   Fetch one work item:
   `az boards work-item show --id 123 --query "fields.{t:\"System.Title\",s:\"System.State\"}"`
   Core fields: `System.Title`, `System.State`, `System.AssignedTo`, `System.WorkItemType`,
   `System.Description`. Acceptance criteria usually live in
   `Microsoft.VSTS.Common.AcceptanceCriteria`.
4. Query with WIQL. Select only the columns needed and order by change date:
   `az boards query --wiql "SELECT [System.Id], [System.Title], [System.State] FROM WorkItems
   WHERE [System.AssignedTo] = @Me AND [System.State] <> 'Closed'
   ORDER BY [System.ChangedDate] DESC"`
   Narrow by title with `[System.Title] CONTAINS 'timeout'`. Field names go in brackets,
   string values in single quotes.
5. Write work items:
   `az boards work-item create --type "User Story" --title "..." --description "..."`
   `az boards work-item update --id 123 --state "Active" --discussion "..."`
   State names depend on the process template. Read the current state of a sibling item
   rather than assuming "Done" or "Closed" exists.
6. Link code to a work item with `AB#123` in a commit message or PR description. On Azure
   Repos, attach directly at PR creation:
   `az repos pr create --title "..." --description "..." --source-branch <branch>
   --target-branch <branch> --work-items 123`
   Add `--draft` when checks have not passed yet.
7. Read a failed pipeline run cheaply:
   - `az pipelines runs list --branch <branch> --top 5 --query "[].{id:id,result:result}"`
   - `az pipelines runs show --id <runId> --query "{result:result,status:status}"`
   - Fetch the run's build timeline through the REST API, keep only records whose result is
     failed, and read the log of that one step. Take the last 50 to 100 lines first.
8. Before any create, update, state change, or PR, show the exact command and wait for
   confirmation, unless the user asked for that exact write.

## Checks

- Every `az` call used `--query` or an explicit field list; no raw full JSON was loaded.
- WIQL selected named columns, not every field.
- The state value used exists in this project's process.
- The PR or commit carries `AB#<id>` or `--work-items`, and the link shows on the work item.
- Only the failed step's log was read, tail first.
- The token never appeared in output or in a literal command.

## Output

```
Work item: <id> - <System.Title> [<System.WorkItemType>, <System.State>]
Assigned to: <name or unassigned>
Acceptance criteria:
- <criterion>
PR: <id> <URL> (linked: AB#<id>)
Pipeline: run <id> <result> - failed step "<name>": <first decisive error line>
Pending write: <exact command, or none>
```

## Pitfalls

- `AB#123` only links when the repository is connected to the Boards project.
- WIQL has no free-text search across all fields; filter on title, then description.
- Default CLI output for a work item includes every field and relation. Always project.
- Downloading every log of a run. One failed step is usually a few hundred lines; the rest is
  restore and checkout noise.
- Assuming state names. Agile, Scrum, and custom processes all differ.
