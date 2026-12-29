#!/usr/bin/env python3
"""Runnable check for merged.sh: python3 test_merged.py (prints ok or fails on an assert).
Registered repos with ticket branches and worktrees in temp dirs; gh faked on PATH; the script runs under /bin/bash."""
import json, os, subprocess, tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "merged.sh")
tmp = os.path.realpath(tempfile.mkdtemp())
bin_dir = os.path.join(tmp, "bin")
os.makedirs(bin_dir)
registry = os.path.join(tmp, "repos")
prs_newest_first_by_repo_dir_and_branch = {
    "a feature/ACM-1": [{"state": "MERGED", "url": "https://github.com/o/a/pull/1"}],
    "a bugfix/23-open": [{"state": "OPEN", "url": "https://github.com/o/a/pull/2"}],
    "a chore/24-reopened": [{"state": "OPEN", "url": "https://github.com/o/a/pull/4"},
                            {"state": "MERGED", "url": "https://github.com/o/a/pull/3"}],
    "a hotfix/25-closed": [{"state": "CLOSED", "url": "https://github.com/o/a/pull/5"}],
    "a claude/foo": [{"state": "MERGED", "url": "https://github.com/o/a/pull/6"}],
    "a feature/not-a-key": [{"state": "MERGED", "url": "https://github.com/o/a/pull/7"}],
    "a docs/26-not-a-prefix-here": [{"state": "MERGED", "url": "https://github.com/o/a/pull/8"}],
    "b feature/12-gone-worktree": [{"state": "MERGED", "url": "https://github.com/o/b/pull/12"}],
    "b docs/13-readme": [{"state": "MERGED", "url": "https://github.com/o/b/pull/13"}],
    "c feature/14-x": [{"state": "MERGED", "url": "https://github.com/o/c/pull/14"}],
}
with open(os.path.join(bin_dir, "prs.json"), "w") as f:
    json.dump(prs_newest_first_by_repo_dir_and_branch, f)
log = os.path.join(bin_dir, "calls")
with open(os.path.join(bin_dir, "gh"), "w") as f:
    f.write(f"""#!/bin/bash
echo "$(basename "$PWD") $*" >> {log}
arg() {{ local want=$1; shift; while [ $# -gt 0 ]; do [ "$1" = "$want" ] && {{ echo "$2"; return; }}; shift; done; }}
[ "$1 $2" = "pr list" ] && [ "$(arg --state "$@")" = all ] || exit 3
b=$(arg --head "$@"); [ "$b" = hotfix/ACM-9 ] && {{ echo "HTTP 401: Bad credentials" >&2; exit 1; }}
prs=$(jq -c --arg k "$(basename "$(git rev-parse --show-toplevel)") $b" '.[$k] // []' {bin_dir}/prs.json)
q=$(arg --jq "$@"); if [ -n "$q" ]; then jq -r "$q" <<<"$prs"; else echo "$prs"; fi
""")
os.chmod(os.path.join(bin_dir, "gh"), 0o755)
env = {**os.environ, "PATH": bin_dir + os.pathsep + os.environ["PATH"], "WORK_REPOS_FILE": registry,
       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


def git(cwd, *args):
    subprocess.run(["git", "-C", cwd, *args], env=env, check=True, capture_output=True)


def repo(name, config_sub, branches, claim):
    d = os.path.join(tmp, name)
    os.makedirs(os.path.join(d, config_sub, "docs/agents"))
    with open(os.path.join(d, config_sub, "docs/agents/issue-tracker.md"), "w") as f:
        f.write("## Tracker operations\n\n### Claim\n" + claim + "\n")
    git(d, "init", "-q", "-b", "main")
    git(d, "add", ".")
    git(d, "commit", "-q", "-m", "init")
    for b in branches:
        git(d, "branch", b)
    return os.path.join(d, config_sub).rstrip("/")


a = repo("a", "", ["feature/ACM-1", "bugfix/23-open", "chore/24-reopened", "hotfix/25-closed", "feature/ACM-2",
                   "claude/foo", "feature/not-a-key", "hotfix/ACM-9", "docs/26-not-a-prefix-here"],
         "hotfix/, bugfix/, chore/, else feature/")
git(a, "worktree", "add", "-q", os.path.join(a, ".claude/worktrees/ACM-1"), "feature/ACM-1")
b = repo("b", "src/web", ["feature/12-gone-worktree", "docs/13-readme"], "documentation → docs/, else feature/")
c = repo("c", "", ["feature/14-x"], "assign to me")
c_tracker = os.path.join(c, "docs/agents/issue-tracker.md")


def run(*args):
    p = subprocess.run(["/bin/bash", SCRIPT, *args], cwd=tmp, env=env, capture_output=True, text=True)
    return p.returncode, p.stdout


def test_no_registry_says_so():
    assert run() == (0, "none: no registered repos (~/.claude/work/repos); /setup in a repo adds it\n"), run()


def test_each_repo_looked_at_once_and_gone_path_reported():
    with open(registry, "w") as f:
        f.write("\n".join([a, os.path.join(tmp, "gone"), b, c, os.path.join(a, ".claude/worktrees/ACM-1")]) + "\n")
    open(log, "w").close()
    code, out = run()
    assert code == 0, (code, out)
    assert out == (
        f"missing: {os.path.join(tmp, 'gone')}\n"
        f"error: ### Claim in {c_tracker} names no branch prefix (<word>/)\n"
        f"merged: ACM-1 feature/ACM-1 https://github.com/o/a/pull/1 {a}\n"
        "error: gh pr list --head hotfix/ACM-9 failed in " + a + ": HTTP 401: Bad credentials\n"
        f"merged: 13-readme docs/13-readme https://github.com/o/b/pull/13 {os.path.join(tmp, 'b')}\n"
        f"merged: 12-gone-worktree feature/12-gone-worktree https://github.com/o/b/pull/12 {os.path.join(tmp, 'b')}\n"
    ), out
    assert_only_ticket_branches_asked_once_in_main_checkout(open(log).read())


def assert_only_ticket_branches_asked_once_in_main_checkout(calls):
    assert "claude/foo" not in calls and "not-a-key" not in calls and "not-a-prefix-here" not in calls, calls
    assert not any(line.startswith("c ") for line in calls.splitlines()), calls
    assert calls.count("--head feature/ACM-1 ") == 1, calls
    assert all(line.startswith(("a ", "b ")) for line in calls.splitlines()), calls


def test_nothing_merged_and_left_behind_prints_nothing():
    with open(registry, "w") as f:
        f.write(b + "\n")
    git(os.path.join(tmp, "b"), "branch", "-D", "feature/12-gone-worktree", "docs/13-readme")
    assert run() == (0, ""), run()


test_no_registry_says_so()
test_each_repo_looked_at_once_and_gone_path_reported()
test_nothing_merged_and_left_behind_prints_nothing()
assert run("x")[0] == 2
print("ok")
