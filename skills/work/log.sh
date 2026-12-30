#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
The one writer of the work log: how the work went, one JSON line per item.
  log.sh add --kind <steer|decision|flow> --text <text> [--session <id>]
             [--option <text>]... [--pick <text>] [--recommended <yes|no>] [--tipped <text>]
  log.sh show                      every line of the log, oldest first
File: <dir>/<YYYY-MM>.jsonl, the month of the line's time (UTC). <dir> is $WORK_LOG_DIR, else
${CLAUDE_CONFIG_DIR:-$HOME/.claude}/work-log. Never committed: it is outside every repo.
add deletes the files of months more than 3 before the current one.
Each line: time, session, repo (origin's owner/repo of the working directory, else its name), kind, work and stage
(the ticket and stage of the session's stage record, stage.sh show), text.
A decision also holds options (every --option, at least one), pick, recommended (true or false) and tipped (what
tipped it, empty when nothing was named); the other kinds take none of these.
The session is --session, else $CLAUDE_CODE_SESSION_ID. Without a session id, or without a config root for the
working directory (setup/config.sh root), nothing is stored: add prints `none: <reason>`.
Exit 0; 1 with `error: <cause>`; 2 on a usage error.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$here"/../setup/patterns.sh

dir() { printf '%s' "${WORK_LOG_DIR:-${CLAUDE_CONFIG_DIR:-$HOME/.claude}/work-log}"; }

KINDS="steer decision flow"

usage() { echo "usage: log.sh add --kind <steer|decision|flow> --text <text> [--session <id>] [--option <text>]... [--pick <text>] [--recommended <yes|no>] [--tipped <text>] | show" >&2; exit 2; }

months() { ls "$(dir)" 2>/dev/null | grep -E '^[0-9]{4}-[0-9]{2}\.jsonl$' | sed 's/\.jsonl$//'; }

first_kept() {
  local n=$((10#${1%-*} * 12 + 10#${1#*-} - 4))
  printf '%04d-%02d' $((n / 12)) $((n % 12 + 1))
}

cmd=${1:-}; [ $# -eq 0 ] || shift
case $cmd in
  add)
    kind='' text='' session=${CLAUDE_CODE_SESSION_ID:-} options='[]' pick='' recommended='' tipped=''
    while [ $# -gt 0 ]; do
      case $1 in
        --kind|--text|--session|--pick|--recommended|--tipped) [ $# -ge 2 ] || usage; printf -v "${1#--}" '%s' "$2"; shift 2 ;;
        --option) [ $# -ge 2 ] || usage; options=$(jq -c --arg o "$2" '. + [$o]' <<<"$options"); shift 2 ;;
        *) usage ;;
      esac
    done
    [ -n "$kind" ] && [ -n "$text" ] || { echo "error: add needs --kind and --text"; exit 1; }
    case " $KINDS " in *" $kind "*) ;; *) echo "error: unknown kind $kind (kinds: $KINDS)"; exit 1 ;; esac
    if [ "$kind" = decision ]; then
      case $recommended in yes|no) ;; *) recommended='' ;; esac
      [ "$options" != '[]' ] && [ -n "$pick" ] && [ -n "$recommended" ] || { echo "error: a decision needs --option, --pick and --recommended <yes|no>"; exit 1; }
    else
      [ "$options$pick$recommended$tipped" = '[]' ] || { echo "error: --option, --pick, --recommended and --tipped belong to a decision"; exit 1; }
    fi
    [[ $session =~ ^[A-Za-z0-9_-]+$ ]] || { echo "none: no session id (--session or CLAUDE_CODE_SESSION_ID)"; exit 0; }
    root=$("$here"/../setup/config.sh root) || { echo "$root"; exit 1; }
    case $root in none:*) echo "$root"; exit 0 ;; esac
    now=$(date -u +%FT%TZ)
    origin=$(git remote get-url origin 2>/dev/null)
    repo=$(github_repo "$origin" || repo_name "$origin")
    record=$(CLAUDE_CODE_SESSION_ID=$session "$here"/stage.sh show)
    mkdir -p "$(dir)" || { echo "error: cannot create $(dir)"; exit 1; }
    kept=$(first_kept "${now:0:7}")
    months | while IFS= read -r month; do
      [[ $month < $kept ]] && rm -f "$(dir)/$month.jsonl"
    done
    jq -nc --arg time "$now" --arg session "$session" --arg repo "$repo" --arg kind "$kind" \
      --arg work "$(sed -n 's/^ticket: //p' <<<"$record")" --arg stage "$(sed -n 's/^stage: //p' <<<"$record")" \
      --arg text "$text" --argjson options "$options" --arg pick "$pick" --arg recommended "$recommended" --arg tipped "$tipped" \
      '{time: $time, session: $session, repo: $repo, kind: $kind, work: $work, stage: $stage, text: $text}
       + if $kind == "decision" then {options: $options, pick: $pick, recommended: ($recommended == "yes"), tipped: $tipped} else {} end' \
      >> "$(dir)/${now:0:7}.jsonl" || { echo "error: cannot write in $(dir)"; exit 1; } ;;
  show)
    [ $# -eq 0 ] || usage
    [ -n "$(months)" ] || { echo "none: no work log in $(dir)"; exit 0; }
    months | while IFS= read -r month; do cat "$(dir)/$month.jsonl"; done ;;
  *) usage ;;
esac
