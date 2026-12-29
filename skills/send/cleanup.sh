#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
After-merge cleanup of one ticket, once its branch's PR is merged: deletes its untracked ticket files
(.scratch/<KEY>/, .scratch/<KEY>-*/, .handoffs/HANDOFF-<KEY>.md, and .scratch/ or .handoffs/ left empty),
its worktree <main>/.claude/worktrees/<KEY> (files git ignores there go with it), the local branch and
the origin branch. The tracker's Done operation is not run here: the calling skill runs it first.
  cleanup.sh <KEY> <branch> [<repo>]   e.g. cleanup.sh ACM-12 feature/ACM-12
<KEY>: a Jira key (ACM-12) or an issue's <n>-<slug>. <repo>: any checkout of the repo, the ticket
worktree included; default the current directory.
Refuses, deleting nothing, when: no PR of <branch> is merged, or one is open; the local or the origin
branch has commits the merged PR lacks; the worktree is not on <branch>, is locked, or has changes
besides the ticket files; another checkout has <branch> checked out.
Output: one line per step, `deleted: <what>` or `gone: <what>` (already absent), `error: <cause>`; the
first failed step ends the run. A rerun prints only `gone:` lines.
Exit 0; 1 on a refusal or a failed step; 2 on a usage error.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail

[ $# -ge 2 ] && [ $# -le 3 ] && [ -n "$2" ] || { echo "usage: cleanup.sh <KEY> <branch> [<repo>]" >&2; exit 2; }
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/setup/patterns.sh"
is_ticket_key "$1" || { echo "usage: <KEY> is a Jira key or <n>-<slug>: $1" >&2; exit 2; }
key=$1 branch=$2 repo=${3:-.}
refuse() { echo "error: $*; nothing deleted"; exit 1; }
fail() { echo "error: $(echo "$*" | tr '\n' ' ' | sed 's/ *$//')"; exit 1; }

[ -d "$repo" ] || { echo "error: no such directory: $repo"; exit 1; }
main=$(main_checkout "$repo")
[ -n "$main" ] || { echo "error: not a git checkout: $repo"; exit 1; }
cd "$main" || { echo "error: cannot enter the main checkout $main"; exit 1; }
main=$(pwd -P)
wt=$main/.claude/worktrees/$key
out=$(git worktree prune 2>&1) || fail "git worktree prune: $out"

in_merged_pr() {
  git cat-file -e "$oid^{commit}" 2>/dev/null || git fetch -q origin "$oid" 2>/dev/null
  git cat-file -e "$oid^{commit}" 2>/dev/null || refuse "the merged PR's head $oid is not in this repo; fetch it, then rerun"
  git merge-base --is-ancestor "$1" "$oid"
}

errf=$(mktemp) || fail "mktemp failed"
prs=$(gh pr list --head "$branch" --state all --json state,headRefOid --jq '.[] | .state + " " + .headRefOid' 2>"$errf")
rc=$?; err=$(head -1 "$errf"); rm -f "$errf"
[ $rc = 0 ] || refuse "gh pr list --head $branch failed: $err"
echo "$prs" | grep -q '^OPEN ' && refuse "a PR of $branch is open"
oid=$(echo "$prs" | awk '$1 == "MERGED" {print $2; exit}')
[ -n "$oid" ] || refuse "no PR of $branch is merged (found: $(echo "$prs" | awk 'NF {print $1}' | tr '\n' ' ' | sed 's/ *$//'))"

has_branch=0
if git rev-parse -q --verify "refs/heads/$branch" >/dev/null; then
  has_branch=1
  in_merged_pr "refs/heads/$branch" || refuse "$branch has commits not in the merged PR (head $oid)"
fi

remote=$(git ls-remote --heads origin "refs/heads/$branch" 2>&1) || refuse "cannot reach origin to check $branch: $(echo "$remote" | head -1) (sandbox: rerun unsandboxed)"
remote_oid=${remote%%[[:space:]]*}
if [ -n "$remote_oid" ] && [ "$remote_oid" != "$oid" ]; then
  git cat-file -e "$remote_oid^{commit}" 2>/dev/null || git fetch -q origin "refs/heads/$branch" 2>/dev/null
  git cat-file -e "$remote_oid^{commit}" 2>/dev/null || refuse "origin/$branch is at $remote_oid, which this repo cannot fetch"
  in_merged_pr "$remote_oid" || refuse "origin/$branch has commits not in the merged PR (head $oid)"
fi

has_wt=0 wt_head="" wt_locked=0 path=""
while IFS= read -r line; do
  case $line in
    "worktree "*) path=${line#worktree } ;;
    "branch refs/heads/$branch") [ "$path" = "$wt" ] || refuse "$path has $branch checked out" ;;
  esac
  if [ "$path" = "$wt" ]; then
    case $line in
      "worktree "*) has_wt=1 ;;
      "branch "*) wt_head=${line#branch } ;;
      detached) wt_head=detached ;;
      locked*) wt_locked=1 ;;
    esac
  fi
done < <(git worktree list --porcelain)

ticket_files_re="(^|/)\\.scratch/$key(/|-)|(^|/)\\.handoffs/HANDOFF-$key\\.md\$"
if [ $has_wt = 1 ]; then
  [ "$wt_head" = "refs/heads/$branch" ] || refuse "$wt is on ${wt_head#refs/heads/}, not $branch"
  [ $wt_locked = 0 ] || refuse "$wt is locked (git worktree unlock $wt)"
  status=$(git -C "$wt" status --porcelain --untracked-files=all) || fail "git status in $wt failed"
  dirty=$(echo "$status" | cut -c4- | grep -vE "$ticket_files_re" | head -3)
  [ -z "$dirty" ] || refuse "$wt has uncommitted changes: $(echo "$dirty" | tr '\n' ' ')"
fi

ticket_files() {
  find "$1" \( -name node_modules -o -name .git -o -path "$main/.claude/worktrees" \) -prune \
    -o -type d \( -path "*/.scratch/$key" -o -path "*/.scratch/$key-*" \) -print -prune \
    -o -type f -path "*/.handoffs/HANDOFF-$key.md" -print
}
delete_if_empty() { [ -n "$(ls -A "$1")" ] || { rmdir -- "$1" || fail "cannot delete $1"; echo "deleted: $1"; }; }
roots=$main
[ $has_wt = 0 ] || roots="$main
$wt"
found=0
while IFS= read -r root; do
  files=$(ticket_files "$root") || fail "find in $root failed"
  while IFS= read -r p; do
    [ -n "$p" ] || continue
    found=1
    rm -rf -- "$p" || fail "cannot delete $p"
    echo "deleted: $p"
    delete_if_empty "$(dirname "$p")"
  done <<<"$files"
done <<<"$roots"
[ $found = 1 ] || echo "gone: ticket files of $key"

if [ $has_wt = 1 ]; then
  out=$(git worktree remove "$wt" 2>&1) || fail "git worktree remove $wt: $out"
  echo "deleted: worktree $wt"
else echo "gone: worktree $wt"; fi

if [ $has_branch = 1 ]; then
  out=$(git branch -D "$branch" 2>&1) || fail "git branch -D $branch: $out"
  echo "deleted: branch $branch"
else echo "gone: branch $branch"; fi

if [ -n "$remote_oid" ]; then
  out=$(git push -q --force-with-lease="refs/heads/$branch:$remote_oid" origin --delete "$branch" 2>&1) \
    || fail "git push origin --delete $branch: $out"
  echo "deleted: origin/$branch"
else echo "gone: origin/$branch"; fi
if git rev-parse -q --verify "refs/remotes/origin/$branch" >/dev/null; then
  out=$(git branch -q -dr "origin/$branch" 2>&1) || fail "git branch -dr origin/$branch: $out"
fi
exit 0
