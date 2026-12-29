#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
Raw material for /wiki: the repo's wiki folder (where.sh) and its pages (name, non-empty lines, first line).
Usage: gather.sh [<dir>]   (default: cwd; the wiki of that folder's config root)
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail
[ $# -le 1 ] || { echo "usage: gather.sh [<dir>]" >&2; exit 2; }

w=$("$(dirname "$0")"/where.sh "${1:-.}") || { echo "$w"; exit 1; }
case $w in none:*) echo "skip: no wiki (${w#none: })"; exit 0 ;; esac
dir=$(sed -n 's/^dir: //p' <<<"$w") start=$(sed -n 's/^start: //p' <<<"$w")

sed -n '/^start: /!p' <<<"$w"
echo "start: $start$([ -f "$start" ] || echo ' (missing)')"
echo "# PAGES"
find "$dir" -maxdepth 1 -name '*.md' 2>/dev/null | sort | while IFS= read -r f; do
  first=$(awk 'NR==1&&/^---$/{fm=1;next} fm{if(/^---$/)fm=0;next} /^# /||!NF{next} {print;exit}' "$f" | cut -c1-120)
  echo "$(basename "$f" .md) ($(grep -c . "$f") lines): $first"
done
