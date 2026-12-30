#!/usr/bin/env python3
"""Runnable check for hook.sh start: python3 test_hook.py (prints ok or fails on an assert)."""
import json, os, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "hook.sh")
STAGE = os.path.join(HERE, "..", "work", "stage.sh")
home = tempfile.mkdtemp()
status_dir = tempfile.mkdtemp()
env = {**os.environ, "HOME": home, "WORK_STATUS_DIR": status_dir, "WORK_LOG_DIR": tempfile.mkdtemp()}
env.pop("WRAP_RUNNING", None)
env.pop("CLAUDE_CODE_SESSION_ID", None)


def checkout(branch, configured=True):
    d = tempfile.mkdtemp()
    subprocess.run(["git", "init", "-q", "-b", branch, d], check=True)
    if configured:
        os.makedirs(os.path.join(d, "docs", "agents"))
        open(os.path.join(d, "docs", "agents", "issue-tracker.md"), "w").write("## Tracker operations\n")
    return d


def start(session, cwd):
    p = subprocess.run(["bash", HOOK, "start"], input=json.dumps({"session_id": session, "cwd": cwd}),
                       env=env, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout


def stage(session, cwd, *args):
    subprocess.run(["bash", STAGE, "set", *args], env={**env, "CLAUDE_CODE_SESSION_ID": session}, cwd=cwd,
                   capture_output=True, check=True)


ASK = "stage.sh set --ticket <slug> --stage implement"

repo = checkout("feature/ACM-1")
assert ASK in start("s-1", repo), "no stage recorded: the session is told how to record work without a ticket"

stage("s-1", repo, "--ticket", "fix-login-redirect", "--stage", "implement")
assert ASK not in start("s-1", repo), "a session with a stage is not asked"

stage("s-2", repo, "--ticket", "ACM-1", "--stage", "shape", "--branch", "feature/ACM-1")
assert ASK not in start("s-3", repo), "a session on a ticket's branch is not asked"

assert start("s-4", checkout("main", configured=False)) == "", "silent without a config root"

print("ok")
