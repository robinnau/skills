#!/usr/bin/env python3
"""Runnable check for issues.sh: python3 test_issues.py (prints ok or fails on an assert). gh is faked on PATH; the script runs under /bin/bash."""
import json, os, subprocess, tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "issues.sh")
bin_dir = tempfile.mkdtemp()
data = {
    "search": [
        {"number": 1, "title": "Review me", "url": "https://github.com/o/a/issues/1",
         "repository": {"nameWithOwner": "o/a"}, "labels": [{"name": "Acme"}]},
        {"number": 2, "title": "Parent done", "url": "https://github.com/o/b/issues/2",
         "repository": {"nameWithOwner": "o/b"}, "labels": []},
        {"number": 3, "title": "Plain\\work\nnext", "url": "https://github.com/o/a/issues/3",
         "repository": {"nameWithOwner": "o/a"}, "labels": [{"name": "Acme"}, {"name": "bug"}]},
        {"number": 4, "title": "Parent open", "url": "https://github.com/o/b/issues/4",
         "repository": {"nameWithOwner": "o/b"}, "labels": []},
    ],
    "prs": {"https://github.com/o/a/issues/1": 1},
    "subs": {"o/b#2": {"total": 2, "completed": 2}, "o/b#4": {"total": 2, "completed": 1}},
}
data_file = os.path.join(bin_dir, "data.json")
log = os.path.join(bin_dir, "calls")
with open(os.path.join(bin_dir, "gh"), "w") as f:
    f.write(f"""#!/bin/bash
d={data_file}
echo "$*" >> {log}
arg() {{ local want=$1; shift; while [ $# -gt 0 ]; do [ "$1" = "$want" ] && {{ echo "$2"; return; }}; shift; done; }}
q=$(arg --jq "$@")
out() {{ if [ -n "$q" ]; then jq -r "$q"; else cat; fi; }}
if [ "$1 $2" = "search issues" ]; then
  [ "$(arg --assignee "$@")" = @me ] && [ "$(arg --state "$@")" = open ] || exit 4
  [ -f {bin_dir}/fail ] && {{ echo "HTTP 401: Bad credentials" >&2; exit 1; }}
  jq '.search' "$d" | out
elif [ "$1 $2" = "issue view" ]; then
  [ "$3" = https://github.com/o/a/issues/3 ] && [ -f {bin_dir}/fail-view ] && {{ echo "HTTP 502" >&2; exit 1; }}
  jq --arg u "$3" '{{closedByPullRequestsReferences: [range(.prs[$u] // 0) | {{number: .}}]}}' "$d" | out
elif [ "$1" = api ]; then
  k=$(sed -E 's#^repos/([^/]+/[^/]+)/issues/([0-9]+)$#\\1\\#\\2#' <<<"$2")
  jq --arg k "$k" '{{sub_issues_summary: (.subs[$k] // {{total: 0, completed: 0}})}}' "$d" | out
else exit 3; fi
""")
os.chmod(os.path.join(bin_dir, "gh"), 0o755)
with open(data_file, "w") as f:
    json.dump(data, f)
env = {**os.environ, "PATH": bin_dir + os.pathsep + os.environ["PATH"]}


def run(*args):
    p = subprocess.run(["/bin/bash", SCRIPT, *args], env=env, capture_output=True, text=True)
    return p.returncode, p.stdout


def test_in_work_then_in_review_then_finished_parents_with_labels():
    code, out = run()
    assert code == 0, (code, out)
    assert out == (
        "in work: https://github.com/o/b/issues/2 Parent done\n"
        "in work: https://github.com/o/a/issues/3 Plain\\work next [Acme, bug]\n"
        "in work: https://github.com/o/b/issues/4 Parent open\n"
        "in review: https://github.com/o/a/issues/1 Review me [Acme]\n"
        "close: https://github.com/o/b/issues/2 Parent done\n"
    ), out


def test_failed_lookup_gives_an_error_line_and_the_rest_still_listed():
    open(os.path.join(bin_dir, "fail-view"), "w").close()
    code, out = run()
    assert code == 0 and "error: gh issue view https://github.com/o/a/issues/3 failed: HTTP 502\n" in out and "Plain" not in out, out
    assert "in review: https://github.com/o/a/issues/1" in out, out
    os.remove(os.path.join(bin_dir, "fail-view"))


def test_search_limit_reached_is_said_after_the_list():
    with open(data_file, "w") as f:
        json.dump({**data, "search": [{**data["search"][2], "url": f"https://github.com/o/a/issues/{i}"} for i in range(100)]}, f)
    code, out = run()
    assert code == 0 and out.endswith("error: 100 or more open issues; only the first 100 are listed\n"), out[-200:]


def test_nothing_assigned_prints_nothing():
    with open(data_file, "w") as f:
        json.dump({**data, "search": []}, f)
    assert run() == (0, ""), run()


def test_failed_search_gives_one_error_line_naming_gh():
    open(os.path.join(bin_dir, "fail"), "w").close()
    assert run() == (1, "error: gh search issues failed: HTTP 401: Bad credentials\n"), run()


test_in_work_then_in_review_then_finished_parents_with_labels()
test_failed_lookup_gives_an_error_line_and_the_rest_still_listed()
test_search_limit_reached_is_said_after_the_list()
test_nothing_assigned_prints_nothing()
test_failed_search_gives_one_error_line_naming_gh()
assert run("x")[0] == 2
print("ok")
