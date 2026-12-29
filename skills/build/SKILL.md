---
name: build
description: Build a ready spec page from the second brain in its project repo, chunk by chunk on one branch, and end with an open PR.
argument-hint: "<spec page>"
disable-model-invocation: true
---

# Build

`<skills>` is the folder that holds this skill's folder; the other skills of this set sit next to it.

`/build <spec>` builds one spec page that `/shape` made ready, and ends with an open PR; the user checks and merges it. Read `<skills>/shape/SPEC-PAGE.md` first: the brain, the brain rules, the spec page and its `## Build` block, build-ready, the decision trail, Pocock's skills.

Build asks nothing once the spec is `ready`; the one exception is the yes for a new repo on the Mac. It never merges.

**Cloud** means `$CLAUDE_CODE_REMOTE` is `true`; else **Mac**.

**Stuck** → the repo's checks still fail after three rounds of fixes, a check cannot run, or the spec does not hold against the code. Write `stuck: <reason>` into the block, commit, push the brain, and stop with what is missing.

## 1. Input

Find the spec page named `<spec>`. No name → list the spec pages with `status: ready` or `building`; the user picks.

- Any other status → refuse, naming the status.
- A build-ready part is missing → refuse and name each missing part; `/shape <spec>` settles them.
- `building` → this run **resumes**.

**Done when:** one build-ready spec page with `status: ready` or `building` is read.

## 2. Repo

- `repo: <owner/name>` → `<repo>` is its checkout among the session's folders, else the folder `<name>` next to the brain. Missing → Mac: `gh repo clone <owner/name>` next to the brain. Cloud: stop with ``attach `<owner/name>` ``.
- `repo: new: <name>` → Mac: ask once, then next to the brain `gh repo create <name> --private --add-readme --clone`. Cloud: stop and say to create the repo and attach it.

**Done when:** `<repo>` is a checkout of `<owner/name>` with a commit on its default branch (`<base>`).

## 3. Claim

Before any code: in the block set `status: building`, `branch: build/<spec>`, `repo: <owner/name>` where it said `new:`, and drop a `stuck:` line. Commit and push the brain.

**Done when:** the claim is pushed.

## 4. Build

In `<repo>`, on the branch `build/<spec>` cut from `<base>` (it exists → check it out): build the whole spec, chunk by chunk in the spec's order, one commit per chunk, its subject `<n>: <chunk>`. A resumed run reads `git log <base>..build/<spec>` and goes on with the first chunk that has no commit; the brain holds no state per chunk.

Each chunk is built test-first with `tdd`. Its seams are the ones the spec's "how it is checked" names; they are confirmed, don't ask.

**Done when:** every chunk has its commit.

## 5. Finish

1. The repo's checks: `<skills>/setup/config.sh key test <repo>`; empty or `none:` → what the spec's "how it is checked" names.
2. One `code-review` of the final diff, with `<base>` as the fixed point and the spec page as the spec. Fix what it finds; commit.
3. `git push -u origin build/<spec>`.
4. Open the PR: `gh api repos/<owner/name>/pulls -f title="<spec>" -f head="build/<spec>" -f base="<base>" -f body="<body>"`. The body: what was built, chunk by chunk, what it could not do, and the proof. Mac → the command the user runs locally and what to look at. Cloud → the test output, and screenshots for a UI.

**Done when:** the checks pass, the review's findings are fixed, and the PR is open.

## 6. Write back

In the block set `status: built` and `pr: <PR url>`. Add one dated line on what was built and what it could not do, where the brain rules put such a line. Decisions the user made during the build (an answer to a stuck run, feedback in the session) join the decision trail. Commit and push the brain. The merge is not tracked in the brain.

**Done when:** the write-back is pushed and the PR's URL is reported.
