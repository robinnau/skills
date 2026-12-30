#!/usr/bin/env python3
"""Runnable check for gather.sh's transcript: python3 test_gather.py (prints ok or fails on an assert)."""
import json, os, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "gather.sh")
home = tempfile.mkdtemp()
env = {**os.environ, "HOME": home, "TZ": "UTC"}
env.pop("CLAUDE_CODE_SESSION_ID", None)

repo = tempfile.mkdtemp()
subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
os.makedirs(os.path.join(repo, "docs", "agents"))
open(os.path.join(repo, "docs", "agents", "issue-tracker.md"), "w").write("## Tracker operations\n")

QUESTIONS = [
    {"question": "Where does the log live?", "header": "Store", "multiSelect": False,
     "options": [{"label": "Local files (Recommended)", "description": "x"}, {"label": "The repo", "description": "y"}]},
    {"question": "Which\nkinds?", "header": "Kinds", "multiSelect": False,
     "options": [{"label": "Three", "description": "x"}, {"label": "One", "description": "y"}]},
]


def entry(kind, minute, content, **more):
    return {"type": kind, "timestamp": "2026-12-30T10:%02d:00.000Z" % minute, "cwd": repo, "gitBranch": "main",
            "message": {"content": content}, **more}


transcript = [
    entry("user", 0, "Build the log."),
    entry("assistant", 1, [{"type": "text", "text": "Two questions first."},
                           {"type": "tool_use", "id": "t1", "name": "AskUserQuestion", "input": {"questions": QUESTIONS}}]),
    entry("user", 2, [{"type": "tool_result", "tool_use_id": "t1", "content": "Your questions have been answered"}],
          toolUseResult={"questions": QUESTIONS, "answers": {"Where does the log live?": "The repo"}}),
    entry("user", 3, [{"type": "tool_result", "tool_use_id": "t2", "content": "ok"}],
          toolUseResult={"stdout": "ok", "stderr": ""}),
]
project = os.path.join(home, ".claude", "projects", "p")
os.makedirs(project)
with open(os.path.join(project, "s-1.jsonl"), "w") as f:
    f.write("".join(json.dumps(e) + "\n" for e in transcript))

p = subprocess.run(["bash", SCRIPT, "s-1"], env=env, capture_output=True, text=True, cwd=repo)
assert p.returncode == 0, p.stdout + p.stderr
said = p.stdout.split("# TRANSCRIPT\n")[1].split("# STATE\n")[0].splitlines()
assert said == [
    "10:00 user: Build the log.",
    "10:01 claude: Two questions first.",
    "10:02 asked: Where does the log live? [Local files (Recommended) | The repo] → The repo",
    "10:02 asked: Which kinds? [Three | One] → no answer",
], "a question card is printed with its options and the user's answer"

print("ok")
