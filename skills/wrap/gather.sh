#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
Raw material for /wrap: session, config root, wiki, git since start, condensed transcript, the session's issue.
The transcript: one line per prompt (`user:`), reply (`claude:`) and question of a question card
(`asked: <question> [<options>] → <answer>`).
Usage: gather.sh [session_id]   (no id → $CLAUDE_CODE_SESSION_ID, the calling session; else newest transcript of $PWD)
The STATE section's issue: the one /work claimed (session record), else the one the session's
<prefix>/<n>-<slug> or <prefix>/<KEY> branch names (/work's issue-key.sh).
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail
. "$(dirname "${BASH_SOURCE[0]}")"/session.sh

sid=${1:-${CLAUDE_CODE_SESSION_ID:-}}
if [ -z "$sid" ]; then
  tx=$(ls -t "$(transcript_dir "$PWD")"/*.jsonl 2>/dev/null | head -1)
  sid=$(basename "${tx:-}" .jsonl)
else
  tx=$(find ~/.claude/projects -maxdepth 2 -name "$sid.jsonl" | head -1)
fi
[ -f "${tx:-}" ] || { echo "error: no transcript for session '${sid}'"; exit 1; }
recf() { session_field "$sid" "$1"; }
skip() { echo "skip: $*"; session_mark_wrapped "$sid"; exit 0; }

cwd=$(recf .cwd); [ -z "$cwd" ] && cwd=$(jq -r 'select(.cwd) | .cwd' "$tx" | head -1)
branch=$(jq -r 'select(.gitBranch) | .gitBranch' "$tx" | tail -1)
started=$(recf .start); [ -z "$started" ] && started=$(jq -r 'select(.timestamp) | .timestamp' "$tx" | head -1)
skills=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
. "$skills"/setup/patterns.sh
ghrepo=$(git -C "$cwd" remote get-url origin 2>/dev/null || recf .remote)
ghrepo=$(github_repo "$ghrepo")

echo "# SESSION"
echo "session: $sid"
echo "cwd: $cwd$([ -d "$cwd" ] || echo ' (gone)')"
echo "branch: ${branch:-?}"
echo "started: $started"
session_is_wrapped "$sid" && echo "note: already wrapped once"

[ -d "$cwd" ] || skip "the session's folder $cwd is gone"
root=$("$skills"/setup/config.sh root "$cwd") || { echo "$root"; exit 1; }
case $root in none:*) skip "no config root (${root#none: })" ;; esac
echo "config: $root/docs/agents/issue-tracker.md"
w=$("$skills"/wiki/where.sh "$cwd") || { echo "$w"; exit 1; }
case $w in
  none:*) echo "wiki: none (${w#none: })" ;;
  *) echo "wiki: $(sed -n 's/^dir: //p' <<<"$w")"; echo "start: $(sed -n 's/^start: //p' <<<"$w")" ;;
esac

echo "# GIT"
if [ -d "$cwd" ] && [ -n "$branch" ]; then
  start=$(recf .head); [ -z "$start" ] && start=$(git -C "$cwd" rev-list -1 --before="$started" "$branch" 2>/dev/null)
  echo "start: ${start:-none (branch is newer than the session)}"
  echo "## commits"
  git -C "$cwd" log --format='%h %s' ${start:+$start..}"$branch" 2>/dev/null | head -30
  echo "## diff"
  git -C "$cwd" diff --stat ${start:-HEAD} 2>/dev/null | tail -15
  echo "## uncommitted"
  git -C "$cwd" status --short 2>/dev/null | head -15
else
  echo "no git: cwd gone or branch unknown"
fi

echo "# TRANSCRIPT"
localtime='(.timestamp | sub("\\.[0-9]+Z$";"Z") | fromdate | strflocaltime("%H:%M"))'
jq -r "select(.isSidechain != true and (.type==\"user\" or .type==\"assistant\")) |
  $localtime as \$t |
  if .type==\"user\" and (.message.content|type)==\"string\" then
    .message.content as \$c |
    if (\$c|test(\"<command-name>\")) then
      \"\(\$t) user: \(\$c | capture(\"<command-name>(?<n>[^<]*)</command-name>\").n) \((\$c | capture(\"<command-args>(?<a>[^<]*)</command-args>\").a | gsub(\"\\\\s+\";\" \") | .[0:400]) // \"\")\"
    elif (\$c|startswith(\"<\")) then empty
    else \"\(\$t) user: \(\$c | gsub(\"\\\\s+\";\" \") | .[0:400])\" end
  elif .type==\"user\" and (.toolUseResult|type)==\"object\" and (.toolUseResult.answers|type)==\"object\" then
    .toolUseResult as \$r | \$r.questions[]? |
    \"\(\$t) asked: \(.question | gsub(\"\\\\s+\";\" \") | .[0:300]) [\([.options[]?.label] | join(\" | \"))] → \((\$r.answers[.question] // \"no answer\") | tostring | gsub(\"\\\\s+\";\" \") | .[0:300])\"
  elif .type==\"assistant\" then
    .message.content[]? | select(.type==\"text\") | \"\(\$t) claude: \(.text | gsub(\"\\\\s+\";\" \") | .[0:400])\"
  else empty end" "$tx" 2>/dev/null | tail -300

echo "# STATE"
url=$(recf .issue)
if [ -z "$url" ]; then
  if [ -z "$ghrepo" ]; then echo "none: origin is not on GitHub"
  else
    found=$(cd "$cwd" 2>/dev/null || { echo "none: $cwd is gone, so are its branch prefixes"; exit 0; }
      "$skills"/work/issue-key.sh issue "$branch" "$ghrepo")
    case $found in none:*|error:*) echo "$found" ;; *) url=$found ;; esac
  fi
fi
if [ -n "$url" ]; then
  if ! v=$(gh issue view "$url" --json title,url,state,assignees,closedByPullRequestsReferences,comments 2>&1); then echo "none: gh failed for $url: $v"
  else jq -r '"issue: \(.url)", "title: \(.title)",
      "status: \(if .state == "CLOSED" then "Done" elif (.closedByPullRequestsReferences | length) > 0 then "In review" elif (.assignees | length) > 0 then "In work" else "To do" end)",
      "## last comment", (.comments[-1] | if . then "\(.author.login) \(.createdAt):\n\(.body)" else "none" end)' <<<"$v"
  fi
fi
