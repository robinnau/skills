JIRA_KEY='[A-Z][A-Z0-9]+-[0-9]+'
_ISSUE_KEY='[0-9]+-[a-z0-9-]+'

_origin_path() { local u=${1%/}; printf '%s' "${u%.git}"; }

github_repo() {
  local u re='^(https://github\.com/|git@github\.com:|ssh://git@github\.com/)([^/]+/[^/]+)$'
  u=$(_origin_path "$1")
  [[ $u =~ $re ]] || return 1
  echo "${BASH_REMATCH[2]}"
}

repo_name() {
  local u
  u=$(_origin_path "$1")
  [ -n "$u" ] && echo "${u##*[/:]}"
  return 0
}

is_ticket_key() {
  local re="^($JIRA_KEY|$_ISSUE_KEY)\$"
  [[ $1 =~ $re ]]
}

ticket_key() {
  local p
  for p in ${2:-}; do
    case $1 in "$p"/*) is_ticket_key "${1#*/}" && { echo "${1#*/}"; return 0; } ;; esac
  done
  return 1
}

main_checkout() {
  git -C "$1" worktree list --porcelain 2>/dev/null | awk 'NR == 1 {print substr($0, 10)}'
}
