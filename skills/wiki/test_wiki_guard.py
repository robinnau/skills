#!/usr/bin/env python3
"""Runnable check for wiki-guard.py: python3 test_wiki_guard.py (prints ok or fails on an assert)."""
import json, os, subprocess, sys, tempfile

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wiki-guard.py")
tmp = os.path.realpath(tempfile.mkdtemp())
env = dict(os.environ)


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def repo(name, work):
    d = os.path.join(tmp, name)
    os.makedirs(d)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=d, check=True)
    subprocess.run(["git", "remote", "add", "origin", "git@github.com:o/R.git"], cwd=d, check=True)
    put(os.path.join(d, "docs/agents/issue-tracker.md"), "# tracker\n")
    if work is not None:
        put(os.path.join(d, "docs/agents/work.md"), work)
    return d


def write(base, rel, content):
    call = {"tool_name": "Write", "tool_input": {"file_path": os.path.join(base, rel), "content": content}}
    return subprocess.run([sys.executable, GUARD], input=json.dumps(call), env=env, capture_output=True, text=True).returncode


r = repo("r", "test: make test\nwiki: docs/wiki/\n\n# Work\n")
w = os.path.join(r, "docs", "wiki")
os.makedirs(w)

START = "---\nrepo: o/R\n---\n# R\n\nSummary.\n\n## Parts\n\n## Pages\n- [[Backup]]\n"
assert write(w, "R.md", START) == 0
assert write(w, "R.md", START + "\n## Notes\nz\n") == 2, "heading after Pages"
assert write(w, "R.md", START + "\n## Now\n- main: x\n") == 2, "Now on a start page"
LEGACY = START + "\n## Now\n- main: x\n## Open\n- y\n"
put(os.path.join(w, "R.md"), LEGACY)
assert write(w, "R.md", LEGACY.replace("- [[Backup]]", "- [[Backup]]\n- [[SSO]]")) == 0, "existing Now/Open stay editable"
assert write(w, "R.md", START) == 0, "dropping Now/Open"
assert write(w, "R.md", START.replace("# R\n", "")) == 2, "start page without title"
assert write(w, "Backup.md", "# Backup\n\nHow it works.\n") == 0
assert write(w, "Backup.md", "Backup\n\nHow it works.\n") == 2, "topic page without title"
assert write(w, "Backup.md", "# Backup\n\n## Now\n- main: x\n") == 2, "Now on a topic page"
assert write(w, "Backup.md", "# Backup\n\n## Open\n- y\n") == 2, "Open on a topic page"
assert write(w, "Backup.md", "# Backup\n\ntoken: abc123def456\n") == 2, "secret"
assert write(w, "Index.md", "# Index\n") == 0, "any titled page"
assert write(w, "New/Deep.md", "# Deep\n") == 2, "the wiki is flat: no new subfolders"
assert write(w, "Daily/2026-11-20.md", "### 10:00 R · main\n- x\n") == 2, "no daily notes"
assert write(w, "Archive/Old.md", "no title, ## Now\n") == 0, "Archive/ is not checked for shape"
assert write(w, "Archive/Old.md", "ghp_" + "a" * 36 + "\n") == 2, "Archive/ is checked for secrets"

assert write(r, "README.md", "no title\n## Now\n") == 0, "outside the wiki folder"
with open(os.path.join(w, "Latin1.md"), "wb") as f:
    f.write(b"# L\n\xe4\n")
assert write(w, "Latin1.md", "# L\n\nx\n") == 0, "a non-UTF-8 page does not crash the guard"
assert write(r, "docs/wikis.md", "no title\n") == 0, "a sibling with the same prefix is outside"
assert write(r, "src/new/dir/x.md", "no title\n") == 0, "a new folder outside the wiki"
case_insensitive_fs = os.path.exists(os.path.join(r, "DOCS"))
assert write(r, "Docs/Wiki/Backup.md", "no title\n") == (2 if case_insensitive_fs else 0), "case of the wiki path"
assert write(r, "DOCS/wiki/R.md", START + "\n## Notes\nz\n") == (2 if case_insensitive_fs else 0), "case: the start page rule"
assert write(r, "docs/wiki/archive/Old.md", "no title\n") == (0 if case_insensitive_fs else 2), "case: archive/ is Archive/"

n = repo("nowiki", "test: make test\n\n# Work\n\nwiki: below the block\n")
assert write(n, "wiki/R.md", "no title\n## Now\n") == 0, "no wiki: key, everything passes"
m = repo("nowork", None)
assert write(m, "wiki/R.md", "no title\n") == 0, "no work.md, everything passes"
assert write(tmp, "elsewhere/x.md", "no title\n") == 0, "outside any repo"
print("ok")
