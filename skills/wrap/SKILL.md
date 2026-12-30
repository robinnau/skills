---
name: wrap
description: Wrap a session — hand its knowledge to the wiki skill (when the repo has a wiki), post its state on the session's issue through the repo's comment operation, and append the user's steers and decisions to the work log. Needs a config root (/setup).
argument-hint: "[session_id]"
disable-model-invocation: true
---

# Wrap

`<skills>` is the folder that holds this skill's folder; the other skills of this set sit next to it.

`/wrap` turns one session into three records, two for its repo and one for the user:

- **knowledge**: lasting facts the session produced, handed to the `wiki` skill, which edits the pages in the repo's wiki folder (`wiki:` in `docs/agents/work.md`); no `wiki:` → no knowledge is written
- **state**: one comment on the session's **issue** (the branch's GitHub issue), only through the repo's comment operation
- **work log**: how the user worked with the session, its **steers** and **decisions**, appended to the work log on this machine by `<skills>/work/log.sh`

The comment operation is `### Comment` under `## Tracker operations` in the config root's `docs/agents/issue-tracker.md`; the wiki rules are `## Wiki` in `docs/agents/work.md`. Read both before writing.

Session: `$ARGUMENTS` if given (headless: `claude -p "/wrap <session_id>"`), else none: `gather.sh` then takes the calling session from `$CLAUDE_CODE_SESSION_ID`. Wrap that session, never the one running `/wrap` headless. `write.sh` gets the `session:` id `gather.sh` printed.

## 1. Gather

Run `<skills>/wrap/gather.sh [<session>]`. It prints:

- `# SESSION`: `cwd`, `branch`, `started`, `config` (the `issue-tracker.md` to read), and `wiki` (the wiki folder) with `start` (its start page), or `wiki: none (<reason>)`.
- `# GIT`: commits since the session's start, diff stat, uncommitted files.
- `# TRANSCRIPT`: the session's prompts (`user:`) and replies (`claude:`), one line each; a question card as `asked: <question> [<options>] → <answer>`.
- `# STATE`: the session's issue, the one `/work` claimed or else from the branch (`feature/<n>-<slug>`): `issue:` URL, `title:`, `status:` and its last comment; or `none: <reason>`.

A `skip:` line → report it in one line and stop (no config root, or the session's folder is gone; the script has set the marker). An `error:` line → report it and stop.

**Done when:** all four sections printed, or a `skip:`/`error:` line reported.

## 2. Compose

From `# TRANSCRIPT` and `# GIT`, sort what the session produced:

- **Knowledge** for the wiki: how something in the repo works, why it was decided, a gotcha, a setup or run step. True next month too.
- **State** for the issue: where the branch stands, next steps, open questions, blockers, follow-ups.

Everything you write is this session's own work: what its transcript shows it said, decided or edited. `## uncommitted` lists the working tree, which other sessions share. A file there counts only when the transcript shows this session wrote it.

Git already records commits and diffs. Name a commit only when a decision hangs on it.

**Knowledge**, only when `wiki:` names a folder; `wiki: none` → no knowledge this run. Call the Skill tool with `wiki`, args: one item per line, `- <fact> (<source>)`. The source is a commit, PR, file, or `session`. One fact per item, in English. `wiki` edits the pages in the session's checkout and returns `wiki: <pages>`. Facts about another repo → skip them. Nothing lasting → skip the call.

**State**, only when `# STATE` names an `issue:` and the comment operation allows a comment without asking: `none`, "only when told" or "after asking" → no state this run (a headless wrap has no one to ask). A Jira ticket without a GitHub issue gets none either. `# STATE` `none:` → no state this run:

```
**<branch>**: <one line: what the branch does and where it stands>

Next:
- …
Blocker: <what blocks it, who or what it waits for>    (only with a blocker)
Follow-ups:
- …    (work the session found that belongs to another issue)
```

- Start from the last comment in `# STATE`: carry over what is still open, drop what this session settled.
- Short enough to read at a glance. Link (other issues as `owner/repo#n`, PR URLs, `GLOSSARY.md`, ADRs, wiki pages) instead of copying.
- Follow-ups stay a list in the comment; `/wrap` creates no issues.

Decisions, knowledge and links only. Secrets, tokens, and transcript excerpts stay out.

**Work log**, from the `user:` and `asked:` lines of `# TRANSCRIPT`: what the user did to the way of working. Two kinds of item:

- **Steer**: the user tells the agent to work differently (a correction, a rule, a preference), or types a step the flow should have done by itself.
- **Decision**: the user picks between options. It holds the options, the pick, whether the pick was the agent's recommendation (an option marked `(Recommended)`, or the one the agent argued for), and what tipped it when the user said so.

A prompt that starts the task, continues it or answers a question without options is neither; what the agent did on its own is neither.

Each item says how the work went, in one or two sentences of your own. It may name the repo, the ticket key or slug, the stage, skills, and the user's words about the way of working. It leaves out what the work was about: ticket text, names of people, hostnames and URLs, code, secrets. The rule holds for every text of an item: reword an option, a pick or a reason that breaks it.

**Done when:** `wiki` returned (or there was no knowledge), the state is drafted (or `# STATE` is `none:`), and every `user:` and `asked:` line is sorted into a steer, a decision or neither.

## 3. Write

State drafted → post it on the issue as the comment operation says (GitHub: `gh issue comment <issue> --body-file -`).

A blocker goes into the comment. The blocked operation runs only when it needs no asking; otherwise name the blocker in the report, for the user to decide. An error → report it; the comment is lost for this run.

Work-log items → one call each, run in the session's `cwd` (the item's repo and stage are read there):

```bash
<skills>/work/log.sh add --session <session: id> --kind steer --text "<the steer>" [--stage <stage>]
<skills>/work/log.sh add --session <session: id> --kind decision --text "<what was decided>" --option "<option>" --option "<option>" --pick "<the pick>" --recommended <yes|no> [--tipped "<what tipped it>"] [--stage <stage>]
```

`--stage`: the stage the work was in when the item happened (`shape`, `prototype`, `implement`, `verify`, `ship`), when the transcript shows it; left out, the item gets the ticket's stage of now.

`note: already wrapped once` in `# SESSION` → `<skills>/work/log.sh show --session <session: id>` prints the items an earlier wrap appended; append only the ones missing there. An `error:` or `none:` line → report it; that item is lost for this run.

Then close the run:

```bash
<skills>/wrap/write.sh <session: id> ["<wiki>"]
```

Pass the `wiki:` folder only when `wiki` changed a page. It sets the marker `~/.cache/work-memory/<session>.wrapped`, then hands over to the wiki skill's `commit.sh --all`, which commits every change inside the wiki folder, and nothing else, on the session's branch (`wrap: <branch>`) and pushes, so the pages ship with the branch's PR. `uncommitted: <reason>` (default branch, detached HEAD, the branch's PR already merged) → the pages stay in the working tree; report it. `merged origin/<branch>` → origin's branch had moved and was merged in before the push. A `warn:` line means the pages are written but not committed or pushed; report it. An `error:` naming a merge conflict → the commit stays local and unpushed; report the conflicting files. Any other `error:` → fix the arguments as the message says and rerun.

**Done when:** the comment is posted (or there was no state), every work-log item is appended (or there was none), and `write.sh` prints `marked:`.

## 4. Report

One line: the wiki pages `wiki` returned and whether they were committed (an `uncommitted:` line as it came), the issue commented, or why nothing was; no state as `no state: <reason>` (`# STATE` `none:`, or the comment operation); the work-log items appended as `work log: <n> steers, <n> decisions`.
