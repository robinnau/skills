#!/usr/bin/env python3
"""Runnable check for patterns.sh: python3 test_patterns.py (prints ok or fails on an assert). Sources it in /bin/bash (3.2 on macOS)."""
import os, subprocess, tempfile

HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patterns.sh")


def call(*words):
    p = subprocess.run(["/bin/bash", "-c", '. "$0" && "$@"', HELPER, *words], capture_output=True, text=True)
    return p.returncode, p.stdout


for url in ["https://github.com/o/r", "https://github.com/o/r.git", "https://github.com/o/r/", "https://github.com/o/r.git/",
            "git@github.com:o/r.git", "git@github.com:o/r", "ssh://git@github.com/o/r.git", "ssh://git@github.com/o/r/"]:
    assert call("github_repo", url) == (0, "o/r\n"), f"github_repo {url}"
for url in ["https://gitlab.com/o/r.git", "git@bitbucket.org:o/r.git", "https://dev.azure.com/o/p/_git/r",
            "https://github.com/o", "https://github.com/o/r/extra", "/tmp/r.git", ""]:
    assert call("github_repo", url) == (1, ""), f"github_repo not GitHub: {url}"

for url, name in [("https://github.com/o/R.git", "R"), ("git@github.com:o/R", "R"), ("ssh://git@github.com/o/R/", "R"),
                  ("https://dev.azure.com/o/p/_git/r", "r"), ("git@gitlab.com:g/sub/r.git", "r"), ("/tmp/r.git", "r"),
                  ("host:r.git", "r"), ("", "")]:
    assert call("repo_name", url) == (0, name + ("\n" if name else "")), f"repo_name {url}"

REPO_PREFIXES = "hotfix bugfix feature chore"
for branch, key in [("feature/ACM-3207", "ACM-3207"), ("hotfix/AB2-1", "AB2-1"), ("bugfix/12-fix-login", "12-fix-login"),
                    ("chore/7-x", "7-x")]:
    assert call("ticket_key", branch, REPO_PREFIXES) == (0, key + "\n"), f"ticket_key {branch}"
for branch in ["main", "fix/ACM-1", "feature/acm-1", "feature/ACM-1/x", "feature/12-Fix", "feature/12", "feature/",
               "ACM-1", "x/feature/ACM-1", "feature/A-1", "docs/7-x"]:
    assert call("ticket_key", branch, REPO_PREFIXES) == (1, ""), f"ticket_key not a ticket branch: {branch}"
assert call("ticket_key", "docs/7-x", "docs\nfeature\n") == (0, "7-x\n"), "the repo's list, newline-separated"
assert call("ticket_key", "chore/7-x", "docs feature") == (1, ""), "a prefix outside the repo's list"
assert call("ticket_key", "feature/7-x") == (1, ""), "no list, no ticket branch"

for key in ["ACM-3207", "12-fix-login"]:
    assert call("is_ticket_key", key)[0] == 0, key
for key in ["acm-1", "12", "12-Fix", "ACM-1x", "x ACM-1", ""]:
    assert call("is_ticket_key", key)[0] == 1, key

assert call("eval", 'echo "${TICKET_PREFIXES-unset}"') == (0, "unset\n"), "no plugin-wide prefix list"
p = subprocess.run(["/bin/bash", "-c", '. "$0" && echo "x/feature/ACM-12-foo" | grep -oE "$JIRA_KEY"', HELPER],
                   capture_output=True, text=True)
assert p.stdout == "ACM-12\n", p.stdout

with tempfile.TemporaryDirectory() as tmp:
    tmp = os.path.realpath(tmp)
    git = lambda *a: subprocess.run(["git", *a], check=True, capture_output=True)
    main, wt, bare, bare_wt, plain = (os.path.join(tmp, n) for n in ["main", "wt", "bare.git", "bare-wt", "plain"])
    git("init", "-q", "-b", "main", main)
    git("-C", main, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "c")
    git("-C", main, "worktree", "add", "-q", "-b", "w", wt)
    git("clone", "-q", "--bare", main, bare)
    git("-C", bare, "worktree", "add", "-q", bare_wt, "main")
    os.mkdir(plain)
    assert call("main_checkout", main) == (0, main + "\n"), "main_checkout of the main checkout"
    assert call("main_checkout", wt) == (0, main + "\n"), "main_checkout of a worktree"
    assert call("main_checkout", bare_wt) == (0, bare + "\n"), "main_checkout of a bare repo's worktree is the bare repo"
    assert call("main_checkout", plain) == (0, ""), "main_checkout outside git is empty"

print("ok")
