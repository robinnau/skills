#!/usr/bin/env bash
print_help() {
  cat <<'HELP'
Raw material for /brief's Repo group: notes, jira, sentry, dependabot.
Usage: gather.sh   run from the session's launch dir
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -uo pipefail

launch=$PWD
skills=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
. "$skills"/setup/patterns.sh
root=$(git rev-parse --show-toplevel) || { echo "error: not a git repo"; exit 1; }
cd "$root"
today=$(date +%F)
me=$(git config user.email)
main=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
tx=~/.claude/projects/$(printf %s "$main${launch#"$root"}" | sed 's#[/.]#-#g')
localdate='(sub("\\.[0-9]+Z$";"Z") | sub("\\+00:00$";"Z") | fromdate | strflocaltime("%Y-%m-%d %H:%M"))'

prompts() {
  find "$tx"* -maxdepth 1 -name '*.jsonl' -mtime -45 -print0 2>/dev/null | xargs -0 jq -r "
    select(.type==\"user\" and .isSidechain!=true and (.message.content|type)==\"string\" and (.message.content|startswith(\"<\")|not))
    | \"\(.timestamp | $localdate) \(.message.content | gsub(\"\\\\s+\";\" \") | .[0:160])\"" 2>/dev/null
}

last=$( { prompts | cut -c1-10; git log --all --author="$me" --since=45.days --date=format-local:%F --format=%ad; } \
  | awk -v t="$today" '$1 < t' | sort -u | tail -1)
[ -z "$last" ] && last=$(date -v-1d +%F 2>/dev/null || date -d yesterday +%F)

echo "# NOTES"
echo "last workday: $last"
echo "## prompts"
prompts | grep "^$last" | sort | cut -c12-
echo "## commits"
git log --all --source --author="$me" --since="$last 00:00" --until="$last 23:59:59" --date=format-local:%H:%M --format='%ad %S %s'
echo "## memories written"
find "$tx/memory" -name '*.md' ! -name MEMORY.md -newermt "$last 00:00" ! -newermt "$last 23:59:59" 2>/dev/null \
  | while read -r f; do echo "$(basename "$f" .md): $(sed -n 's/^description: //p' "$f" | head -1)"; done
echo "## now"
echo "branch: $(git branch --show-current)"
git status --short | head -20
echo "stashes: $(git stash list | wc -l | tr -d ' ')"

echo "# JIRA"
project=$(git branch -a | grep -oE "$JIRA_KEY" | sed 's/-[0-9]*$//' | sort | uniq -c | sort -rn | awk 'NR==1{print $2}')
snap=~/.claude/brief/$project.json
if [ -z "$project" ]; then
  echo "error: no jira project (no ticket keys in git branch -a)"
elif ! now=$(acli jira workitem search --jql "project = $project AND sprint in openSprints()" \
    --fields key,summary,status,assignee --json --paginate 2>&1); then
  echo "error: acli failed: $now"
else
  now=$(jq --arg me "$me" '[.[] | {key, summary: .fields.summary, status: .fields.status.name,
    cat: .fields.status.statusCategory.key, assignee: (.fields.assignee.displayName // "unassigned"),
    you: (.fields.assignee.emailAddress == $me)}]' <<<"$now")
  echo "project: $project, open sprint: $(jq length <<<"$now") tickets"
  if [ -f "$snap" ]; then
    echo "since: $(date -r "$snap" '+%F %H:%M')"
    jq -r --slurpfile old "$snap" '
      ($old[0] | map({(.key): .}) | add // {}) as $o
      | .[] | . as $n | $o[.key] as $p
      | def who: "\(.assignee)\(if .you then " (you)" else "" end)";
        if $p == null then "added: \(.key) [\(.status)] \(who) — \(.summary)"
        elif $p.status != .status and $p.cat != "new"
             and (.cat == "new" or (.status | ascii_downcase) == "in progress")
        then "back: \(.key) \($p.status) → \(.status) \(who) — \(.summary)"
        else empty end' <<<"$now"
  else
    echo "first run: snapshot saved, changes show from the next /brief"
  fi
  mkdir -p "$(dirname "$snap")" && printf %s "$now" > "$snap"
fi

echo "# SENTRY"
q="is:unresolved level:error"
target=$("$skills"/setup/config.sh key sentry "$launch")
case $target in
  none:*) skip="none: no config root (${target#none: })" ;;
  error:*) skip=$target ;;
  '') skip="none: no sentry: key in docs/agents/work.md" ;;
  *) skip= ;;
esac
if [ -n "$skip" ]; then echo "$skip"
elif ! envs=$(sentry project view $target --json 2>&1 | jq -r 'if type == "array" then .[] else . end
    | "projects/\(.organization.slug)/\(.slug)/environments/"' \
    | while read -r ep; do sentry api "$ep" | jq -r '.[].name'; done); then
  echo "error: sentry failed: $envs"
else
  echo "since $last:"
  for e in $(tr '[:upper:]' '[:lower:]' <<<"$envs" | sort -u); do
    variants=$(grep -ix "$e" <<<"$envs" | paste -sd, -)
    if ! s=$(sentry issue list $target --query "$q environment:[$variants] lastSeen:>=$last" --limit 100 --json \
        --fields shortId,count,firstSeen,substatus 2>&1); then
      echo "error: sentry $e failed: $s"; continue
    fi
    jq -r --arg e "$e" --arg last "$last" "
      (.data // .) as \$i
      | [\$i[] | select((.firstSeen | $localdate)[0:10] >= \$last) | .shortId] as \$new
      | ([\$i[] | select(.substatus == \"regressed\") | .shortId] - \$new) as \$reg
      | select(\$i != [])
      | \"\\(\$e): \\(\$i | length) issues, \\(\$i | map(.count | tonumber) | add // 0) events\"
        + (if \$new != [] then \", new: \\(\$new | join(\" \"))\" else \"\" end)
        + (if \$reg != [] then \", regressed: \\(\$reg | join(\" \"))\" else \"\" end)" <<<"$s"
  done
fi

echo "# DEPENDABOT"
gh pr list --author app/dependabot --state open --json number,title,createdAt 2>/dev/null \
  | jq -r --arg last "$last" '"open: \(length), new since \($last): \(map(select(.createdAt[0:10] >= $last)) | length)",
      (.[] | select(.createdAt[0:10] >= $last) | "new: #\(.number) \(.title)")' \
  || echo "error: gh failed"
