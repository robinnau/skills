#!/bin/bash
print_help() {
  cat <<'HELP'
PreToolUse hook for Bash, registered in hooks.json: runs bash_guard.py on the call read from stdin.
Exit 2 refuses the command. Fails closed: no python3, or a guard that crashes, refuses it too.
Check: python3 test_bash_guard.py.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
case "$0" in */*) here="${0%/*}" ;; *) here=. ;; esac
python3 "$here/bash_guard.py"
rc=$?
[ "$rc" -eq 0 ] && exit 0
[ "$rc" -eq 2 ] || echo "bash guard: could not check the command (exit $rc), so it is refused" >&2
exit 2
