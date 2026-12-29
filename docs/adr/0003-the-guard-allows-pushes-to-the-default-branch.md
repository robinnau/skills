# The Bash guard allows pushes to the default branch

Until 2026-12-29 the Bash guard refused every `git push` that could reach `main`, `master` or the remote's default branch. That rule is gone.

- Where a push to the default branch must not happen, the host enforces it with branch protection. The guard only repeated that.
- The ticket workflow works on a branch and a PR anyway: `/work` creates the worktree, `/send` opens the PR.
- A repo without branch protection is one where such a push is fine, for example a notes repo whose skills commit and push on every run. There the guard blocked intended work.
- A per-repo opt-in was considered and dropped: it adds a setting for a rule the host enforces better.
- Still refused: merging a PR, deploying, reading secrets.
