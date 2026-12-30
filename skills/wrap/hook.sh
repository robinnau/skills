#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
Session hooks for the work memory, registered by the plugin's hooks/hooks.json. Reads the hook input JSON on stdin.
  hook.sh start   SessionStart: writes the session record, prints as context your open issues in origin's GitHub
                  repo, the wiki pages (when work.md has `wiki:`), the branch's .handoffs/ note (when one exists) and, when no
                  stage is recorded for the session or its branch, how to record work without a ticket (stage.sh).
  hook.sh end     SessionEnd: starts a detached headless /wrap.
Silent no-op without a config root for the session's folder (setup/config.sh), and inside a headless wrap (WRAP_RUNNING).
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
[ -z "${WRAP_RUNNING:-}" ] || exit 0
in=$(cat)
field() { jq -r "$1 // empty" <<<"$in"; }
has_typed_prompt() { [ -f "$1" ] && jq -e 'select(.type=="user" and (.message.content|type)=="string") ' "$1" >/dev/null 2>&1; }
sid=$(field .session_id) cwd=$(field .cwd)
[ -n "$sid" ] && [ -d "$cwd" ] || exit 0
skills=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
. "$skills"/setup/patterns.sh
root=$("$skills"/setup/config.sh root "$cwd") || exit 0
case $root in none:*|'') exit 0 ;; esac
cache=~/.cache/work-memory
mkdir -p "$cache"
remote=$(git -C "$cwd" remote get-url origin 2>/dev/null)
ghrepo=$(github_repo "$remote")
name=$(basename "${ghrepo:-$root}")

case $1 in
  start)
    rec=$cache/$sid.json
    [ -f "$rec" ] || jq -n --arg start "$(date -u +%FT%TZ)" --arg head "$(git -C "$cwd" rev-parse HEAD 2>/dev/null)" \
      --arg cwd "$cwd" --arg remote "$remote" '{start:$start, head:$head, cwd:$cwd, remote:$remote}' > "$rec"
    if [ -n "$ghrepo" ]; then
      if items=$(gh issue list --repo "$ghrepo" --state open --assignee @me --json title,url,labels -L 200 2>/dev/null); then
        echo "$name open work (issues in $ghrepo assigned to you):"
        jq -r '.[] | "\(.title)  [\([.labels[].name] | join(","))]  \(.url)"' <<<"$items" | grep . || echo "none"
      else echo "$name open work: gh issue list failed (gh auth status)"; fi
    fi
    dir=$("$skills"/wiki/where.sh "$cwd" | sed -n 's/^dir: //p')
    pages=$([ -n "$dir" ] && cd "$dir" 2>/dev/null && ls *.md 2>/dev/null | sed 's/\.md$//' | paste -sd, - | sed 's/,/, /g')
    [ -n "$pages" ] && echo "Wiki pages in $dir: $pages"
    k=$(git -C "$cwd" branch --show-current 2>/dev/null | grep -oE "$JIRA_KEY" | head -1)
    [ -n "$k" ] && h=$(git -C "$cwd" rev-parse --show-toplevel)/.handoffs/HANDOFF-$k.md && [ -f "$h" ] && { echo "Handoff for $k (${h}):"; cat "$h"; }
    case $(cd "$cwd" && CLAUDE_CODE_SESSION_ID=$sid "$skills"/work/stage.sh show) in none:*)
      echo "No stage is recorded for this session. If it changes code without /work, /shape or /build, record the work under a slug of 2-5 kebab-case words that names it: $skills/work/stage.sh set --ticket <slug> --stage implement, and --stage verify --next \"<the user's test>\" when you stop for their test." ;;
    esac ;;
  end)
    [ -f "$cache/$sid.wrapped" ] && exit 0
    has_typed_prompt "$(field .transcript_path)" || exit 0
    echo "== $(date +%F\ %T) $name $sid" >> "$cache/wrap.log"
    cd "$cwd" && WRAP_RUNNING=1 nohup claude -p "/wrap $sid" >> "$cache/wrap.log" 2>&1 < /dev/null &
    ;;
esac
exit 0
