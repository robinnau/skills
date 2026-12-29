# `jira.md` template

The imported ticket is a local-tracker **issue** (`<root>/docs/agents/issue-tracker.md`, if it exists): a `Status:` line at the top, conversation under `## Comments`. Agent-written sections come first; Jira content below them is verbatim.

```markdown
# <KEY>: <Jira summary, verbatim>

Jira: <site>/browse/<KEY>
Type: <type> · Priority: <priority> · Jira status: <status>
Branch: `<prefix>/<KEY>` from `<base>`
Context: [<name>](<that context's glossary, as the map links it>)   ← only if the context map exists
Status: <triage role>
Next: `/<skill>` — <one-line reason>

## Summary

<3–6 lines in glossary terms: what is asked, and what the comments changed>

## Acceptance criteria

<from the description, amended by comments; tag each amendment "(comment N)">

## Open questions

<unresolved questions in the thread + gaps you found; "none" if empty>

## Assumptions

<only for `ready-for-agent`; one line each: what you assume — checked against <file:line or AC line>, or "unchecked">

## Seams

<only for `ready-for-agent`; one line each: the public interface a test goes at — what it catches, what it misses. A bug: the seam for the regression test. No test seam: the check that shows it worked>

## Steps

<only when Next is none: the ordered actions of this session, each one checkable>

Confirmed: <YYYY-MM-DD, after the user confirmed both sections>

## Description

<verbatim, as markdown; each inline image → link to its local file, matched by filename via `renderedFields.description` `<img alt>`>

## Attachments

- `attachments/01-<name>` — <what it shows: the numbers, labels, and marked spots you saw>
- skipped: `<name>` (<size>) — <reason>, Jira only

## Comments

### 1 · <author> · <YYYY-MM-DD>

<verbatim; `<custom data-type="mention">@Name</custom>` → `@Name`>
```
