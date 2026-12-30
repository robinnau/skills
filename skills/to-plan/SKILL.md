---
name: to-plan
description: Read one ticket — a Jira ticket, a GitHub issue, or a Jira ticket split into GitHub issues — route it to the skill that takes it next, and confirm assumptions and seams once. /work runs it; it works on its own in a checkout already on the ticket's branch.
argument-hint: "<Jira KEY or issue URL> [notes]"
disable-model-invocation: true
---

# To plan

`<skills>` is the folder that holds this skill's folder; the other skills of this set sit next to it.

Read one ticket, **route** it to the skill that takes it next, and pass the **gate**: the one stop where the user confirms. This skill reads and routes; the plan itself is the next skill's artifact, published where `<root>/docs/agents/issue-tracker.md` says (e.g. GitHub issues of the repo, each linking the Jira ticket in its body; `/mattpocock-skills:to-spec` → the spec, `/mattpocock-skills:to-tickets` → one issue per ticket, `/mattpocock-skills:wayfinder` → `map.md`).

The ticket's **record** is where status, next skill, assumptions and seams are written:

- A Jira ticket → `<root>/.scratch/<KEY>-<slug>/jira.md`, from [JIRA-TEMPLATE.md](JIRA-TEMPLATE.md).
- A GitHub issue → a `## Plan` section at the end of the issue body (a parent: the parent's body).
- A **split ticket** (a Jira ticket an agent split into GitHub issues; `/work` passes its key and the parent issue's URL) → the parent issue's `## Plan`. No `jira.md`.

## Setup

- The ticket — a Jira `<KEY>`, an issue URL, or both for a split ticket, as `/work` passes it or from `$ARGUMENTS`. Neither → ask.
- `<notes>` — what the user wants from this session (`for testing the integration I want to run the test build locally`). May be empty.
- `<workdir>` — where the work happens, as `/work` placed it; on its own, the working directory.
- `<root>` — the **config root**: what `<skills>/setup/config.sh root <workdir>` prints. `none: …` → stop: `/to-plan needs this repo's config: run /setup here (or in the subfolder you work in).` Tracker conventions and operations: `<root>/docs/agents/issue-tracker.md`. Domain contexts: `<root>/GLOSSARY-MAP.md` (legacy name: `CONTEXT-MAP.md`); use it only if it exists.
- A Jira ticket → `<site>`, `<cloudId>` from `getAccessibleAtlassianResources` (more than one site → ask which), through the **claude.ai Atlassian** MCP. Its tools are missing or answer unauthenticated → `needs input:` ask the user to run `/mcp` → "claude.ai Atlassian".

**Done when:** the ticket, `<workdir>` and `<root>` are set.

## 1. Read

**A GitHub issue** → `gh issue view <url> --json title,body,comments`; a parent → also each open sub-issue: the parent's body is the ticket, each sub-issue's body adds its part. An existing `## Plan` with `Confirmed:` → the ticket is resumed: keep it, and go to step 2 only when `<notes>` ask for something the plan does not cover; else step 4.

**Review feedback**, either tracker: the branch has an open PR (`gh pr view <branch> --json url,mergeable,reviews,comments,commits` in `<workdir>`) → its review bodies, inline comments (`gh api repos/<owner>/<repo>/pulls/<n>/comments`, with file:line) and conversation comments posted since its last commit, without bots' and empty ones, join `<notes>` as feedback to work in. A route with code work then hands them to the next skill under "Review comments on the pull request".

**A split ticket** → the Jira ticket through the View operation, then its parent issue and open sub-issues as for a GitHub issue; the record is the parent's `## Plan`, so no `jira.md`. The Jira ticket's attachments: fetched and looked at as the Jira import does (its folder rule, steps 2 and 3 below), each listed in the `## Plan`.

**A Jira ticket** → import it. A `jira.md` with `Confirmed:` already there → resumed, as above.

Folder: `<root>/.scratch/<KEY>-<slug>/`, `<slug>` = 2–4 word kebab-case English gist of the summary. A folder starting with `<KEY>` already exists → reuse it.

1. Fetch: `getJiraIssue` with `fields: ["*all"]`, `expand: "renderedFields"`, `responseContentFormat: "markdown"`. `fields.comment.comments` shorter than `fields.comment.total` → fetch again with `fields: ["comment"]` until you hold all of them.
2. Download: each `fields.attachment` entry (`id`, `filename`, `size`, `mimeType`) through the **Attachments** operation in `issue-tracker.md` (Jira: the Atlassian connector's `downloadJiraIssueAttachment` through `executeRead`, with `cloudId`, `attachmentId` = the entry's `id` and `outputPath`; it returns a `downloadCommand` with a short-lived URL — run it unsandboxed right away). Save into `<folder>/attachments/` (create it) as `<NN>-<filename>`: `<NN>` = the entry's position, two digits; in `<filename>` every run of characters other than `A-Za-z0-9._-` → `-`. Over 20 MB → don't download; ask the user, and download only if they agree. A saved file whose size differs from the entry's `size` is an error page (the URL expired, or the request failed) → delete it and download it again once. A file already there with the entry's size → keep it. Keep the download URL out of records and reports. The operation is `none` or fails → `needs input:` with what failed; the fallback is the user pasting each image into the chat.
3. **Look** at every saved file: images and PDFs with Read, `.xlsx` / `.docx` / `.pptx` with their skill. Write down what it shows — every number, label, and highlighted spot the ticket's argument rests on. A ticket whose screenshot you have not looked at is not imported.
4. The context map exists → find the contexts the ticket touches in it. Write the agent sections in their glossary terms.
5. Write `jira.md` from [JIRA-TEMPLATE.md](JIRA-TEMPLATE.md). Leave `Status:` and `Next:` for step 2.

**Done when:** an issue's body, comments and open sub-issues are read (a split ticket: also its Jira ticket); for Jira, `jira.md` holds `fields.comment.total` comments, and every `fields.attachment` entry has a line under `## Attachments` — looked at and described, or skipped with a reason.

## 2. Route

Pick the first row that fits. `<notes>` narrow it: route what the user wants from this session, not the whole ticket (a ticket in `Review` with notes "run the test build locally" is a verify row). Write the row's status and next skill into the record.

| Ticket shape                                                              | Status            | Next                                         |
| ------------------------------------------------------------------------- | ----------------- | -------------------------------------------- |
| Only the reporter can answer (missing AC, comments disagree)              | `needs-info`      | none — list the questions to post on the ticket |
| The ticket's open PR conflicts with its base (`gh pr view --json mergeable` says `CONFLICTING`) | `ready-for-agent` | none — merge the base into the branch (`git fetch origin <base without origin/>`, `git merge origin/<base without origin/>`: a merge, never a rebase or reset), resolve, run the checks, `/send` |
| `<notes>` ask for a prototype (the user asks; never proposed by default)   | `needs-triage`    | `/mattpocock-skills:prototype` — answers one design question, then `/work` again |
| No-code issue (a mail, a meeting, a decision, a setting in a portal)      | `ready-for-agent` | none — the plan's steps, in this session     |
| Verify or operate, no change expected (run a build, test an integration, check a deploy) | `ready-for-agent` | none — the plan's steps, in this session; a defect found → `/mattpocock-skills:diagnosing-bugs` |
| Bug, cause not obvious                                                    | `ready-for-agent` | `/mattpocock-skills:diagnosing-bugs`                           |
| Bug, cause obvious                                                        | `ready-for-agent` | `/mattpocock-skills:tdd` — failing regression test first, then the fix |
| Config or infra change with no test seam (compose, Helm values, Terraform, app config) | `ready-for-agent` | `/mattpocock-skills:implement` — checked by the repo's validate, plan or dry-run command |
| Concrete AC, one area, one session                                        | `ready-for-agent` | `/mattpocock-skills:implement`                                 |
| Facts outside the repo are missing (an outside API, a library, a standard) | `needs-triage`    | `/mattpocock-skills:research`, then `/mattpocock-skills:grill-with-docs` |
| One session, open design questions                                        | `needs-triage`    | `/mattpocock-skills:grill-with-docs`, then `/mattpocock-skills:implement`        |
| Multi-session build                                                       | `needs-triage`    | `/mattpocock-skills:grill-with-docs` → `/mattpocock-skills:to-spec` → `/mattpocock-skills:to-tickets` |
| Too big or foggy to see the way                                           | `needs-triage`    | `/mattpocock-skills:wayfinder`                                 |

No row fits → `needs-triage`, next `/mattpocock-skills:triage`.

**Done when:** the record has `Status:` and `Next:`.

## 3. Gate

Only for `ready-for-agent`. The one stop where the user confirms; after it the next skill runs without asking again.

1. Read the code or config the ticket touches. Write `Assumptions`: every assumption the work rests on, each checked against a code, config or AC line or marked `unchecked`.
2. Write `Seams`: where the tests go. A bug → the seam where its regression test fails today. No test seam (config, verify, no-code) → the **check** that shows it worked: a command and its expected output, or what to see where.
3. Next is `none` → write `Steps`: the ordered actions of this session, each one checkable.
4. An `unchecked` assumption only the reporter can answer → status `needs-info`, next none; it joins `Open questions`. Skip the rest.
5. Show the sections and ask once: confirm, or correct. Apply corrections, then write `Confirmed: <date>`.

**Done when:** the record has `Confirmed:`, or the status became `needs-info`, or the status is not `ready-for-agent`.

## 4. Record and report

**An issue**, or a split ticket's parent → the `## Plan` section: `Status:`, `Next:`, then `### Assumptions`, `### Seams`, `### Steps`, `### Open questions` as they apply, then `Confirmed:`. Write it after step 2 and again after step 3:

1. `gh issue view <url> --json body -q .body > <tmp>/body.md` — fresh each time, so edits made meanwhile on GitHub survive.
2. Edit `<tmp>/body.md`: replace an existing `## Plan` section (to the body's end), else append one. The text above it stays as it is.
3. `gh issue edit <url> --body-file <tmp>/body.md`.

The body holds decisions and pointers; transcripts and secrets stay out.

**A Jira ticket** → `jira.md` holds the same sections (its template). Write `.handoffs/HANDOFF-<KEY>.md` in `<root>` (create `.handoffs/` if missing). Only pointers; `jira.md` already holds the ticket:

- key, title, Jira link
- branch and base
- path to `.scratch/<KEY>-<slug>/jira.md`
- next skill and why; `Confirmed:` set → "seams in `jira.md` § Seams are confirmed, don't ask again"
- loose ends: skipped attachments, Jira quirks hit, questions for the reporter

**Report**: the ticket (key or issue URL, title), status, next skill and why, `<workdir>`, loose ends, and the next step: `/<skill> <jira.md path or issue URL>`, or `none: steps in this session`. `/work` hands that step over (its § 5); run on its own, propose it as `<skills>/work/NEXT.md` says, in `<workdir>`.

**Done when:** `gh issue view` shows the body's `## Plan` with the gate's outcome, or `jira.md` and the handoff exist with every handoff line a pointer or a loose end; and the report is shown.
