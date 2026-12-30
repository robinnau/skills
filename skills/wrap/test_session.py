#!/usr/bin/env python3
"""Runnable check for session.sh: python3 test_session.py (prints ok or fails on an assert). Sources it in /bin/bash (3.2 on macOS)."""
import json, os, subprocess, tempfile

HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session.sh")
home = tempfile.mkdtemp()


def call(*words):
    p = subprocess.run(["/bin/bash", "-c", '. "$0" && "$@"', HELPER, *words], capture_output=True, text=True,
                       env={**os.environ, "HOME": home})
    return p.returncode, p.stdout


repo = os.path.join(home, "r")
os.makedirs(repo)
subprocess.run(["git", "init", "-q", repo], check=True)
subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x"], check=True)
head = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True).stdout

assert call("session_field", "s1", ".cwd") == (1, ""), "no record yet"
assert call("session_is_wrapped", "s1")[0] == 1, "not wrapped yet"

assert call("session_start", "s1", repo, "git@github.com:o/r.git")[0] == 0
code, out = call("session_field", "s1", ".cwd")
assert (code, out) == (0, repo + "\n"), out
assert call("session_field", "s1", ".remote")[1] == "git@github.com:o/r.git\n"
assert call("session_field", "s1", ".head")[1] == head, "HEAD at the start"
assert call("session_field", "s1", ".issue") == (0, ""), "a missing field: empty"
started = call("session_field", "s1", ".start")[1]

call("session_start", "s1", os.path.join(home, "other"), "x")
assert call("session_field", "s1", ".cwd")[1] == repo + "\n", "the first start wins"
assert call("session_field", "s1", ".start")[1] == started
with open(call("session_record", "s1")[1].strip()) as f:
    assert set(json.load(f)) == {"start", "head", "cwd", "remote"}

assert call("session_mark_wrapped", "s1")[0] == 0
assert call("session_is_wrapped", "s1")[0] == 0
assert call("session_is_wrapped", "s2")[0] == 1, "per session"
assert call("session_cache")[1].strip() == call("session_record", "s1")[1].strip().rsplit("/", 1)[0]

assert call("transcript_dir", "/Users/me/repos/a.b/web") == (0, f"{home}/.claude/projects/-Users-me-repos-a-b-web\n")

print("ok")
