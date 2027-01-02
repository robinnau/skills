# Workflow

How these skills carry one piece of work from an idea or a ticket to a merged PR in the Claude app. `work`, `to-plan`, `send`, `ticket`, `brief` and `wrap` live in [skills/](skills/). A change to a skill's flow (its routes, its stops for the user, the skills it hands off to) updates, in the same change, this file, the README's skills table and, when it touches `/work`, `/to-plan` or `/send`, the README's core-loop diagram. The skills that do the work (`grill-with-docs`, `research`, `prototype`, `implement`, `tdd`, `diagnosing-bugs`, `code-review`, `pr`, …) are Matt Pocock's, from the `mattpocock-skills` plugin.

```
/work <idea|ref> [notes]  start    resolve in this repo (an idea is filed as a ticket) → claim → place → plan (to-plan) → hand over
<next skill>              shape    research, grill, or a prototype the user asked for; then proposes /work again
<next skill>              build    implement, tdd or diagnosing-bugs; checks; one code-review of the final diff
the user                  verify   tests it on the local test server the session started; feedback goes back to build
/send                     ship     commit, push, PR, In review operation; keeps the worktree
the session               watch    merges the base in on a conflict, fixes review comments (replies after approval)
merge                     close    the user merges; the after-merge cleanup: Done operation, worktree, branches, ticket files
```

## The full flow

Blue: a command the user types. Yellow: the flow stops for their decision. Grey: Matt Pocock's skills.

```mermaid
flowchart TD
    ticket(["/ticket TEXT"]):::cmd --> issue["Ticket by the create<br/>operation, To do"] --> work
    work(["/work ref or idea"]):::cmd --> config{"Config root?"}
    config -- "none" --> setup(["/setup"]):::cmd
    config -- "a ref of another repo" --> elsewhere["Stop: start /work<br/>in that repo"]
    config -- "found" --> resolve{"A ticket?"}
    resolve -- "no match: an idea" --> file["Filed with the<br/>Create operation"] --> claim
    resolve -- "several" --> which{"Which one?"}:::gate --> claim
    resolve -- "no ref" --> pick{"Every open ticket, ranked<br/>(Jira: current sprint);<br/>the user picks"}:::gate --> claim
    resolve -- "one" --> claim["Claim operation: assignee, status,<br/>fix version; branch prefix"]
    claim --> place["Worktree on a prefix the Claim<br/>operation names: hotfix/ from prod,<br/>others from dev; session at<br/>the config root's subpath"] --> plan["/to-plan: read the ticket,<br/>jira.md or ## Plan"]
    plan --> route{"Route by ticket shape"}

    route -- "its PR conflicts with the base" --> conflicts["Merge the base in, resolve,<br/>checks"] --> send
    route -- "only the reporter can answer" --> needsinfo["needs-info:<br/>questions for the ticket"]:::gate
    route -- "the user asks for a prototype" --> proto["prototype"]:::pocock --> again
    route -- "facts outside the repo missing" --> research["research"]:::pocock --> grill
    route -- "open design questions" --> grill["grill-with-docs"]:::pocock --> again
    route -- "too big or foggy" --> wayfinder["wayfinder"]:::pocock --> again
    route -- "multi-session" --> spec["grill-with-docs, to-spec,<br/>to-tickets"]:::pocock --> again
    again["Decisions into the record;<br/>/work again, proposed"] --> plan
    route -- "buildable" --> gate1{"Gate 1: assumptions<br/>and seams confirmed"}:::gate
    gate1 -- "bug, cause unclear" --> diagnose["diagnosing-bugs"]:::pocock
    gate1 -- "bug, cause obvious" --> tdd["tdd: failing test first"]:::pocock
    gate1 -- "concrete" --> implement["implement"]:::pocock
    gate1 -- "no code: verify, a mail, a setting" --> steps["The plan's steps,<br/>in the /work session"]

    diagnose & tdd & implement --> checks["The repo's checks"] --> review["code-review of the final diff,<br/>fresh sub-agents"]:::pocock --> serve["Start the local test server,<br/>its link in the stage record"] --> gate2{"Gate 2: the user tests it locally"}:::gate
    checks -- "still failing after three rounds,<br/>or can't run" --> stuck{"Stuck: what is missing"}:::gate
    gate2 -- "feedback" --> implement
    gate2 -- "works" --> send
    steps --> send
    send(["/send"]):::cmd --> commit["Lint-fix, commit by concern"] --> push["Push, open or reuse the PR,<br/>body from pr"]:::pocock --> status["In review operation (Jira Code Review;<br/>an issue by the PR's Closes); stage ship"] --> watch["Keep the worktree; in the app bind the PR,<br/>Auto-fix and auto-archive-on-close on"] --> gate3{"Gate 3: the user<br/>reviews and merges"}:::gate
    gate3 -- "conflict" --> basein["Merge the base in (never rebase),<br/>checks, push"] --> gate3
    gate3 -- "review comments" --> fix["Fix where needed, checks, push;<br/>one reply draft per comment"] --> approve{"Post which replies?"}:::gate --> gate3
    gate3 -- "more than a fix asked" --> work
    gate3 -- "merged" --> cleanup["After-merge cleanup: the Done operation<br/>(Jira: a status, maybe by label), then<br/>worktree, local and origin branch, .scratch and .handoffs"]
    watchout["Outside the app, the app not waking it,<br/>or a missed merge: /work ref or /brief"] -.-> gate3

    classDef cmd fill:#2563eb,stroke:#1e40af,color:#fff
    classDef gate fill:#facc15,stroke:#a16207,color:#000
    classDef pocock fill:#6b7280,stroke:#374151,color:#fff
```

## Stages and gates

Each stage has a goal and a done line in [skills/work/SKILL.md § Stages](skills/work/SKILL.md#stages); the skills decide how to get there. The user closes three gates, and nothing else stops the work but replies on the PR, which wait for their approval:

1. **Spec agreed**: `/to-plan`'s gate (assumptions and seams, confirmed once), or a grill they answered to the end. A grill's decisions go into the record in full, not as a summary.
2. **Local test**: the building session starts the repo's local test server, records its link in the stage, and stops with the link and what to look at. It changes no file while they test, and stops the server once they say it works; `/send` only after that.
3. **Merge**: the PR review is theirs.

Besides the gates the work stops only when it is **stuck**: the checks still fail after three rounds, a check can't run, or the plan doesn't hold; the session says what is missing.

One review per change, on the final diff, in fresh sub-agents that haven't seen how the code came about; not after every step. After `/send` the session watches its PR: in the app, Auto-fix wakes it on conflicts, CI failures and review comments. A conflict gets the base merged in (never a rebase), checks, push; review comments get fixed where needed and pushed without asking, and one drafted reply each, posted only after the user approves. A comment that asks for more than a fix goes back through `/work <ref>`. After the merge comes the **after-merge cleanup**: the Done operation, then one shared script, `skills/send/cleanup.sh`, removes the worktree, the local and origin branch and the ticket's `.scratch/` and `.handoffs/` files; it refuses an unmerged PR or work the PR lacks, and is idempotent. Who runs it: the watching session if the app wakes it on merge, else `/brief` (merged PRs not cleaned up), else `/work <ref>`, which also does the watch outside the app. Auto-archive-on-close may archive the session at the merge before it runs the Done operation; then the fallbacks run it. Each session records the ticket's stage with `skills/work/stage.sh`, one file per session in the Claude config folder; a `set` updates the record of every session of that ticket, and a session that has set none shows the ticket of its branch. Work without a ticket is recorded under a slug: a spec page's name, else one the session picks when the SessionStart hook tells it to. `/send` sets `ship` with the PR's link. The stage row above the prompt shows that record: the stages with the three gates between them, the gate that waits on the user marked, the next step, the ticket and PR links. A `set` that changes the ticket's stage, or reports it stuck, also appends a flow event to the [work log](#work-log).

`/brief` shows the open work each morning and offers the after-merge cleanup for merged tickets in registered repos whose branch is still there. `/wrap` runs by itself from its SessionEnd hook: it posts the state through the repo's comment operation and, where `work.md` has `wiki:`, commits the wiki pages on the session's branch, so they ship with its PR (on the default branch or after the merge they stay uncommitted). It also appends the user's steers and decisions to the work log.

## Ticket kinds

Each step runs the repo's tracker operation of the same name; the cells say what the operations do in the usual setups.

| Stage | Jira ticket | GitHub issue | Split ticket (Jira ticket, GitHub parent and sub-issues) |
|---|---|---|---|
| resolve | `KEY-n` or number of this repo's project | `#n`, this repo's `owner/repo#n` or URL, card ID, title | `KEY-n`, or `#n` of the parent or a child (its Jira link gives the key) |
| claim | the Claim operation (e.g. assignee, `In Progress`) | assign (To do → In work), the parent and each open sub-issue | the Jira ticket as a Jira ticket, the issues as issues |
| place | `<prefix>/<KEY>`, prefix by the Claim operation | `<prefix>/<n>-<slug>` | one branch `<prefix>/<KEY>` |
| plan lives in | `.scratch/<KEY>-<slug>/jira.md` under the config root | `## Plan` in the issue body (a parent: its body) | `## Plan` in the parent's body |
| do | session at the config root's subpath in the worktree | same | same |
| ship | PR, the In review operation (e.g. `Code Review`); the session watches the PR | PR with `Closes`: In review; watched | one PR for the branch, `Closes` for every child; watched |
| close | the after-merge cleanup; its Done operation (e.g. `QA`, or a status by label) | the PR's merge closes it; the after-merge cleanup | the merge closes the children; the after-merge cleanup, its Done operation on the Jira ticket |

## Invariants

- **Config root.** `/work` and `/to-plan` work only in the session's repo, described by its config root (`docs/agents/`, written by `/setup`, found by `skills/setup/config.sh root`). A ref for another repo stops with where to start; no config root stops with `/setup`. Skills name tracker operations, never a tracker.
- **Always a worktree.** Code work happens in `<git-root>/.claude/worktrees/<KEY>`, at the config root's subpath inside it; the main checkout stays on its default branch.
- **Idempotent.** `/work` on a started ticket rebuilds what is missing and changes no status. Only a ticket not yet started is claimed.
- **One reader.** `/to-plan` alone reads a ticket, routes it and runs the gate, for both trackers.
- **Three gates, no other stops.** Spec agreed, local test, merge. Between them the skills run without asking again, unless stuck; replies on the PR are posted only after the user approves them.
- **Skills that do the work run in their own session**, started in the worktree, when `start_session` exists. The brief hands over each skill's file, not its slash command: a started session cannot reach user-invoked skills.
- **The next step is proposed, not named.** A session that ends where a command for a session of its own comes next (`/work <ref>` after a grill, `/build <spec>` after `/shape`) proposes that session; without `start_session` its report ends with the command, ready to run.
- **Never, in code.** [hooks/bash_guard.py](hooks/bash_guard.py) refuses merging a PR, deploying (and every command prefix in `work.md`'s `deploy:` key) and reading secrets (`bw`, `.env`), whatever the prompt says. A push to a default branch is left to the host's branch protection ([ADR 0003](docs/adr/0003-the-guard-allows-pushes-to-the-default-branch.md)). The merge gate stays the user's.
- **State lives in the tracker, never on a board.** An issue's state is read from the issue itself: `/work` assigns it, a PR with `Closes` makes it In review, the merge closes it. Jira status is set at claim, ship and merge, each by its operation (Claim, In review, Done). Nothing else moves a ticket.
- **Cleans up after itself.** Until the merge the worktree and the branch stay, so the session can fix what comes back. After it, nothing of the ticket stays on the machine or on origin.

## Private projects: shape and build

A second flow, beside the ticket workflow and without a tracker, a config root or `/setup`: the work is a **spec page** in the user's second brain (`$SECOND_BRAIN`), written the way the brain's own instruction file says.

```
/shape <idea>   shape   find or create the project page and the spec page → settle every build-ready part (grilling, prototype) → chunk → the user's yes → status: ready
/build <spec>   build   claim in the brain (status: building) → one branch build/<spec>, one commit per chunk, tdd → checks, one code-review → PR → status: built
the user        check   checks the PR and merges
```

- **Two stops.** The user's yes to shape's summary, and the PR. Build asks nothing in between; the one exception is the yes for a new repo on the Mac.
- **State lives in the spec page's `## Build` block**: `status`, `branch`, `pr`, and `stuck` when a build stopped. The stage row shows the work under the spec page's name: `shape`, then `implement`, then `ship` with the PR. Per chunk the state is the branch's commits, so a stopped build resumes from them.
- **Shape writes only in the brain; build never merges.** In a cloud session the user attaches the project repo and creates a new one themself.

## Work log

How the user works with the agents, one JSON line per item in `work-log/<YYYY-MM>.jsonl` in the Claude config folder. It stays on the machine, spans every repo with a config root, survives the after-merge cleanup, and a month's file is deleted 3 months later. Three kinds of item, and nothing an agent did on its own:

- **flow event**: a ticket's stage changes, or a session is stuck. Appended by `stage.sh set`.
- **steer**: the user tells an agent to work differently, or types a step the flow should have done by itself.
- **decision**: the options, the user's pick, whether it was the agent's recommendation, and what tipped it.

`/wrap` appends the steers and decisions at session end, from the session's transcript. Each item says how the work went, never what it was about: the content rule is in [skills/wrap/SKILL.md](skills/wrap/SKILL.md). `skills/work/log.sh` is the one writer, and `log.sh show` prints the log. The skills only write it (`/wrap` looks up a session's own items, to append none twice): it is the material for a review of how the work goes. Why it is built this way: [ADR 0004](docs/adr/0004-the-work-log-is-local-and-written-at-session-end.md).

## Where things are defined

| Thing | Single source |
|---|---|
| Terms | [GLOSSARY.md](GLOSSARY.md) |
| Tracker operations (find, view, create, claim and branch prefix, in review, done, reopen, blocked, comment, attachments, my open tickets, next ticket) | `docs/agents/issue-tracker.md` in the repo's config root |
| Checks command, local test server and its URL, Sentry target, wiki folder, deploy commands (keys `test:`, `serve:`, `serve-url:`, `sentry:`, `wiki:`, `deploy:`), deploy prose, clients | `docs/agents/work.md` in the repo's config root |
| Config root lookup, `work.md` keys, the registry, the tracker operations check | [skills/setup/config.sh](skills/setup/config.sh); written by [skills/setup/SKILL.md](skills/setup/SKILL.md) |
| Origin URL → `owner/repo`, the `<KEY>` pattern, a checkout's main checkout | [skills/setup/patterns.sh](skills/setup/patterns.sh) |
| A repo's branch prefixes (every `<word>/` its Claim operation names) | `docs/agents/issue-tracker.md` in the repo's config root, read by `skills/setup/config.sh prefixes` |
| Picking a ticket when `/work` gets none | [skills/work/PICKING.md](skills/work/PICKING.md) |
| Resolve, claim, branch names, worktree | [skills/work/SKILL.md](skills/work/SKILL.md) |
| Proposing the next step: the session card, or the command ready to run | [skills/work/NEXT.md](skills/work/NEXT.md) |
| Reading a ticket, route table, gate, plan format | [skills/to-plan/SKILL.md](skills/to-plan/SKILL.md) |
| Stages, the stage record (`stage.sh`), the finish (review, local test) | [skills/work/SKILL.md](skills/work/SKILL.md) |
| The user's local test: starting the local test server, its link, stopping it | [skills/work/VERIFY.md](skills/work/VERIFY.md) |
| The stage row above the prompt (reads `stage.sh show`; gates placed after `prototype`, `verify` and `ship`) | [hooks/stage-row.tsx](hooks/stage-row.tsx) |
| Commit, PR, In review, the PR's watch (conflicts, review comments), Done after merge | [skills/send/SKILL.md](skills/send/SKILL.md) |
| After-merge cleanup: the Done operation | [skills/send/SKILL.md § Merged](skills/send/SKILL.md) |
| After-merge cleanup: worktree, branches, ticket files | [skills/send/cleanup.sh](skills/send/cleanup.sh) |
| A branch's merged PR (merged and none open), for the cleanup and `/brief`'s offer of it | [skills/send/pr.sh](skills/send/pr.sh) |
| Wiki and issue comment at session end | [skills/wrap/SKILL.md](skills/wrap/SKILL.md) |
| The work log: its file, its lines, what is kept | [skills/work/log.sh](skills/work/log.sh) (`--help`) |
| Steers and decisions, the work log's content rule | [skills/wrap/SKILL.md](skills/wrap/SKILL.md) |
| Brain, brain rules, spec page, `## Build` block, build-ready, decision trail | [skills/shape/SPEC-PAGE.md](skills/shape/SPEC-PAGE.md) |
| Shaping a spec page; building one | [skills/shape/SKILL.md](skills/shape/SKILL.md); [skills/build/SKILL.md](skills/build/SKILL.md) |
