#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
The one writer of the work log: how the work went, one JSON line per item.
  log.sh add --kind <steer|decision|flow> --text <text> [--session <id>] [--stage <name>]
             [--option <text>]... [--pick <text>] [--recommended <yes|no>] [--tipped <text>]
  log.sh show [--session <id>]     every line of the log, oldest first; with --session only that session's lines
File: <dir>/<YYYY-MM>.jsonl, the month of the line's time (UTC). <dir> is $WORK_LOG_DIR, else
${CLAUDE_CONFIG_DIR:-$HOME/.claude}/work-log. Never committed: it is outside every repo.
add deletes the files of months more than 3 before the current one.
Each line:
  time     when the line was written
  session  --session, else $CLAUDE_CODE_SESSION_ID
  repo     origin's owner/repo of the working directory; an origin outside GitHub gives the repo's name, none gives ""
  kind     steer, decision or flow
  work     the ticket of the session's stage record (stage.sh show); a ticket URL is cut to its key or `#<n>`
  stage    --stage (a name of `stage.sh stages`), else the stage of that record
  text     --text
A decision also holds options (every --option, at least one), pick, recommended (true or false) and tipped (what
tipped it, "" when nothing was named); the other kinds take none of these.
Without a session id, or without a config root for the working directory (setup/config.sh root), nothing is stored:
add prints `none: <reason>`.
Exit 0; 1 with `error: <cause>`; 2 on a usage error.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$here"/../setup/patterns.sh

KINDS="steer decision flow"

dir() { printf '%s' "${WORK_LOG_DIR:-${CLAUDE_CONFIG_DIR:-$HOME/.claude}/work-log}"; }

usage() { echo "usage: log.sh add --kind <steer|decision|flow> --text <text> [--session <id>] [--stage <name>] [--option <text>]... [--pick <text>] [--recommended <yes|no>] [--tipped <text>] | show [--session <id>]" >&2; exit 2; }

months() { ls "$(dir)" 2>/dev/null | grep -E '^[0-9]{4}-[0-9]{2}\.jsonl$' | sed 's/\.jsonl$//'; }

first_kept() {
  local n=$((10#${1%-*} * 12 + 10#${1#*-} - 4))
  printf '%04d-%02d' $((n / 12)) $((n % 12 + 1))
}

work_of() {
  local key="($JIRA_KEY)\$" number='/(issues|pull)/([0-9]+)$'
  case $1 in
    *://*)
      if [[ $1 =~ $key ]]; then echo "${BASH_REMATCH[1]}"
      elif [[ $1 =~ $number ]]; then echo "#${BASH_REMATCH[2]}"
      else echo "${1##*/}"; fi ;;
    *) echo "$1" ;;
  esac
}

cmd=${1:-}; [ $# -eq 0 ] || shift
case $cmd in
  add)
    kind='' text='' session=${CLAUDE_CODE_SESSION_ID:-} stage='' options='[]' pick='' recommended='' tipped='' decision_flags=''
    while [ $# -gt 0 ]; do
      [ $# -ge 2 ] || usage
      case $1 in
        --kind|--text|--session|--stage) printf -v "${1#--}" '%s' "$2" ;;
        --pick|--recommended|--tipped) printf -v "${1#--}" '%s' "$2"; decision_flags=1 ;;
        --option) options=$(jq -c --arg o "$2" '. + [$o]' <<<"$options"); decision_flags=1 ;;
        *) usage ;;
      esac
      shift 2
    done
    [ -n "$kind" ] && [ -n "$text" ] || { echo "error: add needs --kind and --text"; exit 1; }
    case " $KINDS " in *" $kind "*) ;; *) echo "error: unknown kind $kind (kinds: $KINDS)"; exit 1 ;; esac
    if [ "$kind" = decision ]; then
      case $recommended in yes|no) ;; *) recommended='' ;; esac
      [ "$options" != '[]' ] && [ -n "$pick" ] && [ -n "$recommended" ] || { echo "error: a decision needs --option, --pick and --recommended <yes|no>"; exit 1; }
    else
      [ -z "$decision_flags" ] || { echo "error: --option, --pick, --recommended and --tipped belong to a decision"; exit 1; }
    fi
    stages=$("$here"/stage.sh stages)
    [ -z "$stage" ] || grep -qxF -- "$stage" <<<"$stages" || { echo "error: unknown stage $stage (stages: $(echo $stages))"; exit 1; }
    [[ $session =~ ^[A-Za-z0-9_-]+$ ]] || { echo "none: no session id (--session or CLAUDE_CODE_SESSION_ID)"; exit 0; }
    root=$("$here"/../setup/config.sh root) || { echo "$root"; exit 1; }
    case $root in none:*) echo "$root"; exit 0 ;; esac
    now=$(date -u +%FT%TZ)
    origin=$(git remote get-url origin 2>/dev/null)
    repo=$(github_repo "$origin" || repo_name "$origin")
    record=$(CLAUDE_CODE_SESSION_ID=$session "$here"/stage.sh show)
    work=$(work_of "$(sed -n 's/^ticket: //p' <<<"$record" | head -n 1)")
    [ -n "$stage" ] || stage=$(sed -n 's/^stage: //p' <<<"$record" | head -n 1)
    mkdir -p "$(dir)" || { echo "error: cannot create $(dir)"; exit 1; }
    kept=$(first_kept "${now:0:7}")
    months | while IFS= read -r month; do
      [[ $month < $kept ]] && rm -f "$(dir)/$month.jsonl"
    done
    jq -nc --arg time "$now" --arg session "$session" --arg repo "$repo" --arg kind "$kind" --arg work "$work" \
      --arg stage "$stage" --arg text "$text" --argjson options "$options" --arg pick "$pick" \
      --arg recommended "$recommended" --arg tipped "$tipped" \
      '{time: $time, session: $session, repo: $repo, kind: $kind, work: $work, stage: $stage, text: $text}
       + if $kind == "decision" then {options: $options, pick: $pick, recommended: ($recommended == "yes"), tipped: $tipped} else {} end' \
      >> "$(dir)/${now:0:7}.jsonl" || { echo "error: cannot write in $(dir)"; exit 1; } ;;
  show)
    session=''
    case $# in 0) ;; 2) [ "$1" = --session ] || usage; session=$2 ;; *) usage ;; esac
    lines=$(months | while IFS= read -r month; do
      if [ -n "$session" ]; then jq -c --arg s "$session" 'select(.session == $s)' "$(dir)/$month.jsonl"
      else cat "$(dir)/$month.jsonl"; fi
    done)
    [ -n "$lines" ] || { echo "none: no work log${session:+ for session $session} in $(dir)"; exit 0; }
    printf '%s\n' "$lines" ;;
  *) usage ;;
esac
