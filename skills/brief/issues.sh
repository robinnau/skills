#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
/brief's Issues group: your open GitHub issues across all repos (gh search issues --assignee @me --state open).
Usage: issues.sh
Output, In work first, then In review, then finished parents, then errors:
  in work: <url> <title>[ [<label>, …]]
  in review: <url> <title>[ [<label>, …]]     an open PR closes it (closedByPullRequestsReferences)
  close: <url> <title>                        a finished parent: it has sub-issues and all are closed
  error: <cause>                              one issue's lookup failed (that issue is left out), or the search
                                              hit its limit of 100
Exit 0; 1 with one error: line when the search fails; 2 on a usage error.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail

[ $# -eq 0 ] || { echo "usage: issues.sh" >&2; exit 2; }
limit=100
errf=$(mktemp) || { echo "error: mktemp failed"; exit 1; }
trap 'rm -f "$errf"' EXIT
found=$(gh search issues --assignee @me --state open --limit "$limit" --json url,title,labels,repository,number \
  --jq '.[] | [.url, .repository.nameWithOwner, (.number | tostring), (.title | gsub("[\r\n\t]+"; " ")),
    ([.labels[].name] | join(", "))] | join("\u001f")' 2>"$errf") \
  || { echo "error: gh search issues failed: $(head -1 "$errf")"; exit 1; }

work= review= close= errors= count=0
while IFS=$'\x1f' read -r url repo n title labels; do
  [ -n "$url" ] || continue
  count=$((count + 1))
  line="$url $title${labels:+ [$labels]}"
  prs=$(gh issue view "$url" --json closedByPullRequestsReferences --jq '.closedByPullRequestsReferences | length' </dev/null 2>"$errf") \
    || { errors+="error: gh issue view $url failed: $(head -1 "$errf")"$'\n'; continue; }
  subs=$(gh api "repos/$repo/issues/$n" --jq '.sub_issues_summary | "\(.total // 0) \(.completed // 0)"' </dev/null 2>"$errf") \
    || { errors+="error: gh api repos/$repo/issues/$n failed: $(head -1 "$errf")"$'\n'; continue; }
  if [ "${prs:-0}" -gt 0 ]; then review+="in review: $line"$'\n'; else work+="in work: $line"$'\n'; fi
  set -- $subs
  [ "${1:-0}" -gt 0 ] && [ "$1" = "${2:-}" ] && close+="close: $url $title"$'\n'
done <<<"$found"
[ "$count" -lt "$limit" ] || errors+="error: $limit or more open issues; only the first $limit are listed"$'\n'
printf '%s' "$work" "$review" "$close" "$errors"
