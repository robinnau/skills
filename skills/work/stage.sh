#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
The one owner of a ticket's stage: which ticket a session works on, its stage, and its links.
  stage.sh stages                  the stage names in order, one per line
  stage.sh set [--stage <name>] [--ticket <ref>] [--ticket-url <url>] [--branch <branch>] [--test-url <url>] [--pr-url <url>] [--next <text>]
  stage.sh show                    the status of the session's ticket
<ref> is a ticket's key or issue URL; work without a ticket takes a slug that names it.
The stage belongs to the ticket: set writes it to the record of every session of that ticket, so each shows the same.
A session without a record stands for the ticket whose recorded branch is the working directory's branch: show prints
that record, and set goes on from it.
set keeps every stored value it is not given while the ticket stays the same; another ticket starts with what its
sessions stored, else empty. An empty value takes its line out. A session's first set needs --stage, and --ticket
unless its branch names one.
--test-url is where the local test server answers while the user tests (http://localhost:4200); `--test-url ""` once
it is stopped.
File: <dir>/<session id>.md, lines `<key>: <value>` (ticket, stage, index, total, ticket-url, branch, test-url, pr-url,
next, updated).
<dir> is $WORK_STATUS_DIR, else ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/work-status. The session id is $CLAUDE_CODE_SESSION_ID.
Without a session id nothing is stored: set and show print `none: <reason>`. A file untouched for 30 days is deleted by set.
set appends a flow event to the work log (log.sh) when the ticket's stage changes (`stage: <from> → <to>`), and when
--next starts with `stuck:` and differs from the stored one (the --next text). An event that cannot be written →
`warn: work log: <cause>`; the stage is set all the same.
Exit 0; 1 with `error: <cause>`; 2 on a usage error.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail

STAGES="shape prototype implement verify ship"
KEYS="ticket stage index total ticket-url branch test-url pr-url next updated"

dir() { printf '%s' "${WORK_STATUS_DIR:-${CLAUDE_CONFIG_DIR:-$HOME/.claude}/work-status}"; }

file() {
  local id=${CLAUDE_CODE_SESSION_ID:-}
  [[ $id =~ ^[A-Za-z0-9_-]+$ ]] || return 1
  printf '%s/%s.md' "$(dir)" "$id"
}

stored() { [ -f "$1" ] && sed -n "s/^$2: //p" "$1" | head -n 1; }

records_with() {
  local f
  ls -t "$(dir)"/*.md 2>/dev/null | while IFS= read -r f; do
    [ "$(stored "$f" "$1")" != "$2" ] || printf '%s\n' "$f"
  done
}

record_of_branch() {
  local branch
  branch=$(git branch --show-current 2>/dev/null)
  [ -n "$branch" ] && records_with branch "$branch" | head -n 1
}

index_of() {
  local i=0 s
  for s in $STAGES; do i=$((i + 1)); [ "$s" = "$1" ] && { echo "$i"; return 0; }; done
  return 1
}

put() { printf -v "v_${1//-/_}" '%s' "$2"; }
get() { local n="v_${1//-/_}"; printf '%s' "${!n:-}"; }

log_flow() {
  local out
  out=$("$(dirname "${BASH_SOURCE[0]}")"/log.sh add --kind flow --text "$1") || echo "warn: work log: ${out#error: }"
}

usage() { echo "usage: stage.sh stages | set [--stage <name>] [--ticket <ref>] [--ticket-url <url>] [--branch <branch>] [--test-url <url>] [--pr-url <url>] [--next <text>] | show" >&2; exit 2; }

cmd=${1:-}; [ $# -eq 0 ] || shift
case $cmd in
  stages) printf '%s\n' $STAGES ;;
  show)
    f=$(file) || { echo "none: CLAUDE_CODE_SESSION_ID is unset or not a session id"; exit 0; }
    [ -f "$f" ] || f=$(record_of_branch)
    [ -n "$f" ] || { echo "none: no stage recorded for this session"; exit 0; }
    cat "$f"; echo "file: $f" ;;
  set)
    given=" "
    while [ $# -gt 0 ]; do
      case $1 in
        --stage|--ticket|--ticket-url|--branch|--test-url|--pr-url|--next) [ $# -ge 2 ] || usage; put "${1#--}" "$2"; given="$given${1#--} "; shift 2 ;;
        *) usage ;;
      esac
    done
    stage=$(get stage)
    if [ -n "$stage" ]; then index_of "$stage" >/dev/null || { echo "error: unknown stage $stage (stages: $STAGES)"; exit 1; }; fi
    f=$(file) || { echo "none: CLAUDE_CODE_SESSION_ID is unset or not a session id"; exit 0; }
    mkdir -p "$(dir)" || { echo "error: cannot create $(dir)"; exit 1; }
    find "$(dir)" -maxdepth 1 -name '*.md' -mtime +30 -delete 2>/dev/null
    held=$f; [ -f "$held" ] || held=$(record_of_branch)
    ticket=$(get ticket); ticket=${ticket:-$(stored "$held" ticket)}
    [ -n "$ticket" ] || { echo "error: the session's first set needs --ticket and --stage"; exit 1; }
    [ "$(stored "$held" ticket)" = "$ticket" ] || held=$(records_with ticket "$ticket" | head -n 1)
    stage_before=$(stored "$held" stage) next_before=$(stored "$held" next)
    for k in stage ticket-url branch test-url pr-url next; do
      case $given in *" $k "*) ;; *) put "$k" "$(stored "$held" "$k")" ;; esac
    done
    stage=$(get stage)
    [ -n "$stage" ] || { echo "error: the session's first set needs --ticket and --stage"; exit 1; }
    put ticket "$ticket"
    put index "$(index_of "$stage")"
    put total "$(set -- $STAGES; echo $#)"
    put updated "$(date '+%Y-%m-%d %H:%M')"
    tmp=$(mktemp "$(dir)/.stage.XXXXXX") || { echo "error: cannot write in $(dir)"; exit 1; }
    for k in $KEYS; do val=$(get "$k"); [ -z "$val" ] || printf '%s: %s\n' "$k" "$val"; done > "$tmp"
    records_with ticket "$ticket" | while IFS= read -r other; do
      [ "$other" = "$f" ] || { cp "$tmp" "$tmp.copy" && mv "$tmp.copy" "$other"; }
    done
    mv "$tmp" "$f"
    cat "$f"; echo "file: $f"
    [ "$stage" = "$stage_before" ] || log_flow "stage: ${stage_before:+$stage_before → }$stage"
    case $(get next) in stuck:*) [ "$(get next)" = "$next_before" ] || log_flow "$(get next)" ;; esac ;;
  *) usage ;;
esac
