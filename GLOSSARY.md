# Work memory

Agent sessions work the user's tickets and feed each repo's wiki; each day starts with a brief.

## Language

**Config root**:
The folder whose `docs/agents/` describes a repo to the skills: the nearest folder up from the working directory with `docs/agents/issue-tracker.md`, never above the git root. Written by `/setup`; may be a subfolder (a frontend inside a larger repo). In a worktree, the same subpath inside it.

**work.md key**:
A `key: value` line in the leading block of the config root's `docs/agents/work.md` (the block ends at the first blank line or heading): `test:` (the command that runs the repo's checks), `serve:` and `serve-url:` (the command that starts the **local test server**, and where it answers), `sentry:` (`<org>/<project>`), `wiki:` (folder relative to the config root), `deploy:` (comma-separated command prefixes the Bash guard refuses). Every reader, the Bash guard included, reads them through `skills/setup/config.sh key`; a missing key means none.

**Local test server**:
The repo's app, started by the session that changed the code, from the ticket worktree, for the user's test at the `verify` stage; its link is `test-url` in the stage record. `skills/work/VERIFY.md` says how it is started and stopped.
_Avoid_: dev server, preview

**Tracker operation**:
One step of the work as a repo's tracker does it (find, view, create, claim, in review, done, reopen, blocked, comment, attachments, my open tickets, next ticket), under its fixed heading in `issue-tracker.md`. Skills name the operation, never a tracker; "none" means the repo has no such step, and so does a missing heading. `skills/setup/config.sh check` lists missing headings and a Claim operation that names no branch prefix.

**Registry**:
The machine's list of config roots, `~/.claude/work/repos`, one main-checkout path per line. Written only by `/setup`. Read for the **Registered clients** (`skills/ticket/SKILL.md`) by `/ticket` outside a repo, `/mail-to-ticket` and `/brief`, and by `/brief`'s offer to clean up merged tickets.
_Avoid_: index, repo list

**After-merge cleanup**:
What runs once a ticket's PR is merged: the Done operation, then `skills/send/cleanup.sh` deletes the ticket worktree, the local and origin branch and the ticket's `.scratch/` and `.handoffs/` files. Refuses an unmerged PR; idempotent.

**Client**:
Who the work is for; a label on its issues (`docs/agents/work.md` § Clients → Label).
_Avoid_: Kunde, project (when meaning the client)

**Ticket**:
One unit of work in a repo's tracker (a Jira ticket, a GitHub issue, …). `/ticket` files one through the create operation; `/work` starts one.

**Split ticket**:
A Jira ticket whose work an agent split into GitHub issues of the repo: a parent issue and its sub-issues, each linking the Jira key in its body. One branch `<prefix>/<KEY>`, one PR; the record is the parent's `## Plan`.

**Issue**:
A ticket that is a GitHub issue. Its state (To do, In work, In review, Done) is read from the issue itself: assignee, a PR that closes it, open or closed. No board holds it.
_Avoid_: card, todo

**Card ID**:
The ID a migrated issue keeps in its title (`[SHOP-12]`). New issues get none.

**Agent issue**:
What Pocock's skills publish (specs, tickets, plans), where the repo's `docs/agents/issue-tracker.md` says: markdown under `.scratch/`, or GitHub issues linking the Jira ticket.

**Wiki**:
A repo's knowledge pages: the folder `docs/agents/work.md`'s `wiki:` key names, relative to the config root. Flat: the start page and the wiki pages side by side, old pages in `Archive/`. Written in the session's checkout and committed on its branch, so it ships with the PR. No `wiki:` → the repo has none.
_Avoid_: vault

**Start page**:
`<Repo>.md` in the wiki folder (`<Repo>`: origin's repo name): describes the repo and links its wiki pages.
_Avoid_: project note

**Wiki page**:
One topic of a repo, `<Topic>.md` in the wiki folder. Lasting knowledge only, edited in place.

**State**:
Where a branch stands, next steps, blockers: one comment on the session's issue, written by wrap through the repo's comment operation.
_Avoid_: Stand note, status note, `## Now`

**Wrap**:
Writing a session's state at its end, handing its knowledge to the wiki skill, and appending the user's steers and decisions to the work log.

**Work log**:
How the user works with the agents, one JSON line per item in `work-log/<YYYY-MM>.jsonl` in the Claude config folder: on the machine only, across every repo with a config root, a month's file deleted 3 months later. Its items are flow events, steers and decisions, never what an agent did on its own. `skills/work/log.sh` is its one writer; the skills only write it.

**Flow event**:
A work-log item: a ticket's stage changed, or a session is stuck. Appended by `stage.sh set`.

**Steer**:
A work-log item: the user tells an agent to work differently, or types a step the flow should have done by itself. Appended by wrap.

**Decision** (work log):
A work-log item: the options the user had, the pick, whether it was the agent's recommendation, and what tipped it. Appended by wrap.

**Session record**:
What is known about one session at its start, keyed by session id. `skills/wrap/session.sh` owns it and the session's wrapped marker: `session_start`, `session_field`, `session_is_wrapped`, `session_mark_wrapped`.

**Brain**:
The user's notes repo: `$SECOND_BRAIN`; unset → the git root of the working folder; no git root → the skill stops and asks. `shape` and `build` name no folder, file or page of a brain.

**Brain rules**:
The instruction file at the brain's root (`CLAUDE.md` or `AGENTS.md`). A skill that writes into the brain reads it on every run and writes everything (pages, raw material, commits) the way it says. No such file → it asks once where pages go.

**Project page**:
The brain's page for one project.

**Spec page**:
The brain's page for one buildable thing (a new project, or a feature of an existing one), always linked from and to its project page. Found by its `## Build` block, whose `status` runs `shaping`, `ready`, `building`, `built`.

**Chunk**:
One step of a spec page's build order, runnable and checkable alone. Only when the work is more than one session.

**Shape**:
Two things. A **stage** of `/work` on a ticket, and the skill `/shape` for a spec page in the brain. Say "the shape stage" or "`/shape`".
