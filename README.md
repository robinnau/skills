# skills

Claude Code skills that carry one piece of work from an idea or a ticket to a merged pull request. You type `/work` with a ticket, or with an idea, which becomes an issue first. The agent claims it, cuts a branch in its own worktree and picks a route: shape it (research, a grill, a prototype when you ask for one), diagnose a bug, or build it test-first. One review of the final diff, then you test it locally, on a server the session started for you; `/send` commits, pushes, opens the PR and watches it until you merge, then cleans up after itself. The flow stops only where you have to decide, and it never merges.

- **Trackers:** GitHub issues and Jira, through `gh` and the Atlassian MCP. An issue's state is read from the issue itself; there is no board.
- **Built from:** Markdown skills, Bash scripts with their tests (`python3 skills/<skill>/test_*.py`; `python3 scripts/test_comments.py` fails when the comment count rises), a glossary ([GLOSSARY.md](GLOSSARY.md)) that keeps the terms consistent, and Matt Pocock's skills, which do the work in each route.
- **One plugin,** so the same skills and hooks run from any Claude account and any machine. What a repo needs lives in its own `docs/agents/` (written by `/setup`), the rest in `$SECOND_BRAIN` and the connectors, not in the skills.

## Workflow

Blue: a command you type. Yellow: the flow stops for your decision. Everything else runs on its own. The full flow, with every route, is in [WORKFLOW.md](WORKFLOW.md).

```mermaid
flowchart TD
    work(["/work ticket or idea"]):::cmd --> claim["Claim it through this repo's tracker<br/>(an idea is filed first),<br/>cut a branch in a worktree"] --> route{"Route by<br/>ticket shape"}
    route -- "foggy, facts missing,<br/>open questions" --> shape{"Shape: research,<br/>grill me"}:::gate
    route -- "I ask for one" --> proto{"Prototype:<br/>I decide"}:::gate
    route -- "clear" --> spec{"Assumptions and<br/>seams OK?"}:::gate
    route -- "bug" --> diagnose["Diagnose"]
    shape --> spec
    proto --> spec
    spec --> build["Build test-first"]
    diagnose --> build
    build --> review["Checks, one code review<br/>of the final diff"] --> verify{"You test it locally, on the<br/>server the session started"}:::gate
    verify -- "feedback" --> build
    verify -- "works" --> send(["/send"]):::cmd --> pr["Commit, push, PR from<br/>the pr template"] --> watch["Watch the PR: merge the base in<br/>on a conflict, fix review comments"] --> merge{"You merge"}:::gate
    watch --> replies{"You approve<br/>each reply"}:::gate --> watch
    merge --> cleanup["Done in the tracker; delete worktree,<br/>branches and ticket files"]

    classDef cmd fill:#2563eb,stroke:#1e40af,color:#fff
    classDef gate fill:#facc15,stroke:#a16207,color:#000
```

## Skills

| | Skill | What it does |
| --- | --- | --- |
| **Setup** | `setup` | Describes a repo (or a subfolder) for the skills: runs Pocock's setup, then writes the tracker operations and `docs/agents/work.md` (keys `test:`, `serve:`, `serve-url:`, `sentry:`, `wiki:`, `deploy:`; deploy, clients and wiki prose) and registers it. Safe to rerun. |
| **Work loop** | `ticket` | Files a ticket through the repo's create operation (outside a repo: the registered repo whose client the text names), or starts, closes or reopens one through its operations. |
| | `work` | Starts or resumes one piece of work in the repo you run it in: an idea (filed as a ticket first), a Jira ticket, a GitHub issue, or a Jira ticket split into GitHub issues. Claims it through the repo's tracker operations, cuts its worktree, runs `to-plan`, hands over, and stops at your gates until `/send`. On a shipped ticket it handles the PR's conflicts and review comments; on a merged one it runs the after-merge cleanup. |
| | `to-plan` | Reads one ticket, routes it to the skill that takes it next, and has you confirm assumptions and seams once; plans go where the repo's `issue-tracker.md` says. `/work` runs it. |
| | `send` | Ships the branch: commit by concern, push, open or reuse the PR (body from Pocock's `pr` template), move the ticket to review. Then watches the PR (in the app through Auto-fix): merges the base in on a conflict, fixes what review comments ask and posts the replies you approve; after the merge, the after-merge cleanup runs the Done operation, and one script removes the worktree, the local and origin branch and the ticket's files. |
| **Daily** | `brief` | Day brief across all projects: meetings with context, action mails, Jira tickets on every site, your open GitHub issues, merged tickets left to clean up (offers the after-merge cleanup), goal steps from the second brain; inside a repo also last workday's notes, sprint changes, Sentry errors and Dependabot PRs. |
| | `mail-to-ticket` | Proposes tickets from recent action mails, each in the registered repo whose clients match the sender; files only the ones you confirm. |
| | `wrap` | Runs at session end: hands the session's knowledge to `wiki`, posts its state on its GitHub issue through the repo's comment operation, and appends your steers and decisions to the work log. |
| | `wiki` | Keeps a repo's wiki pages in its wiki folder (`wiki:` in `docs/agents/work.md`), committed on the session's branch: knowledge from `wrap`, `/wiki build` from the checkout, `/wiki tidy`. |
| **Private projects** | `shape` | Turns an idea into a build-ready spec page in your second brain: finds or creates the project page, settles every open decision with you (a grill, a throwaway prototype), chunks the build order, and saves how you decided. Claude starts it when you describe something to build. |
| | `build` | Builds a ready spec page in its project repo: claims it in the brain, builds chunk by chunk on one branch, test-first, one code review of the final diff, opens the PR and writes the result back. Asks nothing once the spec is ready; never merges. |
| **Code health** | `ask` | Answers questions about the codebase without changing any file. |
| | `dependabot-review` | Checks every open Dependabot PR in parallel: does it break the build, could it change behaviour. |
| | `delete-comment` | Deletes a repo's code comments: usage into `--help`, reasons into ADRs, hacks into issues, and a ratchet lets the count only drop. |

## In the Claude app

Each session on a ticket records the ticket's stage (`shape`, `prototype`, `implement`, `verify`, `ship`) with `skills/work/stage.sh`, one file per session in the Claude config folder; every session of the ticket shows the same stage. Work without a ticket is recorded under a slug: a spec page's name for `shape` and `build`, else one the session picks. The plugin's stage row ([hooks/stage-row.tsx](hooks/stage-row.tsx)) reads it and shows, above the prompt, `<KEY> · 4/5 verify`, the stages with the three gates between them, which gate waits on you, the next step and links to the ticket, the local test server and the PR; a session with no recorded stage for itself or its branch shows nothing.

## Work log

A local record of how you work with the agents, as material for a review of your workflow: one JSON line per item in `work-log/<YYYY-MM>.jsonl` in the Claude config folder. `skills/work/stage.sh` appends a flow event when a ticket's stage changes or a session is stuck. `/wrap` appends your steers (you told an agent to work differently, or typed a step the flow should have done by itself) and your decisions (the options, your pick, whether it was the agent's recommendation, what tipped it). Only repos set up with `/setup` are logged. The files stay on the machine, say how the work went and not what it was about (no ticket text, names, URLs or code), and are deleted after 3 months. `skills/work/log.sh show` prints the log.

## Requirements

### `setup`

- The `mattpocock-skills` plugin (see below); `/setup` follows its `setup-matt-pocock-skills` first.

### `work`, `to-plan`, `send`

- `/setup` run in the repo (or the subfolder you work in): its tracker operations say how tickets are found, claimed and named; `test:` in its `work.md` is the command that runs the repo's checks, `serve:` and `serve-url:` the local test server and where it answers. `gh`; the claude.ai Atlassian MCP for Jira tickets.
- The `mattpocock-skills` plugin for the skills `/to-plan` routes to, from Matt Pocock's own marketplace: `claude plugin marketplace add mattpocock/skills`, then `claude plugin install mattpocock-skills@mattpocock`.
- All skills of this repo installed side by side (the plugin does that): they call each other's files through their shared parent folder.

### `ticket`, `mail-to-ticket`

- The repo set up with `/setup` (its create, claim, done and reopen operations; clients in `work.md`). Outside a repo, and always for `mail-to-ticket`, the registry `~/.claude/work/repos`.
- `mail-to-ticket`: the claude.ai Microsoft 365 MCP.

### `brief`

- claude.ai Microsoft 365 and Atlassian MCP; `gh`. Inside a repo also `acli` (`acli jira auth login`) and the `sentry` CLI (`sentry auth login`).
- `/setup` run in each repo you work in: the registry `~/.claude/work/repos` gives the clients for meeting context and mails, and the repos checked for merged tickets left to clean up; `sentry:` (`<org>/<project>`) in the working-directory repo's `work.md` gives the Sentry group.
- `SECOND_BRAIN`, the folder of your second brain, for the Goals group (optional).

### `shape`, `build`

- `SECOND_BRAIN`, the folder of your second brain: a git repo with an instruction file (`CLAUDE.md` or `AGENTS.md`) at its root that says how pages and commits are written. In a cloud session: the brain attached as a repo, and `SECOND_BRAIN` in the environment's variables when a second repo is attached.
- The `mattpocock-skills` plugin (`grilling`, `prototype`, `tdd`, `code-review`).
- `build`: `gh`. The project repo sits next to the brain (cloned there when missing); in a cloud session you attach it, and create a new one yourself.
- No `/setup`, config root or tracker in the project repo; a `test:` key there is used when it exists.

### `wrap`

- A config root for the session's folder (`/setup`); none → `/wrap` skips. The comment operation in its `issue-tracker.md` decides whether the state is posted; `wiki:` in its `work.md` whether knowledge is written.
- `gh`; the `wiki` skill, from the same plugin.

### `wiki`

- A `wiki:` key in the config root's `docs/agents/work.md` (the folder, relative to the config root); none → `/wiki` skips.
- Run `/wiki build` and `/wiki tidy` inside the repo's checkout, on a branch: they commit only the pages they changed on that branch and push it. On the default branch or after the branch's PR merged, the pages stay uncommitted and the report says so.

## Install

A Claude Code plugin with its own marketplace: the skills and their hooks in one step.

```sh
claude plugin marketplace add robinnau/skills
claude plugin install skills@robinnau
claude plugin update skills@robinnau   # after a change is pushed
```

The skills are then `/skills:work`, `/skills:send` and so on. In each repo you work in (or the subfolder you work in, like a frontend inside a larger repo), run `/skills:setup` once; it writes `docs/agents/` there and adds the folder to `~/.claude/work/repos`. Commit those files in a team repo, so teammates' sessions get the same config. For `/brief`'s Goals group, set `SECOND_BRAIN` in the `env` block of `~/.claude/settings.json`. Connect the claude.ai Atlassian and Microsoft 365 connectors and log in to `gh` (and, for `/brief`, `acli` and `sentry`). The hooks are in [hooks/hooks.json](hooks/hooks.json): `wrap/hook.sh` on session start and end, `wiki/wiki-guard.py` before every Write or Edit. Each is a silent no-op without a config root for the session's folder (the guard: without a `wiki:` key, or for a file outside the wiki folder). `hooks/bash-guard.sh` before every Bash call refuses `gh pr merge`, deploys (also every command prefix in the `deploy:` key of the config root's `docs/agents/work.md`), `bw` and `.env` reads and pushes to a default branch, however the command is written; it needs `python3` and refuses every command without it.

To work on the skills, add your checkout as the marketplace instead (`claude plugin marketplace add <checkout>`); `claude plugin update skills@robinnau` then installs what the checkout holds.
