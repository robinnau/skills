#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
Creates or reuses the ticket worktree <main>/.claude/worktrees/<KEY>; copies missing .worktreeinclude files,
runs npm ci per package-lock.json without node_modules, terraform init when infrastructure/*.tf exists.
  worktree.sh <KEY> <branch> <base> [<repo>]   e.g. worktree.sh ACM-12 feature/ACM-12 origin/develop
<repo>: any checkout of the target repo; default the current directory.
Last line: `path: <worktree>`.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -euo pipefail
key=$1 branch=$2 base=$3 repo=${4:-.}
fail() { echo "error: $*" >&2; exit 1; }
main=$(dirname "$(git -C "$repo" rev-parse --path-format=absolute --git-common-dir)")
wt=$main/.claude/worktrees/$key

if git -C "$main" worktree list --porcelain | grep -qxF "worktree $wt"; then
  echo "reused: $wt ($(git -C "$wt" branch --show-current))"
else
  git -C "$main" fetch origin || fail "git fetch failed (sandbox: rerun unsandboxed)"
  if git -C "$main" rev-parse -q --verify "refs/heads/$branch" >/dev/null \
     || git -C "$main" rev-parse -q --verify "refs/remotes/origin/$branch" >/dev/null; then
    git -C "$main" worktree add "$wt" "$branch"
  else
    git -C "$main" rev-parse -q --verify "$base" >/dev/null || fail "base $base missing after fetch"
    git -C "$main" worktree add --no-track -b "$branch" "$wt" "$base"
  fi
  git -C "$wt" rev-parse -q --verify '@{u}' >/dev/null 2>&1 || git -C "$wt" push -u origin HEAD
fi

copy_missing_worktreeinclude_files() {
  git -C "$main" ls-files --others --ignored --exclude-from="$main/.worktreeinclude" | while IFS= read -r f; do
    [ -e "$wt/$f" ] || { mkdir -p "$wt/$(dirname "$f")" && cp -p "$main/$f" "$wt/$f" && echo "copied: $f"; }
  done
}
[ ! -f "$main/.worktreeinclude" ] || copy_missing_worktreeinclude_files
git -C "$wt" ls-files | { grep -E '(^|/)package-lock\.json$' || true; } | while IFS= read -r lock; do
  d=$wt/$(dirname "$lock")
  [ -d "$d/node_modules" ] || { (cd "$d" && npm ci) || echo "error: npm ci failed in $d"; }
done
compgen -G "$wt/infrastructure/*.tf" >/dev/null && { terraform -chdir="$wt/infrastructure" init -input=false || echo "error: terraform init failed in $wt/infrastructure"; }
echo "path: $wt"
