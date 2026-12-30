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

- Any other status, or a build-ready part is missing → refuse: name the status and every missing part; `/shape <spec>` settles them.
- `building` → this run **resumes**.

**Done when:** one build-ready spec page with `status: ready` or `building` is read.

## 2. Repo

`<parent>` is the folder the brain sits in; `<checkout>` is the project repo's folder.

- `repo: <owner/name>` → its checkout among the session's folders, else `<parent>/<name>`. Missing → Mac: `gh repo clone <owner/name> <parent>/<name>`. Cloud: stop with ``attach `<owner/name>` ``.
- `repo: new: <name>` → Mac: ask once, then in `<parent>`: `gh repo create <name> --private --add-readme --clone`; `<owner/name>` = `gh repo view --json nameWithOwner -q .nameWithOwner` in `<parent>/<name>`. Cloud: stop and say to create the repo and attach it.

`<base>` is the default branch: `git -C <checkout> symbolic-ref --short refs/remotes/origin/HEAD` without `origin/`.

**Done when:** `<checkout>` is a checkout of `<owner/name>` with a commit on `<base>`.

## 3. Claim

Before any code: in the block set `status: building`, `branch: build/<spec>`, `repo: <owner/name>` where it said `new:`, and remove a `stuck:` line. Commit and push the brain. Record the stage: `<skills>/work/stage.sh set --ticket <spec> --stage implement --branch build/<spec>`.

**Done when:** the claim is pushed.

## 4. Build

In `<checkout>`, after `git fetch origin`, on the branch `build/<spec>` (on origin → check it out; else cut it from `<base>`): build the whole spec, chunk by chunk in the spec's order, one commit per chunk, its subject `<n>: <chunk>`, pushed (`git push -u origin build/<spec>`). A resumed run reads `git log <base>..build/<spec>` and goes on with the first chunk that has no commit; the brain holds no state per chunk.

Each chunk is built test-first with `tdd`. Its seams are the ones the spec's "how it is checked" names; they are confirmed, don't ask.

**Done when:** every chunk has its commit on origin.

## 5. Finish

1. Run the repo's checks: the command `<skills>/setup/config.sh key test <checkout>` prints; empty or `none:` → what the spec's "how it is checked" names.
2. One `code-review` of the final diff, with `<base>` as the fixed point and the spec page as the spec. Fix what it finds; commit and push.
3. Open the PR, or reuse the branch's open one: `gh api repos/<owner/name>/pulls -f title="<spec>" -f head="build/<spec>" -f base="<base>" -f body="<body>" --jq .html_url`. The body: what was built, chunk by chunk, what it could not do, and the proof. Mac → how the user tests it locally. Cloud → the test output, and screenshots for a UI. Then `<skills>/work/stage.sh set --stage ship --pr-url <PR url> --next "the user checks and merges"`.

**Done when:** the checks pass, the review's findings are fixed, and the PR is open.

## 6. Write back

In the block set `status: built` and `pr: <PR url>`. Add one dated line on what was built and what it could not do, where the brain rules put such a line. Decisions the user made during the build (an answer to a stuck run, feedback in the session) join the decision trail. Commit and push the brain. The merge is not tracked in the brain.

**Done when:** the write-back is pushed and the PR's URL is reported.
