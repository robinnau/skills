#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
The `<KEY>` = `<n>-<slug>` rule of /work § Resolve, and the issue a branch names.
  issue-key.sh slug "<title>"               the title's <slug>: leading `[…]` dropped, lowercased, ä ö ü ß → ae oe ue ss, other runs → `-`
  issue-key.sh issue <branch> <owner/repo>  the issue URL in <owner/repo> (origin's repo), by the <KEY> of a
                                            <prefix>/<KEY> branch, <prefix> one of the repo's prefixes
                                            (setup/config.sh prefixes, for the working directory):
                                            <n>-<slug>  → #<n>, when its title gives the slug
                                            <KEY>       → the open issue whose body names the Jira key <KEY>; several →
                                                          the one of them with sub-issues (a split ticket's parent)
`issue` prints `none: <reason>` when the branch names no issue or none fits; `error: <cause>` and exit 1 when the
repo has no prefixes (config.sh's error) or gh fails on the <KEY> lookup. Exits 2 on a usage error.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail
skills=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
. "$skills"/setup/patterns.sh

slug() {
  jq -rn --arg t "$1" '$t | sub("^\\[[^]]*\\]\\s*"; "") | ascii_downcase
    | gsub("[äÄ]"; "ae") | gsub("[öÖ]"; "oe") | gsub("[üÜ]"; "ue") | gsub("ß"; "ss")
    | gsub("[^a-z0-9]+"; "-") | gsub("^-|-$"; "")'
}

by_number() {
  local branch=$1 repo=$2 n=$3 part=$4 t
  t=$(gh issue view "$n" --repo "$repo" --json title -q .title 2>/dev/null) && [ "$(slug "$t")" = "$part" ] \
    && { echo "https://github.com/$repo/issues/$n"; return; }
  echo "none: no issue for $branch ($repo#$n missing or titled otherwise)"
}

by_key() {
  local repo=$1 key=$2 list hits count n url subs parents=
  list=$(gh issue list --repo "$repo" --state open --search "\"$key\" in:body" --limit 1000 --json number,url,body 2>/dev/null) \
    || { echo "error: gh issue list failed for $repo"; exit 1; }
  hits=$(jq -r --arg k "$key" '.[] | select(.body | test("(^|[^A-Za-z0-9-])" + $k + "($|[^0-9])")) | "\(.number)\t\(.url)"' <<<"$list")
  count=$(grep -c . <<<"$hits")
  [ "$count" -eq 0 ] && { echo "none: no open issue in $repo links $key"; return; }
  [ "$count" -eq 1 ] && { cut -f2 <<<"$hits"; return; }
  while IFS=$'\t' read -r n url; do
    subs=$(gh api "repos/$repo/issues/$n" --jq '.sub_issues_summary.total // 0' 2>/dev/null) \
      || { echo "error: gh api failed for $repo#$n"; exit 1; }
    [ "$subs" -gt 0 ] && parents="$parents$url"$'\n'
  done <<<"$hits"
  [ "$(grep -c . <<<"$parents")" -eq 1 ] && { printf '%s' "$parents"; return; }
  echo "none: $count open issues in $repo link $key, none of them the one parent"
}

issue() {
  local branch=$1 repo=$2 key prefixes
  prefixes=$("$skills"/setup/config.sh prefixes) || { echo "$prefixes"; exit 1; }
  if ! key=$(ticket_key "$branch" "$prefixes"); then echo "none: branch ${branch:-?} names no issue (<prefix>/<n>-<slug> or <prefix>/<KEY>)"
  elif [[ $key =~ ^[0-9] ]]; then by_number "$branch" "$repo" "${key%%-*}" "${key#*-}"
  else by_key "$repo" "$key"; fi
}

case ${1:-} in
  slug) [ $# -eq 2 ] || { echo "usage: issue-key.sh slug <title>" >&2; exit 2; }; slug "$2" ;;
  issue) [ $# -eq 3 ] || { echo "usage: issue-key.sh issue <branch> <owner/repo>" >&2; exit 2; }; issue "$2" "$3" ;;
  *) echo "usage: issue-key.sh slug <title> | issue <branch> <owner/repo>" >&2; exit 2 ;;
esac
