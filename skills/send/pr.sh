merged_pr() {
  local branch=$1 field=$2 errf prs rc value
  errf=$(mktemp) || { echo "mktemp failed"; return 2; }
  prs=$(gh pr list --head "$branch" --state all --json "state,$field" --jq ".[] | .state + \" \" + .$field" </dev/null 2>"$errf")
  rc=$?
  [ $rc = 0 ] || { head -1 "$errf"; rm -f "$errf"; return 2; }
  rm -f "$errf"
  grep -q '^OPEN ' <<<"$prs" && { echo "a PR of $branch is open"; return 1; }
  value=$(awk '$1 == "MERGED" {print $2; exit}' <<<"$prs")
  [ -n "$value" ] || { echo "no PR of $branch is merged (found: $(awk 'NF {print $1}' <<<"$prs" | tr '\n' ' ' | sed 's/ *$//'))"; return 1; }
  echo "$value"
}
