#!/usr/bin/env python3
"""Runnable check for pr.sh: python3 test_pr.py (prints ok or fails on an assert). Sources it in /bin/bash (3.2 on macOS); gh faked on PATH."""
import json, os, subprocess, tempfile

HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pr.sh")
bin_dir = tempfile.mkdtemp()
prs_newest_first_by_branch = {
    "merged": [{"state": "MERGED", "headRefOid": "abc", "url": "https://github.com/o/r/pull/1"}],
    "remerged": [{"state": "MERGED", "headRefOid": "new", "url": "u2"}, {"state": "MERGED", "headRefOid": "old", "url": "u1"}],
    "reopened": [{"state": "OPEN", "headRefOid": "b", "url": "u4"}, {"state": "MERGED", "headRefOid": "a", "url": "u3"}],
    "closed": [{"state": "CLOSED", "headRefOid": "c", "url": "u5"}, {"state": "CLOSED", "headRefOid": "d", "url": "u6"}],
}
with open(os.path.join(bin_dir, "prs.json"), "w") as f:
    json.dump(prs_newest_first_by_branch, f)
with open(os.path.join(bin_dir, "gh"), "w") as f:
    f.write(f"""#!/bin/bash
arg() {{ local want=$1; shift; while [ $# -gt 0 ]; do [ "$1" = "$want" ] && {{ echo "$2"; return; }}; shift; done; }}
[ "$1 $2" = "pr list" ] && [ "$(arg --state "$@")" = all ] || exit 3
b=$(arg --head "$@"); [ "$b" = denied ] && {{ printf 'HTTP 401: Bad credentials\\nmore\\n' >&2; exit 1; }}
jq -c --arg b "$b" '.[$b] // []' {bin_dir}/prs.json | jq -r "$(arg --jq "$@")"
""")
os.chmod(os.path.join(bin_dir, "gh"), 0o755)


def call(*words):
    p = subprocess.run(["/bin/bash", "-c", '. "$0" && "$@"', HELPER, *words], capture_output=True, text=True,
                       env={**os.environ, "PATH": bin_dir + os.pathsep + os.environ["PATH"]})
    return p.returncode, p.stdout


assert call("merged_pr", "merged", "headRefOid") == (0, "abc\n")
assert call("merged_pr", "merged", "url") == (0, "https://github.com/o/r/pull/1\n"), "the field is a parameter"
assert call("merged_pr", "remerged", "headRefOid") == (0, "new\n"), "the newest merged PR"
assert call("merged_pr", "reopened", "url") == (1, "a PR of reopened is open\n")
assert call("merged_pr", "closed", "url") == (1, "no PR of closed is merged (found: CLOSED CLOSED)\n")
assert call("merged_pr", "none", "url") == (1, "no PR of none is merged (found: )\n")
assert call("merged_pr", "denied", "url") == (2, "HTTP 401: Bad credentials\n"), "the first stderr line"
print("ok")
