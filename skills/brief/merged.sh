#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
/brief's cleanup offer: tickets in registered repos whose PR is merged but whose branch (and maybe worktree) is
still there, i.e. the after-merge cleanup (skills/send/cleanup.sh) has not run.
Usage: merged.sh
Looks, per registered repo (setup's config.sh list), in its main checkout at local branches <prefix>/<KEY>
(<prefix> one of the entry's prefixes, config.sh prefixes; <KEY> a Jira key or <n>-<slug>), worktree branches
included; a branch with a merged PR and none open is listed. Several entries in one repo: that repo is looked at
once, with the prefixes of all of them.
Output:
  merged: <KEY> <branch> <PR url> <main checkout>   the main checkout of the repo the branch is in
  missing: <path>                                   a registry entry that no longer exists
  none: <reason>                                    no registry
  error: <cause>                                    an entry is not a git checkout or has no prefixes, or gh
                                                    failed for one branch; the others are still checked
Exit 0; 2 on a usage error.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail

[ $# -eq 0 ] || { echo "usage: merged.sh" >&2; exit 2; }
skills=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
. "$skills"/setup/patterns.sh
. "$skills"/send/pr.sh

entries=$("$skills"/setup/config.sh list)
[ -n "$entries" ] || { echo "none: no registered repos (~/.claude/work/repos); /setup in a repo adds it"; exit 0; }

pairs=
while IFS= read -r entry; do
  case $entry in missing:*) echo "$entry"; continue ;; esac
  main=$(main_checkout "$entry")
  [ -n "$main" ] || { echo "error: not a git checkout: $entry"; continue; }
  prefixes=$("$skills"/setup/config.sh prefixes "$entry") || { echo "$prefixes"; continue; }
  while IFS= read -r p; do pairs+="$main"$'\t'"$p"$'\n'; done <<<"$prefixes"
done <<<"$entries"

while IFS= read -r main; do
  [ -n "$main" ] || continue
  prefixes=$(awk -F '\t' -v m="$main" '$1 == m && !s[$2]++ {print $2}' <<<"$pairs")
  branches=$(git -C "$main" for-each-ref --format='%(refname:short)' $(printf 'refs/heads/%s/ ' $prefixes))
  while IFS= read -r branch; do
    key=$(ticket_key "$branch" "$prefixes") || continue
    url=$(cd "$main" && merged_pr "$branch" url)
    case $? in
      0) echo "merged: $key $branch $url $main" ;;
      1) ;;
      *) echo "error: gh pr list --head $branch failed in $main: $url" ;;
    esac
  done <<<"$branches"
done <<<"$(cut -f1 <<<"$pairs" | awk '!s[$0]++')"
exit 0
