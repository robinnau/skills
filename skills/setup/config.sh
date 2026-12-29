#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
The one way scripts find a repo's config (docs/agents/, written by /setup) and the registry of config roots.
  config.sh root [<dir>]          the config root: the nearest folder up from <dir> (default: cwd) that has
                                  docs/agents/issue-tracker.md, never above the git root
  config.sh key <name> [<dir>]    the value of <name> in the config root's docs/agents/work.md leading block
                                  (`key: value` lines up to the first blank line or heading); empty when missing
  config.sh list                  registry entries, one per line; `missing: <path>` for a path that no longer exists
  config.sh add [<dir>]           adds <dir>'s config root to the registry, once; a worktree path is stored as the
                                  main checkout's same subpath. Prints `added: <path>` or `exists: <path>`.
  config.sh prefixes [<dir>]      the repo's branch prefixes, one per line without the `/`: every `<word>/` under
                                  `### Claim` in the config root's docs/agents/issue-tracker.md, alone or before its
                                  key (`feature/ACM-<n>`, `bugfix/12-x`, `chore/<KEY>`), in order, once each.
                                  `error: ` and exit 1 for no config root, no `## Tracker operations`, or no prefix.
  config.sh check [<dir>]         checks the config root's docs/agents/issue-tracker.md: `ok: <file>`, else one line
                                  per problem and exit 1. `error: ` for no config root, no `## Tracker operations`, or
                                  a `### Claim` that names no branch prefix; `missing: ### <operation>` for each
                                  absent operation heading.
No config root: root and key print `none: <reason>`. Registry: $WORK_REPOS_FILE, else
${CLAUDE_CONFIG_DIR:-$HOME/.claude}/work/repos, one absolute path per line; only /setup adds to it.
Exit 0; 1 with `error: <cause>`; 2 on a usage error.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/patterns.sh"

OPERATIONS='Find|View|Create|Claim|In review|Done|Reopen|Blocked|Comment|Attachments|My open tickets|Next ticket'

registry() { printf '%s' "${WORK_REPOS_FILE:-${CLAUDE_CONFIG_DIR:-$HOME/.claude}/work/repos}"; }

usage() { echo "usage: config.sh root [<dir>] | key <name> [<dir>] | list | add [<dir>] | prefixes [<dir>] | check [<dir>]" >&2; exit 2; }

physical() { (CDPATH='' cd -P -- "$1" 2>/dev/null && pwd -P) || { echo "error: no such directory: $1"; exit 1; }; }

find_root() {
  local start d top
  start=$(physical "$1") || { echo "$start"; exit 1; }
  d=$start
  top=$(git -C "$d" rev-parse --show-toplevel 2>/dev/null) || { echo "none: $d is not in a git repo"; return 1; }
  top=$(physical "$top") || { echo "$top"; exit 1; }
  while :; do
    [ -f "$d/docs/agents/issue-tracker.md" ] && { echo "$d"; return 0; }
    [ "$d" = "$top" ] && break
    d=$(dirname "$d")
  done
  echo "none: no docs/agents/issue-tracker.md from $start up to the git root $top; run /setup"
  return 1
}

operations() {
  awk '{sub(/\r$/, ""); sub(/[ \t]+$/, "")} /^## / {s = ($0 == "## Tracker operations"); if (s) found = 1; next} s {print} END {exit !found}' "$1" ||
    { echo "error: $1 has no ## Tracker operations; run /setup"; return 1; }
}

claim_prefixes() {
  printf '%s\n' "$1" | awk '/^### / {c = ($0 == "### Claim"); next} c' |
    tr -c 'A-Za-z0-9_/\n-' '\n' | grep -E '^[a-z]+/([A-Z0-9][A-Za-z0-9_-]*)?$' | awk -F / '!s[$1]++ {print $1}'
}

no_prefix() { echo "error: ### Claim in $1 names no branch prefix (<word>/)"; }

end_with_newline() { [ ! -s "$1" ] || [ -z "$(tail -c 1 "$1")" ] || echo >> "$1"; }

cmd=${1:-}; [ $# -eq 0 ] || shift
case $cmd in
  root)
    [ $# -le 1 ] || usage
    find_root "${1:-.}" ;;
  key)
    [ $# -ge 1 ] && [ $# -le 2 ] || usage
    [[ $1 =~ ^[a-z][a-z0-9_-]*$ ]] || usage
    root=$(find_root "${2:-.}") || { echo "$root"; case $root in error:*) exit 1 ;; esac; exit 0; }
    f=$root/docs/agents/work.md
    [ -f "$f" ] || exit 0
    awk -v k="$1" '{sub(/\r$/, "")} /^[ \t]*$/ || /^#/ {exit}
      index($0, k ":") == 1 {v=substr($0, length(k) + 2); gsub(/^[ \t]+|[ \t]+$/, "", v); if (v != "") print v; exit}' "$f" ;;
  list)
    [ $# -eq 0 ] || usage
    f=$(registry)
    [ -f "$f" ] || exit 0
    while IFS= read -r p || [ -n "$p" ]; do
      [ -n "$p" ] || continue
      if [ -d "$p" ]; then echo "$p"; else echo "missing: $p"; fi
    done < "$f" ;;
  add)
    [ $# -le 1 ] || usage
    root=$(find_root "${1:-.}") || { echo "error: ${root#*: }"; exit 1; }
    top=$(physical "$(git -C "$root" rev-parse --show-toplevel)") || { echo "$top"; exit 1; }
    main=$(main_checkout "$root")
    [ -n "$main" ] && [ "$(git -C "$main" rev-parse --is-bare-repository 2>/dev/null)" != true ] || { echo "error: $top is a worktree of a bare repo; no main checkout to register"; exit 1; }
    main=$(physical "$main") || { echo "$main"; exit 1; }
    path=$main${root#"$top"}
    f=$(registry)
    mkdir -p "$(dirname "$f")" || { echo "error: cannot create $(dirname "$f")"; exit 1; }
    if [ -f "$f" ] && grep -qxF "$path" "$f"; then echo "exists: $path"; exit 0; fi
    end_with_newline "$f"
    echo "$path" >> "$f" || { echo "error: cannot write $f"; exit 1; }
    echo "added: $path" ;;
  prefixes)
    [ $# -le 1 ] || usage
    root=$(find_root "${1:-.}") || { echo "error: ${root#*: }"; exit 1; }
    f=$root/docs/agents/issue-tracker.md
    section=$(operations "$f") || { echo "$section"; exit 1; }
    list=$(claim_prefixes "$section")
    [ -n "$list" ] || { no_prefix "$f"; exit 1; }
    echo "$list" ;;
  check)
    [ $# -le 1 ] || usage
    root=$(find_root "${1:-.}") || { echo "error: ${root#*: }"; exit 1; }
    f=$root/docs/agents/issue-tracker.md
    section=$(operations "$f") || { echo "$section"; exit 1; }
    problems=
    [ -n "$(claim_prefixes "$section")" ] || problems="$(no_prefix "$f")"$'\n'
    IFS='|'
    for op in $OPERATIONS; do
      printf '%s\n' "$section" | grep -qxF "### $op" || problems="${problems}missing: ### $op"$'\n'
    done
    unset IFS
    [ -z "$problems" ] || { printf '%s' "$problems"; exit 1; }
    echo "ok: $f" ;;
  *) usage ;;
esac
exit 0
