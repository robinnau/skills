#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
Closes /wrap: sets the marker. Wiki pages are edited by the wiki skill before this runs; the state went through the
comment operation. With a wiki folder, the wiki skill's commit.sh then commits every change in it on the session's
branch and pushes.
Usage: write.sh <session_id> [<wiki dir>]
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -euo pipefail
[ $# -ge 1 ] && [ $# -le 2 ] || { echo "usage: write.sh <session_id> [<wiki dir>]" >&2; exit 2; }
sid=$1 dir=${2:-}
cache=~/.cache/work-memory
fail() { echo "error: $*" >&2; exit 1; }
[ -n "$sid" ] || fail "session id is empty; pass the session: id gather.sh printed"
[ -z "$dir" ] || [ -d "$dir" ] || fail "no wiki folder $dir"

mkdir -p "$cache"
touch "$cache/$sid.wrapped"
echo "marked: $sid"

[ -n "$dir" ] || exit 0
skills=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
exec "$skills"/wiki/commit.sh "$dir" "wrap: $(git -C "$dir" branch --show-current)" --all
