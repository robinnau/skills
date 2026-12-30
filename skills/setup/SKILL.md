---
name: setup
description: Describe this repo (or a subfolder of it) for the skills - its tracker operations, test command, Sentry target, deploy, clients and wiki - in docs/agents/, and register it. Run once per repo before /work; safe to rerun.
argument-hint: "(no arguments; runs in the current folder)"
disable-model-invocation: true
---

# Setup

`<skills>` is the folder that holds this skill's folder; the other skills of this set sit next to it.

`/setup` writes a repo's config into `docs/agents/` of the folder it runs in, the **config root**: Pocock's files, the **tracker operations** in `issue-tracker.md`, and `work.md`. Then it adds the config root to the **registry**. Run it in a subfolder (a frontend inside a larger repo, `src/web`) and that subfolder gets its own config; the git root stays untouched.

Scripts never parse these files themselves: `<skills>/setup/config.sh` finds the config root, reads a `work.md` key and lists or adds registry entries (`config.sh --help`).

**Rerun:** every step reads what exists first. Per section, show the user what would change (old → new); write only what they accept. Text the user wrote by hand (wording, extra lines, extra sections) stays as it is; never rewrite a section that is already right.

## 1. Pocock's setup

Find `mattpocock-skills` in `~/.claude/plugins/installed_plugins.json` (`mattpocock-skills@*` → `installPath`); read `<installPath>/skills/**/setup-matt-pocock-skills/SKILL.md` and follow it, with one change: where it says "the repo root", use the current folder. That is where `docs/agents/`, the `## Agent skills` block (in its `CLAUDE.md` or `AGENTS.md`) and the `GLOSSARY` renames go.

Not installed → stop: `/setup needs the mattpocock-skills plugin: claude plugin marketplace add mattpocock/skills, then claude plugin install mattpocock-skills@mattpocock`.

**Done when:** `docs/agents/issue-tracker.md` exists in the current folder.

## 2. Tracker operations

Append one `## Tracker operations` section to `docs/agents/issue-tracker.md`, below Pocock's sections, with exactly these headings in this order. Skills look an operation up by its heading, so never rename one.

```markdown
## Tracker operations

How each step of the work is done in this repo. Skills name the operation; this file says how. "none": the repo has no such step, and skills skip it.

### Find
<!-- turn a ref (number, key, URL, title words) into one ticket: command or connector tool -->

### View
<!-- read one ticket: title, body, status, labels, type, comments -->

### Create
<!-- file a ticket: where, labels (client label; which labels exist, or how to list them), milestone, links it must carry and whether /ticket may file without a parent link -->

### Claim
<!-- start a ticket: assign, status, fix version. Branch prefix by type/label, each written `<word>/`, and the default, e.g.: Hotfix → hotfix/, Bug → bugfix/, documentation → docs/, else feature/. These are the repo's only prefixes; hotfix/ branches from prod, every other prefix from dev -->

### In review
<!-- what marks review when the PR opens: a status, or the PR's `Closes` -->

### Done
<!-- what happens after merge: the merge closes it, or a status by label -->

### Reopen
<!-- reopen a closed or done ticket: command or status -->

### Blocked
<!-- how a blocked ticket is marked and the reason recorded -->

### Comment
<!-- when a skill may comment and how; "only when told" or "none" are answers -->

### Attachments
<!-- how one ticket attachment is downloaded into a folder: command or connector tool (Jira: the Atlassian connector's downloadJiraIssueAttachment) -->

### My open tickets
<!-- query for the user's open tickets in this tracker (/mail-to-ticket's duplicate check; /work with no ticket lists everyone's, see Next ticket) -->

### Next ticket
<!-- how open tickets are listed and ranked for /work with no ticket: every open ticket, whoever it is assigned to; the user picks from the list. Jira: the current sprint query in work/PICKING.md (the default). A GitHub repo, e.g.: lowest milestone first, ready-for-agent first, skip needs-info and ready-for-human, then lowest number -->
```

Fill each from what the repo uses (`gh`, the claude.ai Atlassian connector, `az boards`, `.scratch/` files) and what the user says. Ask one operation at a time, leading with a proposal from Pocock's tracker choice and the repo's history (`gh issue list`, recent branch names, Jira statuses through the connector); the user accepts it in a word or corrects it. The Claim operation names the repo's branch prefixes, each as `<word>/`: every `<word>/` in it counts, alone or before its key (`feature/`, `feature/ACM-<n>`), so write no other there; there are no others (`<skills>/setup/config.sh prefixes` prints them). Propose them from the repo's recent branch names (`git for-each-ref --sort=-committerdate --count=50 --format='%(refname:short)' refs/heads refs/remotes/origin`: the words before the first `/`); `hotfix/` is the one prefix with its own base (prod). The Next ticket operation lists every open ticket, whoever it is assigned to, never only the user's. Write limits the user names next to the step: "only when told", "after asking". An operation the repo doesn't have → `none` and why in a few words.

**Done when:** all twelve headings exist, each with a command, a connector tool, prose, or `none`, and `<skills>/setup/config.sh check` prints `ok:`.

## 3. work.md

Write `docs/agents/work.md`: a leading block of `key: value` lines (scripts read it; the first blank line or heading ends it), then prose for agents.

```markdown
test: <the command that runs the repo's checks>
serve: <the command that starts the local test server>
serve-url: <where that server answers, e.g. http://localhost:3000>
sentry: <org>/<project>
wiki: <wiki folder, relative to this folder>
deploy: <command prefixes that deploy, comma-separated>

# Work

## Deploy

<how and where a change goes live; environments>

## Clients

| Client | Label | Mail domains |
|---|---|---|

## Wiki

<rules for wiki pages; only when wiki: is set>
```

A key the repo lacks → leave its line out (a missing key means none). Propose `test:` from the repo (package.json scripts, a Makefile, a `*.sln`), `serve:` and `serve-url:` from its start script and the port that prints (nothing to serve → neither), `sentry:` only when the user names a project, `wiki:` only when the repo keeps a wiki. Ask for `deploy:` (optional): the command prefixes that deploy this repo, e.g. `vercel --prod, ./ops/release.sh`, proposed from the repo's scripts and § Deploy; the Bash guard refuses every command that starts with one (programs and runner words named `*deploy*` it refuses anyway). No clients → leave the table out. On a rerun an existing `deploy:` line stays, like every key line (see Rerun above).

**Done when:** `<skills>/setup/config.sh key test` prints the test command (or nothing, when the user has none).

## 4. Register

Run `<skills>/setup/config.sh add`. In a worktree it stores the main checkout's same subpath, so the entry outlives the worktree; skills that read the registry find the config there only once these files are merged.

**Done when:** it prints `added:` or `exists:`.

## 5. Report

List the files written or changed and the registry line. Then: these files are meant to be committed, so teammates' sessions get the same config; in a team repo, commit them on a branch and say so to the team. Commit only when the user asks.
