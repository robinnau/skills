#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
Where a repo's wiki is: the folder work.md's `wiki:` key names, relative to the config root, flat.
Usage: where.sh [<dir>]   (default: cwd) prints
  root: <path>     the config root (setup/config.sh)
  repo: <name>     the repo part of origin's owner/repo; no origin → the main checkout's folder name
  dir: <path>      config root + wiki:, whether it exists yet or not
  start: <path>    the start page, <dir>/<name>.md
or none: <reason> without a config root or without a `wiki:` key. Exit 0; 1 with error:; 2 on a usage error.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail
[ $# -le 1 ] || { echo "usage: where.sh [<dir>]" >&2; exit 2; }
skills=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
config=$skills/setup/config.sh
. "$skills"/setup/patterns.sh

root=$("$config" root "${1:-.}") || { echo "$root"; exit 1; }
case $root in none:*) echo "$root"; exit 0 ;; esac
wiki=$("$config" key wiki "$root") || { echo "$wiki"; exit 1; }
[ -n "$wiki" ] || { echo "none: no wiki: key in $root/docs/agents/work.md"; exit 0; }
while [ "${wiki%/}" != "$wiki" ]; do wiki=${wiki%/}; done
case /$wiki/ in /./*|*/../*|//*) echo "error: wiki: $wiki in $root/docs/agents/work.md must be a folder below the config root"; exit 1 ;; esac

name=$(repo_name "$(git -C "$root" remote get-url origin 2>/dev/null)")
[ -n "$name" ] || name=$(basename "$(main_checkout "$root")")
echo "root: $root"
echo "repo: $name"
echo "dir: $root/$wiki"
echo "start: $root/$wiki/$name.md"
