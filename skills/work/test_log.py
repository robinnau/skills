#!/usr/bin/env python3
"""Runnable check for log.sh: python3 test_log.py (prints ok or fails on an assert)."""
import json, os, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "log.sh")
STAGE = os.path.join(HERE, "stage.sh")
log_dir = tempfile.mkdtemp()
status_dir = tempfile.mkdtemp()
no_repo = tempfile.mkdtemp()
clock = tempfile.mkdtemp()


def at(now):
    path = os.path.join(clock, "date")
    open(path, "w").write("#!/bin/sh\necho %s\n" % now)
    os.chmod(path, 0o755)


def env_for(session):
    env = {k: val for k, val in os.environ.items() if k != "CLAUDE_CODE_SESSION_ID"}
    env.update(WORK_LOG_DIR=log_dir, WORK_STATUS_DIR=status_dir)
    if session is not None:
        env["CLAUDE_CODE_SESSION_ID"] = session
    return env


def run(*args, session="s-1", cwd=None, log=None):
    env = env_for(session)
    env["PATH"] = clock + os.pathsep + env["PATH"]
    if log:
        env["WORK_LOG_DIR"] = log
    p = subprocess.run(["bash", SCRIPT, *args], env=env, capture_output=True, text=True, cwd=cwd or no_repo)
    return p.returncode, p.stdout


def checkout(origin=None, configured=True):
    d = tempfile.mkdtemp()
    subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
    if origin:
        subprocess.run(["git", "-C", d, "remote", "add", "origin", origin], check=True)
    if configured:
        os.makedirs(os.path.join(d, "docs", "agents"))
        open(os.path.join(d, "docs", "agents", "issue-tracker.md"), "w").write("## Tracker operations\n")
    return d


def stage(session, cwd, *args):
    env = {**env_for(session), "WORK_LOG_DIR": tempfile.mkdtemp()}
    subprocess.run(["bash", STAGE, "set", *args], env=env, cwd=cwd, capture_output=True, check=True)


def lines(month):
    path = os.path.join(log_dir, month + ".jsonl")
    return [json.loads(line) for line in open(path)] if os.path.exists(path) else []


shop = checkout("https://github.com/acme/shop.git")
stage("s-1", shop, "--ticket", "ACM-1", "--stage", "implement")

at("2027-01-15T10:00:00Z")
code, out = run("add", "--kind", "steer", "--text", "Told the agent to run the checks before the review.", cwd=shop)
assert code == 0, out
assert lines("2027-01")[-1] == {
    "time": "2027-01-15T10:00:00Z", "session": "s-1", "repo": "acme/shop", "kind": "steer",
    "work": "ACM-1", "stage": "implement", "text": "Told the agent to run the checks before the review.",
}, "a line is appended with every field"

code, out = run("add", "--kind", "decision", "--text", "Where the log is stored.", "--option", "local files",
                "--option", "the repo", "--pick", "local files", "--recommended", "yes",
                "--tipped", "Customer work stays off GitHub.", cwd=shop)
assert code == 0, out
assert lines("2027-01")[-1] == {
    "time": "2027-01-15T10:00:00Z", "session": "s-1", "repo": "acme/shop", "kind": "decision",
    "work": "ACM-1", "stage": "implement", "text": "Where the log is stored.",
    "options": ["local files", "the repo"], "pick": "local files", "recommended": True,
    "tipped": "Customer work stays off GitHub.",
}, "a decision also holds its options, the pick, recommended or not, and what tipped it"

run("add", "--kind", "decision", "--text", "Which test runner.", "--option", "pytest", "--option", "plain asserts",
    "--pick", "plain asserts", "--recommended", "no", cwd=shop)
last = lines("2027-01")[-1]
assert last["recommended"] is False and last["tipped"] == "", "not recommended, and nothing named that tipped it"

written = len(lines("2027-01"))
code, out = run("add", "--kind", "note", "--text", "x", cwd=shop)
assert code == 1 and "unknown kind note" in out, "a bad kind is refused"
code, out = run("add", "--kind", "steer", cwd=shop)
assert code == 1 and "needs --kind and --text" in out, "an item needs its text"
code, out = run("add", "--kind", "decision", "--text", "x", "--option", "a", "--recommended", "yes", cwd=shop)
assert code == 1 and "decision needs" in out, "a decision needs its pick"
code, out = run("add", "--kind", "decision", "--text", "x", "--option", "a", "--pick", "a", "--recommended", "maybe", cwd=shop)
assert code == 1 and "decision needs" in out, "recommended is yes or no"
code, out = run("add", "--kind", "steer", "--text", "x", "--pick", "a", cwd=shop)
assert code == 1 and "belong to a decision" in out, "only a decision takes a pick"
assert run("add", "--bogus")[0] == 2, "usage error"
assert len(lines("2027-01")) == written, "a refused item appends nothing"

assert run("add", "--kind", "steer", "--text", "x", session=None, cwd=shop)[1].startswith("none:"), "no session id stores nothing"
assert run("add", "--kind", "steer", "--text", "x", session="../x", cwd=shop)[1].startswith("none:"), "a bad id stores nothing"
assert len(lines("2027-01")) == written

stage("s-2", shop, "--ticket", "fix-login-redirect", "--stage", "verify")
run("add", "--kind", "steer", "--text", "Asked for shorter reports.", "--session", "s-2", session="wrapper", cwd=shop)
last = lines("2027-01")[-1]
assert (last["session"], last["work"], last["stage"]) == ("s-2", "fix-login-redirect", "verify"), "--session names the session the item is about"
run("add", "--kind", "steer", "--text", "x", "--session", "s-9", cwd=shop)
last = lines("2027-01")[-1]
assert (last["session"], last["work"], last["stage"]) == ("s-9", "", ""), "a session without a stage record"

run("add", "--kind", "steer", "--text", "x", "--stage", "shape", cwd=shop)
assert lines("2027-01")[-1]["stage"] == "shape", "--stage names the stage the item happened in"
written = len(lines("2027-01"))
code, out = run("add", "--kind", "steer", "--text", "x", "--stage", "deploy", cwd=shop)
assert code == 1 and "unknown stage deploy" in out and len(lines("2027-01")) == written

stage("s-3", shop, "--ticket", "https://github.com/acme/shop/issues/7", "--stage", "shape")
run("add", "--kind", "steer", "--text", "x", session="s-3", cwd=shop)
assert lines("2027-01")[-1]["work"] == "#7", "an issue URL is logged as its number"
stage("s-4", shop, "--ticket", "https://acme.example.net/browse/ACM-12", "--stage", "shape")
run("add", "--kind", "steer", "--text", "x", session="s-4", cwd=shop)
assert lines("2027-01")[-1]["work"] == "ACM-12", "a ticket URL is logged as its key"
stage("s-5", shop, "--ticket", "ACM-5", "--stage", "verify", "--next", "stuck: a\nstage: ship")
run("add", "--kind", "steer", "--text", "x", session="s-5", cwd=shop)
assert lines("2027-01")[-1]["stage"] == "verify", "the stage is the record's stage line"

run("add", "--kind", "steer", "--text", "x", cwd=checkout("git@gitlab.example.com:team/tool.git"))
assert lines("2027-01")[-1]["repo"] == "tool", "an origin outside GitHub gives the repo's name"
run("add", "--kind", "steer", "--text", "x", cwd=checkout())
assert lines("2027-01")[-1]["repo"] == "", "no origin"

written = len(lines("2027-01"))
assert run("add", "--kind", "steer", "--text", "x")[1].startswith("none:"), "outside a repo nothing is stored"
code, out = run("add", "--kind", "steer", "--text", "x", cwd=checkout("https://github.com/acme/notes.git", configured=False))
assert code == 0 and out.startswith("none:"), "a repo without a config root stores nothing"
assert len(lines("2027-01")) == written


def path(name):
    return os.path.join(log_dir, name)


for name in ("2026-09.jsonl", "2026-10.jsonl", "notes.txt"):
    open(path(name), "w").write("{}\n")
run("add", "--kind", "flow", "--text", "stage: implement → verify", cwd=shop)
assert not os.path.exists(path("2026-09.jsonl")), "a file older than 3 months goes"
assert os.path.exists(path("2026-10.jsonl")) and os.path.exists(path("notes.txt")), "the last 3 months and other files stay"

at("2027-02-01T00:00:00Z")
run("add", "--kind", "flow", "--text", "stage: verify → ship", cwd=shop)
assert not os.path.exists(path("2026-10.jsonl")) and os.path.exists(path("2027-01.jsonl"))
assert lines("2027-02")[-1]["text"] == "stage: verify → ship", "a line goes into the file of its month"

code, out = run("show")
assert code == 0 and out == open(path("2027-01.jsonl")).read() + open(path("2027-02.jsonl")).read(), "show prints every line, oldest first"
assert run("show", log=tempfile.mkdtemp())[1].startswith("none:"), "no log yet"
code, out = run("show", "--session", "s-2")
assert [json.loads(line)["text"] for line in out.splitlines()] == ["Asked for shorter reports."], "show --session prints one session's lines"
assert run("show", "--session", "nobody")[1].startswith("none:"), "a session without lines"
assert run("show", "extra")[0] == 2

print("ok")
