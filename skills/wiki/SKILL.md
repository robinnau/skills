---
name: wiki
description: Maintain a repo's wiki pages in its wiki folder (`wiki:` in docs/agents/work.md). Use when /wrap hands over knowledge items, or on `/wiki build` (compile the wiki from the code checkout) and `/wiki tidy` (clean up the pages).
argument-hint: "build | tidy | knowledge items"
---

# Wiki

`<skills>` is the folder that holds this skill's folder; the other skills of this set sit next to it.

`wiki` keeps the wiki of the repo it runs in: the folder `docs/agents/work.md`'s `wiki:` key names, relative to the config root. The folder is flat: the **start page** `<Repo>.md` (`<Repo>`: origin's repo name) and one **topic page** `<Topic>.md` per component or area, side by side; old pages may sit in `Archive/`. No `wiki:` → the repo keeps no wiki, and `wiki` writes nothing. Work items live in the tracker, never on a page. The repo's rules for pages are `## Wiki` in `docs/agents/work.md`; read them first. The wiki guard (`wiki-guard.py`, a hook) denies writes inside the folder that break the page shape.

Pages are written in the session's checkout and committed on its branch, so they ship with its PR and get reviewed there.

Mode, from `$ARGUMENTS`:

| First word | Mode | Commits |
|---|---|---|
| `build` | compile or merge the wiki from the code checkout | `wiki: build <Repo>` |
| `tidy` | clean up the existing pages | `wiki: tidy <Repo>` |
| anything else | **items**: `/wrap` hands over knowledge, one item per line `- <fact> (<source>)` | none; `/wrap`'s `write.sh` commits |

## Page shape

**Start page**, sections in this order:

1. `# <Repo>`, then 1–3 sentences: what the repo is, who it is for, its environments. Links the repo's glossary (`GLOSSARY.md`, legacy `CONTEXT.md`) once.
2. `## Parts`: table, path → one line, linked to its topic page when one exists.
3. A diagram (mermaid) of how the parts connect.
4. `## Pages`: a link to every topic page. The page ends here.

Knowledge sections (notes, concepts, setup) belong on topic pages.

**Topic page**: `# <Topic>`, a summary line, then any of *How it works*, *Why* (links ADRs), *Gotchas*, *Run/Setup*. Free topics; name the page after the part or area (`Backup`, `Hosting`).

**Frontmatter**: `tags` and `updated: YYYY-MM-DD`; the start page adds `repo: owner/name`.

**Size**, soft limits in non-empty lines: topic page 150, start page 60. A page that goes over → split it into topic pages.

**Content**:

- English.
- Explain the repo lightly: a few paragraphs per part, then pointers into the repo (files, ADRs) for detail. Link an ADR with a one-line reason; use the glossary's terms without redefining them.
- Hold what the repo does not: knowledge outside the code (identity providers, cloud quirks, customer IT), ops gotchas, customer setup, cross-repo context.
- Cross-repo knowledge goes where the wiki rules say; they say nothing → this repo's own page.
- Concept links (`[[Docker]]`) may dangle; no stub pages. No subfolders but `Archive/`.
- Every fact traces to a source: a file, ADR, commit, PR, issue (read it with `gh issue view <url> --comments`), or the session that produced it. A fact from an issue is written out on the page; the issue may be linked as its history.

## 1. Gather

Run `<skills>/wiki/gather.sh` in the session's checkout. It prints `root` (the config root), `repo`, `dir` (the wiki folder), `start` and `# PAGES`: one line per page with its non-empty line count and first line.

A `skip:` line (no config root, or no `wiki:` key) or an `error:` line → report it in one line and stop.

**Done when:** `# PAGES` printed, or the stop line reported.

## 2. Items mode

Per item, route it: the topic page whose topic it belongs to, judged from `# PAGES` and the page itself. Read that page, then edit in place: correct what is now wrong, add what is new.

- No page fits → a new topic page only when this run brings ≥3 facts on that topic, or 1 fact plus an obvious place to grow (a new part, a new client setup). Link it from the start page's `## Pages`, and from `## Parts` when it is a part.
- Otherwise the closest existing page. Nothing close → a new topic page for it.
- A page over its size limit after the edit → split it.
- Items mode edits, creates and splits pages. Deleting and merging pages wait for tidy and the user's OK.

Return, as the last lines:

```
wiki: <page>, <page>        (or: wiki: no page changed)
```

**Done when:** every item is on a page.

## 3. Build mode

Run inside the code checkout. Read, in this order: every existing page in `dir`, `README.md`, the glossary (`GLOSSARY.md` or `GLOSSARY-MAP.md`, legacy `CONTEXT.md`), `docs/adr/` (or wherever the repo keeps ADRs), and the top-level layout. The existing pages' facts are the baseline: keep them, correct them against the repo, and move them into the page shape.

Show a **page plan**, one line per page: create / rewrite / move / merge / delete, with its topic. List every fact the plan drops, and why. Wait for the user's OK; adjust the plan on feedback.

Then write the pages, and [commit](#commit) with `wiki: build <Repo>`.

**Done when:** every page in the plan is written, every existing fact is kept or listed as dropped, and the commit printed `committed:` or `uncommitted:`.

## 4. Tidy mode

Read every page in `dir`, then find, per page:

- **German** (or other non-English) text → rewrite in English.
- **Shape**: a start page off the page shape (knowledge sections, missing `## Parts` / `## Pages`, a leftover `## Now` / `## Open`: list its items in the page plan for the user to move to issues, then drop the sections), frontmatter keys other than `tags`, `updated`, `repo`.
- **Size**: a page over its limit → split.
- **Duplicates**: two pages on one topic → merge.
- **Links**: a link to a page in `dir` that is missing or renamed; a topic page missing from `## Pages`.
- **Stale facts**: a fact contradicted by another page, a newer issue, or the checkout when you run inside it → mark it `> [!question] <what is in doubt>`.
- **Scattered facts**: one topic with facts on ≥3 pages and no page of its own → propose a new topic page that gathers them.

Show the page plan as in build, plus the findings that need no page change (stale flags, link fixes). Wait for OK. Then apply, and [commit](#commit) with `wiki: tidy <Repo>`.

**Done when:** every page in `dir` is checked against every finding above, the approved plan is applied, and the commit printed `committed:` or `uncommitted:`.

## Commit

Build and tidy only. Pass every file this run created, changed, moved or deleted (both paths of a move), absolute:

```bash
<skills>/wiki/commit.sh "<dir>" "wiki: <mode> <Repo>" "<file>" …
```

It stages only those files (files outside `dir` are dropped with a `warn:`), commits on the current branch and pushes it. `uncommitted: <reason>` → nothing was committed, because the checkout is on the default branch, on a detached HEAD, or its PR is already merged; the pages stay in the working tree; report it, so the user moves them to a branch. `merged origin/<branch>` → origin's branch had moved; its commits were merged in (never a rebase) before the push. An `error:` that names a merge conflict → the commit stays local and unpushed, the merge is aborted; report the conflicting files, so the user merges by hand. A `warn:` line → the pages are written but not committed or pushed; report it.

## 5. Report

Items mode: the return lines above are the report. Build and tidy: one line: the pages touched (or why none were), the commit or the `uncommitted:` reason, and any `> [!question]` flags set.
