#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
Commits wiki pages on the session's branch, so they ship with its PR, then pushes the branch.
Usage: commit.sh <wiki dir> "<message>" <file>...   commits only those files (absolute paths; deleted or moved files
                                                    are staged too; a file outside <wiki dir> is dropped with a warn:)
       commit.sh <wiki dir> "<message>" --all       commits every change inside <wiki dir>, silent when there is none
On the default branch, on a detached HEAD, or when the branch's PR is merged, nothing is committed:
uncommitted: <reason>, the pages stay in the working tree; so too when origin is on GitHub and gh can't tell whether
the PR is merged. A push rejected because origin's branch moved: merged origin/<branch> (fetch + merge, never a
rebase), then the push again; a merge that conflicts is aborted with error:, the commit stays local.
Any other git failure is reported as warn:. Exit 0; 1 with error:; 2 on a usage error.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/setup/patterns.sh"
[ $# -ge 3 ] || { echo "usage: commit.sh <wiki dir> \"<message>\" --all | <file>..." >&2; exit 2; }
dir=$1 msg=$2; shift 2
[ -d "$dir" ] || { echo "error: no wiki folder $dir" >&2; exit 1; }
given=$(CDPATH='' cd -- "$dir" && pwd) dir=$(CDPATH='' cd -P -- "$dir" && pwd -P)
g() { git -C "$dir" "$@"; }
g rev-parse --git-dir >/dev/null 2>&1 || { echo "error: $dir is not in a git repo" >&2; exit 1; }

branch=$(g branch --show-current)
[ -n "$branch" ] || { echo "uncommitted: detached HEAD"; exit 0; }
default=$(g symbolic-ref -q --short refs/remotes/origin/HEAD); default=${default#origin/}
if [ "$branch" = "$default" ] || { [ -z "$default" ] && { [ "$branch" = main ] || [ "$branch" = master ]; }; }; then
  echo "uncommitted: $branch is the default branch"; exit 0
fi
if github_repo "$(g remote get-url origin 2>/dev/null)" >/dev/null; then
  n=$(cd "$dir" && gh pr list --head "$branch" --state merged --json number -q length 2>/dev/null) \
    || { echo "uncommitted: gh can't tell whether the PR of $branch is merged (gh auth status)"; exit 0; }
  [ "${n:-0}" -gt 0 ] && { echo "uncommitted: the PR of $branch is merged"; exit 0; }
fi

if [ "$1" = --all ]; then
  set -- "$dir"
  g add -A -- "$dir"
  g diff --cached --quiet -- "$dir" && exit 0
else
  files=()
  for f in "$@"; do
    case $f in */../*|*/./*) ;; "$dir"/*|"$given"/*) { [ -e "$f" ] || g ls-files --error-unmatch -- "$f" >/dev/null 2>&1; } && files+=("$f"); continue ;; esac
    echo "warn: $f is outside the wiki $dir; not committed" >&2
  done
  [ ${#files[@]} -gt 0 ] || { echo "nothing to commit"; exit 0; }
  set -- "${files[@]}"
  g add -A -- "$@"
  if g diff --cached --quiet -- "$@"; then echo "nothing to commit"; exit 0; fi
fi
g commit -qm "$msg" -- "$@" || { echo "warn: wiki commit failed" >&2; exit 0; }
echo "committed: $(g log -1 --format=%h)"
g remote get-url origin >/dev/null 2>&1 || exit 0
err=$(g push -q origin HEAD 2>&1) && { echo "pushed"; exit 0; }
if g fetch -q origin "$branch" 2>/dev/null && ! g merge-base --is-ancestor FETCH_HEAD HEAD; then
  if ! merr=$(g merge -q --no-edit FETCH_HEAD 2>&1); then
    conflicts=$(g diff --name-only --diff-filter=U | paste -sd " " -)
    g merge --abort >/dev/null 2>&1
    echo "error: origin/$branch has new commits and merging them ${conflicts:+conflicts in }${conflicts:-fails}; merge aborted, the wiki commit is not pushed: $merr" >&2
    exit 1
  fi
  echo "merged origin/$branch"
  err=$(g push -q origin HEAD 2>&1) && { echo "pushed"; exit 0; }
fi
echo "warn: push of $branch failed: $err" >&2
