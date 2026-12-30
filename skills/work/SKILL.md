---
name: work
description: Start or resume one piece of work in the session's repo — a Jira ticket, a GitHub issue, or a new idea it files as a ticket — and carry it to a merged PR. Claims it, creates its worktree, runs /to-plan on it, hands over to the skill that does the work, and ends each stage at the user's gate.
argument-hint: "<number, KEY, issue, title or idea> [notes]"
disable-model-invocation: true
hooks:
  PostToolUse:
    - matcher: Bash
      hooks:
        - type: command
          if: "Bash(*worktree.sh*)"
          statusMessage: Syncing main checkout
          # After worktree.sh: fast-forward the repo's main checkout when it sits on the default branch.
          command: |
            wt=$(jq -r '.tool_response.stdout // empty' | sed -n 's/^path: //p' | tail -1); [ -n "$wt" ] || exit 0
            main=$(dirname "$(git -C "$wt" rev-parse --path-format=absolute --git-common-dir)")
            def=$(git -C "$main" symbolic-ref --short refs/remotes/origin/HEAD); def=${def#origin/}
            [ "$(git -C "$main" branch --show-current)" = "$def" ] || exit 0
            git -C "$main" pull --ff-only -q && printf '{"systemMessage":"synced %s in %s"}\n' "$def" "$main"
---

# Work

`<skills>` is the folder that holds this skill's folder; the other skills of this set sit next to it.

`/work <ref> [notes]` starts one ticket of the session's repo, or resumes one already started: **resolve** it, **claim** it, **place** it in a worktree, run `/to-plan` on it, **hand over** to the skill that does the work. `/send` ships it. A shipped ticket gets its PR's conflicts and review comments handled; a merged one the after-merge cleanup. Run on a started ticket, every step keeps what exists and builds what is missing.

The repo describes itself in its **config root** (`<config>`): the folder `<skills>/setup/config.sh root` prints for the working directory. Its `docs/agents/issue-tracker.md` § Tracker operations says how each step is done here (Find, View, Create, Claim, …); this skill names the operation and does what that section says. First run `<skills>/setup/config.sh check`. An `error:` line → stop with it: `/work needs this repo's config: run /setup here (or in the subfolder you work in), then /work again.` A `missing: ### <operation>` line → that operation counts as `none`; name it in the report and say that a `/setup` rerun adds it.

The work moves through stages, and the user closes each one; why: they decide what gets built, test it themselves, and merge. [Stages](#stages) says what each stage is for and when it is done.

Jira goes through the **claude.ai Atlassian** MCP, wherever an operation names it. Its tools are missing or answer unauthenticated → `needs input:` ask the user to run `/mcp` → "claude.ai Atlassian".

**Arguments**: the first word is the `<ref>` when it is digits, `#<digits>`, `<letters>-<digits>`, `<owner>/<repo>#<n>` or an issue URL; the rest is `<notes>`: what the user wants from this session, passed to `/to-plan`. Else all of it is title text and there are no notes.

## Terms

- **Hotfix** — summary, description, a label, or the type name contains `hotfix` (case-insensitive). [PICKING.md](PICKING.md) ranks by it; the branch prefix comes from the Claim operation.
- `<origin>` — origin's `owner/repo`: `gh repo view --json nameWithOwner -q .nameWithOwner` in the working directory.
- **Split ticket** — a Jira ticket whose work an agent split into GitHub issues of `<origin>`, in a repo whose operations say its issues link Jira tickets: a parent issue that links the Jira key in its body, its sub-issues linking it too. One branch `<prefix>/<KEY>`, one PR that closes every child; the record is the parent's `## Plan`.
- `<prod>` — `origin/master` or `origin/main`, whichever exists in the checkout. `<dev>` — `origin/develop` if it exists, else `<prod>`.

## Stages

| Stage | Goal | Done when |
|---|---|---|
| `shape` | Turn an idea or a foggy ticket into something buildable: research what is unknown, grill the user on what is open | The user agreed: the gate's `Confirmed:` in the record, or a grill they answered to the end |
| `prototype` | Answer one design question by building something throwaway; only when the user asks for it | The user saw it and decided; the decision is in the record, the prototype is not shipped |
| `implement` | Build it, test-first where a seam exists | The repo's checks pass and one review of the final diff is done and its findings fixed |
| `verify` | The user tests it locally | The user says it works; feedback goes back to `implement` |
| `ship` | `/send`: commits, PR, the In review operation; the session watches the PR (conflicts, review comments) while the user reviews and merges | The PR is merged, the Done operation ran and the after-merge cleanup left nothing |

The **stage** belongs to the ticket and is recorded with `<skills>/work/stage.sh set --ticket <KEY or issue URL> --stage <stage> [--ticket-url <url>] [--branch <branch>] [--pr-url <url>] [--next "<what happens next, and who does it>"]` (`--help` says the rest). Work without a ticket is recorded under a slug that names it: a spec page's name (`/shape`, `/build`), else 2–5 kebab-case words a session picks when the SessionStart hook ([hook.sh](../wrap/hook.sh)) tells it to. Every session of a ticket shows the same stage: a `set` from one session updates the record of each of them, and a session that has set none shows the ticket whose recorded branch is the branch of its working directory. The records are one file per session in the Claude config folder, not in the ticket's files: the after-merge cleanup deletes those, and a session's folder need not name its ticket. The user and the stage row above the prompt ([hooks/stage-row.tsx](../../hooks/stage-row.tsx)) read it. A session sets the stage it starts and each one it moves to: `/work` after the plan, the building session when it stops for the user's test, `/send` when the PR stands.

## 1. Resolve

A ref resolves only against this repo's tracker, through the Find operation; `/work` never looks in another repo. A ref that belongs to another repo → stop: `start /work in <that repo>`, naming it by the registry when it can (`<skills>/setup/config.sh list`: the entry whose `docs/agents/issue-tracker.md` names that Jira project or `owner/repo`), else by the project or `owner/repo` itself.

- `<ref>` is a Jira key (`JIRA_KEY` in `<skills>/setup/patterns.sh`): its prefix is the Jira project the operations name → that is `<KEY>`. Else, the Find operation resolves card IDs (`[SHOP-12]` in an issue title) → find it there, and a miss is no match (below). Else → another repo's ticket: stop as above.
- Digits only, or `#<digits>` → what the Find operation says a number is (an issue `#<digits>` of `<origin>`, or `<PROJECT>-<digits>`).
- `https://github.com/<owner>/<repo>/issues/<n>` or `<owner>/<repo>#<n>`: `<owner>/<repo>` is `<origin>` → that issue; else stop as above.
- Title text → the Find operation with the text.
- One match → that ticket; several → ask which; none → a **new idea**: file it with the Create operation (the text as the ticket text), report its URL, and go on with that ticket.
- Empty → [PICKING.md](PICKING.md) lists the open tickets, ranked; the user picks one.
- A Jira key → `<cloudId>` from `getAccessibleAtlassianResources`. More than one site → ask which.

**A Jira key** → the View operation (`getJiraIssue` with `fields: ["summary","description","issuetype","labels","status","fixVersions"]` where it names none). Where the Find operation also looks for issues of `<origin>` that link the key: a single one, or the one of several with sub-issues → the ticket is a **split ticket** and that issue its **parent**; several and no single parent → list them and ask which is the parent; none → a Jira ticket, its record `jira.md`.

**An issue** → `gh issue view <issue> --json url,number,title,body,state,assignees,closedByPullRequestsReferences`, its **state** as the View operation defines it (To do, In work, In review, Done), and its sub-issues: `gh api repos/<owner>/<repo>/issues/<n>/sub_issues --jq '.[] | [.html_url, .state, .title] | @tsv'`. Any open sub-issue → the issue is a **parent**; its open sub-issues in `<origin>` are its work (one in another repo → loose end: `start /work in <that repo>` for it).

- The operations say this repo's issues link Jira tickets, and the body links a key of the Jira project they name → `<KEY>` is that key, and the ticket is that split ticket; its parent is the issue itself when it has sub-issues, else the issue's parent (`gh api repos/<owner>/<repo>/issues/<n>/parent --jq .html_url`), else the issue alone.
- Else `<KEY>` = `<n>-<slug>`: `<slug>` = the title without its leading `[…]`, lowercased, `ä ö ü ß` → `ae oe ue ss`, every other run of non-`[a-z0-9]` → `-`, no `-` at either end (`[SHOP-9] Größe der Bilder prüfen` #23 → `23-groesse-der-bilder-pruefen`).

`<skills>/work/issue-key.sh slug "<title>"` prints `<slug>`; `issue-key.sh issue <branch> <origin>` the issue a `<prefix>/<n>-<slug>` or `<prefix>/<KEY>` branch names (for `<KEY>`: the open issue that links it, a split ticket's parent).

**Shipped or merged**: the ticket's PRs, for each `<p>` of the repo's branch prefixes (`<skills>/setup/config.sh prefixes`: every `<word>/` the Claim operation names): `gh pr list --repo <origin> --head <p>/<KEY> --state all --json url,state,headRefName`:

- An `OPEN` one → the ticket is **shipped**. Claim resumes it as it stands and Place checks out its branch; then, in place of Plan, follow `<skills>/send/SKILL.md` § Conflict and § Review comments in `<workdir>`: outside the app, with no Auto-fix, this is the PR's watch. A comment that asks for more than a fix, or `<notes>` → go on with Plan, which reads the PR's comments as feedback. No conflict, no new comments, no notes → report the PR and that the user reviews and merges; stop.
- Only `MERGED` ones → the ticket is **merged**: follow `<skills>/send/SKILL.md` § Merged with `<branch>` = its `headRefName`, report, and stop: no claim, no worktree. The ticket was reopened after the merge (the View operation shows it back in work or to do, an issue reopened) → ask first: clean up the merged branch and start anew, or leave it; the Done operation would move it back.
- Else → on.

**Done when:** `<KEY>` is set, it is known whether the ticket is shipped or merged, and the ticket is read: a Jira ticket through View (a split ticket also with its parent issue and its open sub-issues), or one issue with its state and open sub-issues.

## 2. Claim

Only a ticket not yet started changes status; a started one is **resumed** as it stands.

Run the Claim operation on the ticket: an issue and each of its open sub-issues; a Jira ticket; a split ticket on its Jira key and on its parent and open sub-issues, each as the operation says for its tracker. Each step it names (assignee, status, fix version) is done only where it is missing. A step the tracker refuses (no such transition, no fix version candidate) → loose end, with what is available.

- An issue in work or in review → unchanged; the report names it.
- An issue that is closed → stop and ask: reopen it (`gh issue reopen <url>`), or leave it.

**Branch prefix**: one of the prefixes the Claim operation names, by its mapping (type, labels); the repo decides which exist (`docs/` for documentation, say). The mapping fits none → the prefix it names as the default, else ask. A split ticket takes it from the Jira ticket. Read it for a started ticket too: Place needs it.

**Done when:** the View operation shows each step of the claim done, or each gap is a loose end; and the branch prefix is set.

## 3. Place

1. `<git-root>` = `git rev-parse --show-toplevel` in the working directory; `<sub>` = the path of `<config>` below `<git-root>` (empty when they are the same).
2. Branch `<prefix>/<KEY>`. Base, by the prefix: `hotfix/` → `<prod>`; every other prefix → `<dev>`, both resolved in `<git-root>`. Always name the base explicitly; `origin/HEAD` may track `develop`, which is wrong for hotfixes.
3. Run unsandboxed: `<skills>/work/worktree.sh <KEY> <branch> <base> <git-root>`. It creates or reuses `.claude/worktrees/<KEY>` in the main checkout (a branch that exists on `origin` is checked out, so a shipped ticket comes back as it was pushed), pushes the branch, copies the `.worktreeinclude` files, and runs `npm ci` / `terraform init` where they apply. Its last line is `path: <worktree>`. An `error:` from the install → loose end; any other `error:` → report it and stop.
4. `<workdir>` = `<worktree>/<sub>`: the work happens there, where the config root's copy in the worktree is. `EnterWorktree` with `path: <worktree>`, then `cd <workdir>`; refused → stay, and work in `<workdir>` by absolute path (`git -C <workdir>`, file paths under it).

**Done when:** `<worktree>` is on `<branch>` and `<skills>/setup/config.sh root <workdir>` prints `<workdir>`. It prints `none:` → stop: the config in `<config>` is not on `<base>`; commit it there (or run `/setup` in `<workdir>`), then `/work` again.

## 4. Plan

Read `<skills>/to-plan/SKILL.md` and follow it with the ticket (`<KEY>`, the issue URL, or for a split ticket `<KEY>` and its parent's URL), `<workdir>` and `<notes>`. Steps 2 and 3's loose ends join its report.

**Done when:** `/to-plan`'s report is shown: status, next skill, and for `ready-for-agent` the gate's `Confirmed:`.

## 5. Hand over

By the status `/to-plan` set:

- `needs-info` → report the questions to post in Jira or on the issue. Stop.
- Next is `none` (no-code, verify) → follow the plan's steps in this session, in `<workdir>`. `/send` when done.
- Else the **brief** for the next skill: the ticket (key or issue URL, title; a split ticket: the key, its parent's URL and its open sub-issues); `<workdir>`, `<branch>` and `<base>`, the place the work happens and the finish's review point; the **run line**; `Confirmed:` set → "seams in § Seams are confirmed, don't ask again"; `<notes>`; the **finish**, which starts with setting the stage the session works in.
  - `start_session` exists → the run line is `Read <skill file> and follow it with <jira.md path or the record's issue URL>`, one per skill in `Next:`, in order. A started session cannot type a slash command, and its Skill tool refuses user-invoked skills (`implement`, `grill-with-docs`, …). `<skill file>`, with `<skill>` the name after `mattpocock-skills:`:
    ```bash
    find "$(jq -r '[.plugins | to_entries[] | select(.key | startswith("mattpocock-skills@")) | .value[0].installPath][0]' ~/.claude/plugins/installed_plugins.json)/skills" -path '*/<skill>/SKILL.md'
    ```
    It prints nothing → the Else row. Then propose that session: `title` = `<KEY>`, the brief as its prompt, `context: "fresh"`, `cwd` = `<workdir>`, `use_worktree: false` (it works on the branch this session cut), `initiation: "own_initiative"`. Do nothing more for the ticket here.
  - Else the run line is the command `/<skill> <jira.md path or the record's issue URL>`: report the brief, ending with `cd <workdir> && claude "/<skill> <jira.md path or the record's issue URL>"`.
- The **finish**, by the next skill:
  - It shapes or prototypes (`grill-with-docs`, `research`, `prototype`, `wayfinder`, `to-spec`, `to-tickets`) → write every decision into the record in full: each question the user answered and their answer, not a summary, since the next session reads only the record. Then `/work <ref>` again: the plan is read afresh and goes on to `implement` once it is buildable.
  - It changes code → when the work is done: run the repo's checks; then one `/mattpocock-skills:code-review` of the final diff (in a started session: its skill file, found as above), with `<base>` as the fixed point and the record (`jira.md` or the record's issue URL) as the spec. It reviews in fresh sub-agents that have not seen how the code came about. Fix what it finds; a second round is told the first round's findings. Then set the stage `verify` (with `--next` naming their test) and stop with the user's test: the command that runs it locally (`<skills>/setup/config.sh key test` in `<workdir>`; empty → the command you used, with a note to add it as `test:` to `<config>/docs/agents/work.md`) and what to look at. Their feedback goes back into the work; `/send` once they say it works.
  - **Stuck** → stop rather than loop: the checks still fail after three rounds of fixes, a check can't run (a missing tool, env var, service or VPN), or the plan does not hold against the code. Set the stage `implement` with `--next "stuck: <what is missing>"` and tell the user what is missing, what was tried, and what would let it go on.

Before the brief, set the stage of this session: `shape` for `needs-triage` (`prototype` when the next skill is `prototype`), `implement` for `ready-for-agent`, with the ticket, its link and its branch.

**Done when:** the stage is set, and the session is proposed or started, the command is reported, the plan's steps are done here, or the stop reason is reported.
