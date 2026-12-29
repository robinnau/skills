#!/usr/bin/env python3
"""Runnable check for issue-key.sh: python3 test_issue_key.py (prints ok or fails on an assert). gh is faked on PATH; the script runs under /bin/bash."""
import json, os, subprocess, tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "issue-key.sh")
bin_dir = tempfile.mkdtemp()
titles = {"o/r#23": "[SHOP-9] Größe der Bilder prüfen", "o/r#7": "Parent"}
open_issues_by_repo = {"o/c": [
    {"number": 1, "url": "https://github.com/o/c/issues/1", "body": "Jira: https://acme.atlassian.net/browse/ACM-12\n\nOne issue.", "sub_issue_count": 0},
    {"number": 2, "url": "https://github.com/o/c/issues/2", "body": "Jira: https://acme.atlassian.net/browse/ACM-30", "sub_issue_count": 2},
    {"number": 3, "url": "https://github.com/o/c/issues/3", "body": "Jira: https://acme.atlassian.net/browse/ACM-30\nChild.", "sub_issue_count": 0},
    {"number": 4, "url": "https://github.com/o/c/issues/4", "body": "Jira: https://acme.atlassian.net/browse/ACM-30\nChild.", "sub_issue_count": 0},
    {"number": 5, "url": "https://github.com/o/c/issues/5", "body": "Jira: https://acme.atlassian.net/browse/ACM-123", "sub_issue_count": 0},
    {"number": 6, "url": "https://github.com/o/c/issues/6", "body": "See ACM-40.", "sub_issue_count": 0},
    {"number": 7, "url": "https://github.com/o/c/issues/7", "body": "See ACM-40 too.", "sub_issue_count": 0},
]}
with open(os.path.join(bin_dir, "titles.json"), "w") as f:
    json.dump(titles, f)
with open(os.path.join(bin_dir, "issues.json"), "w") as f:
    json.dump(open_issues_by_repo, f)
with open(os.path.join(bin_dir, "gh"), "w") as f:
    f.write(f"""#!/bin/bash
d={bin_dir}
arg() {{ local want=$1; shift; while [ $# -gt 0 ]; do [ "$1" = "$want" ] && {{ echo "$2"; return; }}; shift; done; }}
if [ "$1 $2" = "issue view" ]; then
  t=$(jq -r --arg k "$(arg --repo "$@")#$3" '.[$k] // empty' "$d/titles.json"); [ -n "$t" ] || exit 1; echo "$t"
elif [ "$1 $2" = "issue list" ]; then
  [ "$(arg --state "$@")" = open ] || exit 4
  [ "$(arg --repo "$@")" = o/broken ] && {{ echo "HTTP 401" >&2; exit 1; }}
  jq --arg r "$(arg --repo "$@")" '[(.[$r] // [])[] | {{number, url, body}}]' "$d/issues.json"
elif [ "$1" = api ]; then
  r=$(sed -E 's#^repos/([^/]+/[^/]+)/issues/[0-9]+$#\\1#' <<<"$2"); n=${{2##*/}}
  jq -e --arg r "$r" --argjson n "$n" '(.[$r] // [])[] | select(.number == $n) | {{sub_issues_summary: {{total: .sub_issue_count}}}}' "$d/issues.json" > "$d/api.json" || exit 1
  q=$(arg --jq "$@"); if [ -n "$q" ]; then jq -r "$q" "$d/api.json"; else cat "$d/api.json"; fi
else exit 3; fi
""")
os.chmod(os.path.join(bin_dir, "gh"), 0o755)
env = {**os.environ, "PATH": bin_dir + os.pathsep + os.environ["PATH"]}
repo = os.path.realpath(tempfile.mkdtemp())
subprocess.run(["git", "init", "-q", repo], check=True)
os.makedirs(os.path.join(repo, "docs/agents"))
with open(os.path.join(repo, "docs/agents/issue-tracker.md"), "w") as f:
    f.write("## Tracker operations\n\n### Claim\nhotfix/, bug → bugfix/, chore/, documentation → docs/, else feature/\n")


def run(*args, cwd=repo):
    p = subprocess.run(["/bin/bash", SCRIPT, *args], cwd=cwd, env=env, capture_output=True, text=True)
    return p.returncode, p.stdout


assert run("slug", "[SHOP-9] Größe der Bilder prüfen") == (0, "groesse-der-bilder-pruefen\n")
assert run("slug", "  Größe & Maße: -- Ärger ") == (0, "groesse-masse-aerger\n")
assert run("slug", "[A, B] x") == (0, "x\n")

assert run("issue", "feature/23-groesse-der-bilder-pruefen", "o/r") == (0, "https://github.com/o/r/issues/23\n"), "own repo"
assert run("issue", "bugfix/7-parent", "o/r") == (0, "https://github.com/o/r/issues/7\n"), "any claim prefix"
assert run("issue", "chore/7-parent", "o/r") == (0, "https://github.com/o/r/issues/7\n")
assert run("issue", "docs/7-parent", "o/r") == (0, "https://github.com/o/r/issues/7\n"), "a prefix of this repo's own"
assert run("issue", "release/7-parent", "o/r") == (0, "none: branch release/7-parent names no issue (<prefix>/<n>-<slug> or <prefix>/<KEY>)\n"), "not a prefix of this repo"
code, out = run("issue", "feature/7-parent", "o/r", cwd=bin_dir)
assert code == 1 and out.startswith("error: "), "no config root, no prefixes: an error"
assert run("issue", "feature/23-other-title", "o/r") == (0, "none: no issue for feature/23-other-title (o/r#23 missing or titled otherwise)\n"), "slug differs"
assert run("issue", "feature/9-x", "o/r") == (0, "none: no issue for feature/9-x (o/r#9 missing or titled otherwise)\n"), "missing"

assert run("issue", "feature/ACM-12", "o/c") == (0, "https://github.com/o/c/issues/1\n"), "one issue links the key"
assert run("issue", "hotfix/ACM-12", "o/c") == (0, "https://github.com/o/c/issues/1\n")
assert run("issue", "feature/ACM-30", "o/c") == (0, "https://github.com/o/c/issues/2\n"), "split ticket: the parent"
assert run("issue", "feature/ACM-1", "o/c") == (0, "none: no open issue in o/c links ACM-1\n"), "ACM-12 and ACM-123 are not ACM-1"
assert run("issue", "feature/ACM-40", "o/c") == (0, "none: 2 open issues in o/c link ACM-40, none of them the one parent\n"), "several, no parent"
assert run("issue", "bugfix/ACM-12", "o/empty") == (0, "none: no open issue in o/empty links ACM-12\n")

p = subprocess.run(["/bin/bash", SCRIPT, "issue", "feature/ACM-12", "o/broken"], cwd=repo, env=env, capture_output=True, text=True)
assert (p.returncode, p.stdout) == (1, "error: gh issue list failed for o/broken\n"), f"gh fails: an error, not a wrong none: -> {p.returncode} {p.stdout}"

assert run("issue", "fix/x", "o/r") == (0, "none: branch fix/x names no issue (<prefix>/<n>-<slug> or <prefix>/<KEY>)\n")
assert run("issue", "", "o/r") == (0, "none: branch ? names no issue (<prefix>/<n>-<slug> or <prefix>/<KEY>)\n")
assert run("issue", "feature/7-parent", "o/r", "o/home")[0] == 2, "no <home> any more"
assert run("issue", "feature/1-x")[0] == 2
assert run("nope")[0] == 2
print("ok")
