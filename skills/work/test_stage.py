#!/usr/bin/env python3
"""Runnable check for stage.sh: python3 test_stage.py (prints ok or fails on an assert)."""
import glob, json, os, subprocess, tempfile, time

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage.sh")
status_dir = tempfile.mkdtemp()
log_dir = tempfile.mkdtemp()
no_repo = tempfile.mkdtemp()


def checkout(branch, configured=False):
    d = tempfile.mkdtemp()
    subprocess.run(["git", "init", "-q", "-b", branch, d], check=True)
    if configured:
        os.makedirs(os.path.join(d, "docs", "agents"))
        open(os.path.join(d, "docs", "agents", "issue-tracker.md"), "w").write("## Tracker operations\n")
    return d


configured = checkout("main", configured=True)


def run(*args, session="s-1", cwd=None):
    env = {k: val for k, val in os.environ.items() if k != "CLAUDE_CODE_SESSION_ID"}
    env["WORK_STATUS_DIR"] = status_dir
    env["WORK_LOG_DIR"] = log_dir
    if session is not None:
        env["CLAUDE_CODE_SESSION_ID"] = session
    p = subprocess.run(["bash", SCRIPT, *args], env=env, capture_output=True, text=True, cwd=cwd or configured)
    return p.returncode, p.stdout


def fields(out):
    return dict(line.split(": ", 1) for line in out.splitlines() if ": " in line)


def flow():
    return [json.loads(line) for f in sorted(glob.glob(os.path.join(log_dir, "*.jsonl"))) for line in open(f)]


assert run("stages") == (0, "shape\nprototype\nimplement\nverify\nship\n")

code, out = run("set", "--stage", "implement")
assert code == 1 and "first set needs" in out, "first set needs a ticket"

code, out = run("set", "--ticket", "o/r#7", "--stage", "shape", "--branch", "feature/7-x")
f = fields(out)
assert code == 0 and f["ticket"] == "o/r#7" and f["stage"] == "shape" and f["index"] == "1" and f["total"] == "5"
assert f["file"] == os.path.join(status_dir, "s-1.md")
assert len(flow()) == 1, "a ticket's first stage appends one flow line"
line = flow()[-1]
assert (line["kind"], line["session"], line["work"], line["stage"], line["text"]) == ("flow", "s-1", "o/r#7", "shape", "stage: shape")

code, out = run("set", "--stage", "verify", "--test-url", "http://localhost:4200", "--next", "the user tests: open /settings")
f = fields(out)
assert f["stage"] == "verify" and f["index"] == "4" and f["branch"] == "feature/7-x", "keeps the branch"
assert f["next"] == "the user tests: open /settings" and f["test-url"] == "http://localhost:4200"
assert fields(run("show")[1])["test-url"] == "http://localhost:4200", "show prints the local test link"
assert len(flow()) == 2, "a stage change appends one flow line"
assert (flow()[-1]["stage"], flow()[-1]["text"]) == ("verify", "stage: shape → verify")
f = fields(run("set", "--next", "the user tests: open /login")[1])
assert f["test-url"] == "http://localhost:4200", "keeps the test url"
run("set", "--stage", "verify", "--branch", "feature/7-y")
assert len(flow()) == 2, "a set that changes no stage appends none"
run("set", "--next", "stuck: the checks need a service that is not running")
assert len(flow()) == 3, "stuck appends one flow line"
assert (flow()[-1]["stage"], flow()[-1]["text"]) == ("verify", "stuck: the checks need a service that is not running")
run("set", "--next", "stuck: the checks need a service that is not running", "--branch", "feature/7-x")
assert len(flow()) == 3, "the same stuck is one event"

code, out = run("set", "--stage", "ship", "--pr-url", "https://github.com/o/r/pull/9", "--test-url", "")
f = fields(out)
assert f["pr-url"] == "https://github.com/o/r/pull/9" and f["ticket"] == "o/r#7"
assert "test-url" not in f and "test-url" not in fields(run("show")[1]), "an empty value takes the link out"

code, out = run("set", "--ticket", "o/r#8", "--stage", "implement")
f = fields(out)
assert f["ticket"] == "o/r#8" and "branch" not in f and "pr-url" not in f and "test-url" not in f, "another ticket starts empty"

logged = len(flow())
assert run("set", "--stage", "deploy")[0] == 1, "unknown stage"
assert run("set", "--bogus")[0] == 2, "usage error"

code, out = run("show")
assert code == 0 and fields(out)["ticket"] == "o/r#8"
assert run("show", session="other")[1].startswith("none: no stage"), "another session has none"
assert run("set", "--ticket", "x", "--stage", "shape", session=None)[1].startswith("none:"), "no session id stores nothing"
assert run("show", session="../x")[1].startswith("none:"), "a bad id stores nothing"
assert len(flow()) == logged, "a set that stores nothing appends none"
f = fields(run("set", "--ticket", "o/r#5", "--stage", "shape", session="n", cwd=no_repo)[1])
assert f["stage"] == "shape" and len(flow()) == logged, "outside a config root the stage is set and no flow line appended"

run("set", "--ticket", "ACM-1", "--stage", "shape", "--branch", "feature/ACM-1", "--ticket-url", "https://t/ACM-1", session="a")
run("set", "--ticket", "ACM-2", "--stage", "shape", "--branch", "feature/ACM-2", session="other-ticket")
f = fields(run("set", "--ticket", "ACM-1", "--stage", "implement", "--next", "build it", "--test-url", "http://localhost:3000", session="b")[1])
assert f["branch"] == "feature/ACM-1" and f["ticket-url"] == "https://t/ACM-1", "a ticket's next session keeps what an earlier one stored"
f = fields(run("show", session="a")[1])
assert f["stage"] == "implement" and f["next"] == "build it", "every session of a ticket shows the ticket's stage"
assert f["test-url"] == "http://localhost:3000", "and its local test link"
assert f["file"] == os.path.join(status_dir, "a.md")
assert fields(run("show", session="other-ticket")[1])["stage"] == "shape", "another ticket keeps its stage"
line = flow()[-1]
assert (line["session"], line["work"], line["text"]) == ("b", "ACM-1", "stage: shape → implement"), "the change is logged once, by the session that set it"
assert len(flow()) == logged + 3

f = fields(run("show", session="c", cwd=checkout("feature/ACM-1"))[1])
assert f.get("ticket") == "ACM-1" and f.get("stage") == "implement", "a session without a record shows its branch's ticket"
assert run("show", session="c", cwd=checkout("feature/ACM-9"))[1].startswith("none: no stage"), "a branch no ticket recorded"
assert not os.path.exists(os.path.join(status_dir, "c.md")), "show stores nothing"
f = fields(run("set", "--stage", "verify", session="c", cwd=checkout("feature/ACM-1"))[1])
assert f.get("ticket") == "ACM-1" and f["ticket-url"] == "https://t/ACM-1", "its first set goes on from its branch's ticket"
assert fields(run("show", session="a")[1])["stage"] == "verify"

not_a_dir = os.path.join(tempfile.mkdtemp(), "file")
open(not_a_dir, "w").close()
env = {**os.environ, "WORK_STATUS_DIR": status_dir, "WORK_LOG_DIR": not_a_dir, "CLAUDE_CODE_SESSION_ID": "s-1"}
p = subprocess.run(["bash", SCRIPT, "set", "--ticket", "o/r#9", "--stage", "shape"], env=env, capture_output=True, text=True, cwd=configured)
assert p.returncode == 0 and fields(p.stdout)["ticket"] == "o/r#9" and "warn: work log: cannot create" in p.stdout, "the stage is set when the work log cannot be written"

old = os.path.join(status_dir, "old.md")
open(old, "w").write("ticket: z\n")
past = time.time() - 31 * 86400
os.utime(old, (past, past))
run("set", "--stage", "verify")
assert not os.path.exists(old), "a file untouched for 30 days goes"

print("ok")
