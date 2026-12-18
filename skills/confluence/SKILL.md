---
name: confluence
description: Finds the right Confluence page with title-first CQL, judges freshness, cites it, and updates pages safely. Use when an answer may live in the team wiki or a page must be written.
---

# Confluence

Locate the one page that answers the question, judge whether it is still true, and cite it.

## When to use

- The question is about a decision, runbook, architecture, or process that code does not show.
- The user asks to find, summarise, create, or update a wiki page.
- Not for: facts the repository already states (read the code), or ticket status (use the
  tracker skill).

## Procedure

1. Pick the access path in this order: a connected Confluence connector; an installed CLI;
   the Cloud REST API under `https://<site>.atlassian.net/wiki` with account email and an API
   token read from environment variables; otherwise hand the user the CQL to run.
2. Search titles first, pages only, newest first, small page:
   `type = page AND title ~ "deploy runbook" ORDER BY lastmodified DESC`
   Add `space = ENG` as soon as the space is known. Ask for 10 results or fewer, and request
   only id, title, space, and last-modified, not bodies.
3. Widen only if the title search is empty or clearly off:
   `type = page AND space = ENG AND text ~ "blue green" ORDER BY lastmodified DESC`
   Then try a synonym before dropping the space filter. A recency filter such as
   `lastmodified > now("-180d")` cuts archive noise.
4. Pick at most two candidates from titles and dates. Fetch the body of one. Fetch the second
   only if the first does not answer.
5. Judge freshness from last-modified against how fast the subject changes. A stale page is a
   lead, not a fact: verify its claims against code, config, or a newer page before repeating.
6. Answer with the claim, then the citation: page title, URL, last-modified. If two pages
   disagree, say so and name both.
7. Writing. Page bodies are storage format (XHTML-like markup), not Markdown. Convert
   headings, lists, and code blocks before sending.
   - Create: needs space, title, body, and optionally a parent page id. Titles are unique
     within a space; search the exact title first.
   - Update: fetch the current version number, send the full new body with the version number
     incremented by one. A stale number is rejected as a conflict; refetch and reapply.
   - An update replaces the whole body. Start from the fetched body and change only the
     intended section.
8. Before any create or update, show the space, title, parent, and the changed section. Send
   after confirmation, unless the user asked for that exact write.

## Checks

- The first query was a title search limited to pages.
- No more than two page bodies were loaded to answer one question.
- Every claim taken from the wiki carries title, URL, and last-modified.
- Stale pages were labelled as stale and verified or flagged as unverified.
- An update used the current version plus one and preserved unrelated sections.
- Nothing secret or personal was written into a page.

## Output

```
Answer: <the claim, in one or two sentences>
Source: <page title> - <URL> (last modified <timestamp>)
Freshness: <current | stale, verified against <what> | stale, unverified>
Conflicts: <other page title + URL, or none>
Pending write: <create | update> "<title>" in <space>, version <n> to <n+1>
<changed section, in storage format>
```

## Pitfalls

- Opening with `text ~`. Full-text search on a wiki returns meeting notes and drafts first.
- Trusting the top hit. Relevance ranking favours long pages, not correct ones.
- Sending Markdown as the body. It renders as literal characters.
- Updating from a truncated or summarised copy of the body. That deletes the rest of the page.
- Quoting a page without its date. The reader cannot judge it.
- Loading a parent page with many children to "get context". Search the children by title.
