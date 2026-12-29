# 0001 Per-repo config replaces the agent index

Status: accepted, 2026-12-17

Repo, project, status and label names are placeholders (`acme/platform`, `acme/shop`, Jira `ACM`); the user's answers are otherwise as given.

## Context

The skills (`work`, `to-plan`, `send`, `ticket`, `brief`, `wrap`, `wiki`, `mail-to-ticket`) read one machine-wide, cross-repo agent index, `$AGENT_INDEX` (`acme/platform/wiki/_Agent.md`). It mixes two things: a map of repos (Repos, Checkout, Clients, Sentry, Test) and the monorepo's own rules (Issues, Milestones, Deploy, Note rules, vault paths). The plugin has to work for any user and any tracker, with nothing hard-coded.

Already settled before this grill: one repo per product (`acme/platform` is the monorepo for all clients of one product, on GitHub issues; `acme/shop` is the one Shop repo, on Jira `ACM` through the claude.ai Atlassian connector; a private repo could use Azure DevOps); work always starts inside the repo it concerns; the tracker connection is stored per project and written by a setup step.

Facts looked up during the grill:

- `$AGENT_INDEX` is read by `work`, `send`, `ticket`, `brief` (and `brief/gather.sh` for Sentry), `mail-to-ticket`, `wrap` (`gather.sh`, `hook.sh`, `vault-guard.py`) and `wiki` (`gather.sh`, `agent-index.sh`, `commit.sh`). Nothing installed on the Mac reads it today; the monorepo's `docs/agents/issue-tracker.md` and `CLAUDE.md` point at it.
- Shop: agentic work happens only in `src/web`, a subfolder of the shop git repo. It already has a committed `AGENTS.md` and `docs/agents/` from Pocock's setup, whose `issue-tracker.md` says local markdown `.scratch/`. Worktrees sit at the shop root (`shop/.claude/worktrees/<KEY>`). A teammate commits there too.
- `acme/shop` has GitHub issues enabled, none filed. Delete-branch-on-merge is off there and on in `acme/platform`.
- The Atlassian connector offers `downloadJiraIssueAttachment` (a short-lived download command), so no API token is needed.
- ACM statuses: `To Do`, `Doing`, `Code Review`, `QA`, `Design QA`, `Data QA`, `Blocked`, `Done`. `/work`'s claim looks for a target "In Progress", which ACM doesn't have. ACM labels include `Design`, `Data`, `Hotfix`, `Cleanup`.
- The Claude app's Auto-fix wakes a session on CI failures, merge conflicts and review comments; merge is not listed as a wake event. Auto-archive-on-close archives the session after merge and cleans its worktree, not branches or Jira.

## Decisions

Each question as put to the user, the recommended answer, and the user's answer as given.

### Round 1

**Q1 Where the per-repo config lives.** (a) Pocock's `docs/agents/` folder: `issue-tracker.md` grows a fixed set of tracker operations, plus one new `docs/agents/work.md` for everything else; (b) one file of ours, e.g. `.claude/work.md`; (c) a section in AGENTS.md/CLAUDE.md. Recommended: (a), `issue-tracker.md` for the tracker, `work.md` for test command, Sentry target, deploy, wiki and clients.
User: "sounds good, where would this go in shop for example? i only need it in the web folder"

**Q2 Tracker operations, not tracker kinds.** Skills name operations only (find, view, create, claim, in review, done, comment, attachments, my open tickets); `issue-tracker.md` says how each is done in that repo (`gh`, Atlassian connector, `az boards`). Branch naming by ticket type and the fix version move into the file as claim steps. Recommended: yes, fixed operation headings in `issue-tracker.md`.
User: "yes". On branch naming: "hotfix, bugfix and feature — smaller cleanups can also be called 'chore'"

**Q3 Format.** (a) markdown prose plus a small `key: value` block at the top of `work.md` that scripts read (`test:`, `sentry:`, `wiki:`); (b) a separate JSON/YAML file; (c) all prose, values passed in by the agent. Recommended: (a).
User: "yes"

**Q4 Team repos (shop).** (a) commit `docs/agents/` after telling the team; (b) keep it local via `.git/info/exclude`; (c) setup asks per repo, default commit. Recommended: (c), ask the team for shop.
User: "put it in the docs folder of the web folder, since agentic work is only done in web and the backend is usually not altered by us"

**Q5 What stays an env var.** Only things about the user: `SECOND_BRAIN`. `AGENT_INDEX` goes away. Recommended: yes.
User: "yes"

**Q6 Drop "Any folder" and the Checkout column.** `/work` resolves only against the session's repo; a ref for another repo → stop and say where to start. Cross-repo parents (one worktree per repo) go too. Recommended: yes.
User: "yes"

**Q7 Wiki location.** (a) each repo's wiki lives in that repo (`wiki:` key in `work.md`); no key → `wrap`/`wiki` write nothing; (b) one central vault named per user by an env var. Recommended: (a); the monorepo's `Projects/<Repo>/` layer flattens.
User: "this is wording because of obsidian, in general its a wiki or a knowledge source". On `Projects/<Repo>/`: "in platform its not needed anymore, the repo is the entire project. links to shop are not needed since this is a project repo and not some kind of work brain"

**Q8 Jira attachments through the connector.** Replace `fetch_attachments.py` and the Keychain token with `downloadJiraIssueAttachment`, written as the attachments operation. Recommended: yes, delete the script and the token.
User: "yes". Later asked: "does attachement fetching still rely on the mac os keychain?" Answer: no, Q8 removes it.

**Q9 Setup.** (a) a new `/setup` in this plugin that first follows Pocock's `setup-matt-pocock-skills`, then writes the operation sections and `work.md`, safe to rerun; (b) only Pocock's skill plus hand edits; (c) a fork of Pocock's skill. Recommended: (a).
User: "yes"

**Q10 `brief` without an index.** Cross-project parts use global queries (`gh search issues --assignee @me --state open`, Jira `currentUser()` on every site, calendar, mail); inside a repo it adds that repo's part from its `work.md`. Recommended: yes.
User: "yes"

**Q11 `mail-to-ticket` without an index.** Recommended: runs inside a repo and files into that repo's tracker; mail domains → clients from that repo's `work.md`.
User: "no, mail-to-ticket is usually run from inside the brief. so it should check where the repo tracks its issues" (resolved by Q16)

### Round 2

**Q12 Config root.** The nearest folder up from the working directory that has `docs/agents/issue-tracker.md`, stopping at the git root; in a worktree the same subpath (`<worktree>/src/web`); `/setup` writes to the folder it runs in. Recommended: yes.
User: "yes"

**Q13 The web folder has two trackers.** Recommended: one `issue-tracker.md` with Jira for the work operations and `.scratch/` for what Pocock's skills publish.
User: "Issue Tracking for Agent Tasks will also be done in Github Issues of the Shop Repo in the future, decided with the Team. So the Tickets created by an Agent go into there and link to the Jira Issue. The linking should be one-way. No links from Jira to Github Issues. Creation of Jira Tickets or Sub Tasks only if explicitely told so. No stray Issues in Github, they only exist when linked to a github issue" (meant: linked to a Jira issue; see Q22)

**Q14 The web folder's config is committed.** Recommended: yes, commit `work.md` and the extended `issue-tracker.md` like the existing `docs/agents/`.
User: "yes"

**Q15 When `chore/`.** (a) the claim operation in `issue-tracker.md` maps ticket type/label → prefix, default `feature`; (b) `to-plan` decides from the content. Recommended: (a).
User: "yes"

**Q16 How `brief`/`mail-to-ticket` find repos.** (a) `/setup` adds each repo's config folder path to a machine-local registry (`~/.claude/work/repos`, one path per line, written only by setup); `mail-to-ticket` matches the sender's domain against each listed repo's `work.md` clients and files with that repo's create operation; no match → ask; (b) an env var with the paths; (c) scan a folder for `docs/agents/work.md`. Recommended: (a).
User: "yes"

**Q17 What `brief` reads from the registry.** Meeting context and the mails group read clients from every registered repo; the Repo group (notes, Sentry, Dependabot, sprint diff) stays for the working-directory repo only. Recommended: yes.
User: "yes"

**Q18 `_Agent.md` is deleted.** Its parts move into the monorepo (`docs/agents/issue-tracker.md`, `docs/agents/work.md`), the Repos table is dropped, `wiki/Projects/*` flattens. Recommended: separate implementation ticket in the monorepo.
User: "just delete it in a new session, no need for a seperate ticket"

**Q19 `wrap` per tracker.** Recommended: `wrap` posts its state comment with the repo's comment operation and skips when none is defined; knowledge goes to `wiki:` from `work.md`.
User: "inside of shop we usually dont let the agent comment how a ticket is implemented. what happens there is: if a ticket is blocked for some reason, move to blocked column and describe why its blocked (also ask before commenting). in the github issue tracking which is mostly for agents you can comment for the next agent. comments in jira only if told so explicitly"

**Q20 Wiki guard.** `vault-guard.py` becomes a wiki guard reading `wiki:` and the rules from `work.md` § Wiki; no `wiki:` → nothing; "vault" leaves skills, glossary and README. Recommended: yes.
User: "yes okay, how do we handle 'wiki' in shop? there we currently have a glossary and a context map" (resolved by Q25)

### Round 3

**Q21 A GitHub issue for every Jira ticket?** (a) `/work ACM-n` always creates or reuses one shop GitHub issue as the record; (b) a GitHub issue appears only when an agent splits work. Recommended: (a).
User: "github issues stem from the conversation with the agent about a jira ticket. i.e. a wayfinder produces multiple tickets. its used instead of the local scratch folder"

**Q22 Link and close rules.** Every shop GitHub issue links its Jira ticket in the body; Jira never links back. Branch stays `<prefix>/ACM-n`. The PR says `Closes #n`; Jira gets Code Review at ship. No Jira link → no issue; stop and ask. Recommended: yes.
User: "yes link from issue to jira parent"

**Q23 Jira operations in shop.** Automatic: claim = fix version + In Progress, ship = Code Review. After asking: Blocked + reason. Only when told: other comments, creating tickets or sub-tasks. Recommended: yes.
User: "also move to QA after merge" (detailed in Q28, Q30)

**Q24 When shop GitHub issues start.** (a) with this implementation; (b) later. Recommended: (a).
User: "decided today"

**Q25 No wiki in shop.** The web folder's knowledge source is its domain docs (`CONTEXT.md`/`CONTEXT-MAP.md`, `docs/contexts/*.context.md`, `docs/adr/`), updated by the building session and reviewed in the PR; `work.md` gets no `wiki:`. Recommended: yes.
User: "will be renamed to glossary terminology by running our new setup skill which then runs the setup-matt-pocock-skills"

**Q26 The `_Agent.md` session.** In `acme/platform` on its own branch: move § Issues/Clients/Milestones/State/Commands into `docs/agents/issue-tracker.md`, Deploy into `docs/agents/work.md`, Note rules into `work.md` § Wiki, flatten `wiki/Projects/*` into `wiki/` (legacy repos to `wiki/Archive/`), delete `_Agent.md` and `Index.md`, fix `CLAUDE.md`/AGENTS.md references. Start it right after this grill; remove the env var after the plugin merge. Recommended: yes.
User: "yes"

### Round 4

**Q27 Record of a single-session Jira ticket.** (a) keep `.scratch/<KEY>-<slug>/jira.md` as a local working file, GitHub issues only for what is published; (b) a split ticket's record is its GitHub parent issue's `## Plan`, otherwise `jira.md`; (c) always a GitHub issue. Recommended: (b).
User: "b"

**Q28 Who moves Jira to QA after merge.** (a) `/brief` offers it; (b) `/work <KEY>` on a merged ticket; (c) both, via a done operation. Recommended: (c).
User: "the agent does. but it has to also consider the multiple test scenarios we have: ticket tagged 'Design' → goes into Design-QA; ticket tagged 'Data' → goes into Data-QA; ticket with none of these two tags → goes into QA"

**Q29 `wrap` without a GitHub issue.** A single-session Jira ticket gets no state comment. Recommended: yes.
User: "yes"

Added by the user in the same answer: "what is really important to me aswell, is that the workflow cleans up after itself. what i mean by that: watch a pr and fix if it has merge conflicts. if comments arrive on the pull request go ahead and check them and if necessary start to work on them, answers on these comments get approved by me. after a pr is merged delete local branches and worktrees aswell as untracked local files stored to work on the ticket, delete the origin branch aswell if not done automatically"

### Round 5

**Q30 QA mapping (shop done operation).** `Design` → `Design QA`; `Data` → `Data QA`; neither → `QA`; both → ask. Recommended: yes.
User: "yes"

**Q31 `chore/` in shop.** `Cleanup` → `chore/`; `Hotfix` → `hotfix/`; type Bug → `bugfix/`; else `feature/`. Recommended: yes.
User: "yes"

**Q32 `/send` keeps watching.** `/send` no longer cleans up; it binds the PR and turns on Auto-fix and auto-archive-on-close. Conflict → merge the base in (never rebase), checks, push. Review comments → fix code where needed (checks, push without asking), draft a reply per comment, post each only after the user approves. Outside the app, `/work <ref>` does the same. Recommended: yes.
User: "yes"

**Q33 After-merge cleanup.** Steps: done operation (shop: Jira → QA per Q30; GitHub: the merge closes it), delete the local branch, the worktree, the ticket's untracked files (`.scratch/<KEY>-*`, `.handoffs/HANDOFF-<KEY>.md`, attachments), the origin branch if it still exists. Trigger: (a) the watching session if the app wakes it on merge (checked during implementation); fallbacks (b) `/brief` finds merged PRs not cleaned up, (c) `/work <ref>` on a merged ticket. One shared cleanup script, idempotent. Recommended: yes.
User: "yes"

**Q34 Jira transitions in shop.** Claim → `Doing`, ship → `Code Review`, merge → the QA column: automatic. `Blocked` + reason: after asking. Recommended: yes.
User: "yes"

### Round 6

**Q35 `/ticket` without the index.** Files with the working-directory repo's create operation; outside a repo, client match via the registry, else ask. Recommended: in shop only with a Jira parent link.
User: "the question is contradictory. a ticket without an index does not have a jira parent. but its fine for me if you create a github issue then". So in shop, `/ticket` creates a GitHub issue even without a Jira parent; this is the one exception to Q13's "no GitHub issue without a Jira link".

## Consequences

- `$AGENT_INDEX` and `_Agent.md` go away. Per repo: `docs/agents/issue-tracker.md` (tracker operations: find, view, create, claim with branch prefix and status, in review, done, blocked, comment, attachments, my open tickets) and `docs/agents/work.md` (a `key: value` block for scripts: `test:`, `sentry:`, `wiki:`; prose for deploy, clients with labels and mail domains, wiki rules). Machine-wide: `SECOND_BRAIN` and the registry `~/.claude/work/repos`, written only by `/setup`.
- A new `/setup` follows Pocock's `setup-matt-pocock-skills` (which also renames legacy `CONTEXT*` files to `GLOSSARY*`), then writes the operations, `work.md`, and the registry entry, in the folder it runs in.
- Skills find the config folder by walking up from the working directory to the first `docs/agents/issue-tracker.md`, not the git root. The "Any folder" invariant, the `Checkout` column, cross-repo parents and `Home issues` are dropped from `work`, `send` and `WORKFLOW.md`.
- Shop: config in `src/web/docs/agents/`, committed. Tickets in Jira; what agents publish (wayfinder, to-tickets, PRDs) goes to `acme/shop` GitHub issues linking one-way to the Jira ticket, replacing `.scratch/` for those. A single-session ticket keeps `jira.md`. Jira: automatic `Doing`, `Code Review`, QA column by label; `Blocked` and comments only after asking or when told; no Jira tickets or sub-tasks unless told. No wiki; knowledge goes to the domain docs.
- `/send` stops cleaning up and starts watching the PR; a shared after-merge cleanup runs the done operation and removes branches (local and origin), the worktree and the ticket's untracked files.
- `wrap` posts state only through a comment operation (GitHub issues: yes; shop Jira: no) and writes knowledge only where `wiki:` is set. "Vault" becomes "wiki" in skills, glossary and README; `vault-guard.py` becomes a wiki guard.
- `fetch_attachments.py` and its Keychain token are deleted.
- Unverified until implementation: whether the app wakes a watching session on merge. The user checks it during implementation and reports back.
- Added 2026-12-17, during implementation (the decisions above are unchanged): `issue-tracker.md` has eleven operations, Reopen after Done, for `/ticket`'s reopen; a repo set up before counts the missing heading as "none". A user's `/ticket` start, done or reopen request counts as "told" for the operations it runs that are marked "only when told".
- Added 2026-12-17: a twelfth operation, Next ticket, after My open tickets: how `/work` with no ticket lists and ranks open tickets on any tracker (Jira keeps its sprint query as the default). `config.sh check` reports a missing heading as `missing:` (the operation counts as none, as above) and stops `/work` only on `error:` (no `## Tracker operations`, a Claim branch prefix outside `TICKET_PREFIXES`); `/setup` requires a clean check.
- Added 2026-12-17, after a no-ticket `/work` in `acme/platform` stopped at `config.sh check` (its Claim maps `documentation` → `docs/`): branch prefixes belong to the repo, not the plugin. `TICKET_PREFIXES` is gone; every `<word>/` a repo's Claim operation names is that repo's prefix list, read by `config.sh prefixes`, and `check`'s one prefix error is a Claim that names none. `hotfix/` alone keeps a fixed rule: it branches from prod, every other prefix from dev. `/send`'s label is the one Claim maps to the branch's prefix.
- Added 2026-12-17: `/work` with no ticket lists every open ticket, whoever it is assigned to, and the user picks from the ranked list; the agent never takes the top row. Jira: the current sprint is the only limit (no `assignee = currentUser()`, which was a leftover, never agreed on) unless the user names another. Other trackers: the Next ticket operation, else Find for open tickets; never My open tickets.
- Added 2026-12-17, after merging the Bash guard (the decisions above are unchanged): `work.md` has a fourth key, `deploy:` (comma-separated command prefixes the Bash guard refuses, optional), read like the other keys through `config.sh key`; `/setup` asks for it.
