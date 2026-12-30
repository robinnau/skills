#!/usr/bin/env python3
"""Runnable check for config.sh: python3 test_config.py (prints ok or fails on an assert). Runs the script with /bin/bash (3.2 on macOS)."""
import os, subprocess, tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.sh")
tmp = os.path.realpath(tempfile.mkdtemp())
registry = os.path.join(tmp, "reg", "repos")


def run(*args, cwd=tmp):
    env = {**os.environ, "WORK_REPOS_FILE": registry}
    p = subprocess.run(["/bin/bash", SCRIPT, *args], cwd=cwd, env=env, capture_output=True, text=True)
    return p.returncode, p.stdout


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def write(path, text=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


write(os.path.join(tmp, "docs/agents/issue-tracker.md"), "# above the repo\n")
repo = os.path.join(tmp, "repo")
web = os.path.join(repo, "src/client/web")
os.makedirs(os.path.join(web, "app/deep"))
os.makedirs(os.path.join(repo, "other"))
write(os.path.join(repo, "docs/agents/issue-tracker.md"), "# tracker\n")
write(os.path.join(repo, "docs/agents/work.md"), "test: npm test\nserve-url: http://localhost:4200\nserve: npm start\nsentry: org/proj\nwiki:  wiki/  \n\ndeploy: below-a-blank-line\n## Deploy\n")
write(os.path.join(web, "docs/agents/issue-tracker.md"), "# web tracker\n")
write(os.path.join(web, "docs/agents/work.md"), "test: dotnet test\r\nsentry:\n# Deploy\nwiki: below-a-heading\n")
git("init", "-q", "-b", "main", cwd=repo)
git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "init", cwd=repo)
git("add", ".", cwd=repo)
git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "config", cwd=repo)

assert run("root", cwd=repo) == (0, repo + "\n"), "from the root"
assert run("root", cwd=os.path.join(repo, "other")) == (0, repo + "\n"), "from a subfolder without config"
assert run("root", cwd=os.path.join(web, "app/deep")) == (0, web + "\n"), "nearest config wins"
assert run("root", web + "/app") == (0, web + "\n"), "dir as argument"

wt = os.path.join(repo, ".claude/worktrees/KEY-1")
git("worktree", "add", "-q", "-b", "feature/KEY-1", wt, cwd=repo)
assert run("root", cwd=os.path.join(wt, "src/client/web/docs/agents")) == (0, os.path.join(wt, "src/client/web") + "\n"), "worktree subpath lands on the worktree's copy"

bare = os.path.join(tmp, "bare")
os.makedirs(os.path.join(bare, "sub"))
git("init", "-q", cwd=bare)
code, out = run("root", cwd=os.path.join(bare, "sub"))
assert code == 0 and out.startswith("none: ") and "/setup" in out, "stops at the git root, never the folder above"
code, out = run("root", cwd=tmp)
assert code == 0 and out.startswith("none: ") and "not in a git repo" in out, "outside a git repo"
assert run("root", os.path.join(tmp, "nope"))[0] == 1, "missing dir is an error"
assert run("root", os.path.join(tmp, "nope"))[1].startswith("error: ")

assert run("key", "test", cwd=repo) == (0, "npm test\n")
assert run("key", "serve", cwd=repo) == (0, "npm start\n"), "a key that starts another key's name"
assert run("key", "serve-url", cwd=repo) == (0, "http://localhost:4200\n"), "a value with colons"
assert run("key", "wiki", cwd=os.path.join(repo, "other")) == (0, "wiki/\n"), "trimmed"
assert run("key", "sentry", repo) == (0, "org/proj\n"), "dir as argument"
assert run("key", "deploy", cwd=repo) == (0, ""), "a blank line ends the block"
assert run("key", "clients", cwd=repo) == (0, ""), "missing key is empty"
assert run("key", "test", cwd=web) == (0, "dotnet test\n"), "CR stripped"
assert run("key", "sentry", cwd=web) == (0, ""), "empty value"
assert run("key", "wiki", cwd=web) == (0, ""), "a heading ends the block"
os.remove(os.path.join(wt, "src/client/web/docs/agents/work.md"))
assert run("key", "test", cwd=os.path.join(wt, "src/client/web")) == (0, ""), "missing work.md is empty"
assert run("key", "test", cwd=bare)[1].startswith("none: "), "no config root"
assert run("key", cwd=repo)[0] == 2
assert run("key", "Bad Key", cwd=repo)[0] == 2

assert run("list") == (0, ""), "no registry file yet"
assert run("add", cwd=os.path.join(web, "app")) == (0, "added: " + web + "\n")
assert run("add", web) == (0, "exists: " + web + "\n"), "idempotent"
assert run("add", cwd=os.path.join(wt, "src/client/web")) == (0, "exists: " + web + "\n"), "a worktree maps to the main checkout's subpath"
assert run("add", cwd=wt) == (0, "added: " + repo + "\n"), "worktree root maps to the main checkout"
code, out = run("add", cwd=bare)
assert code == 1 and out.startswith("error: "), "add without a config root is an error"
assert open(registry).read() == web + "\n" + repo + "\n", "one line per root, no duplicates"

gone = os.path.join(tmp, "gone")
with open(registry, "a") as f:
    f.write(gone + "\n\n")
assert run("list") == (0, web + "\n" + repo + "\nmissing: " + gone + "\n"), "marks paths that no longer exist, skips blank lines"

bare_main = os.path.join(tmp, "b.git")
git("init", "-q", "--bare", bare_main, cwd=tmp)
git("--git-dir", bare_main, "worktree", "add", "-q", "--orphan", "-b", "x", os.path.join(tmp, "bwt"), cwd=tmp)
write(os.path.join(tmp, "bwt/docs/agents/issue-tracker.md"))
code, out = run("add", cwd=os.path.join(tmp, "bwt"))
assert code == 1 and out.startswith("error: ") and "bare" in out, "a bare repo has no main checkout to register"

cdpath = os.path.join(tmp, "cd")
os.makedirs(os.path.join(cdpath, "other"))
p = subprocess.run(["/bin/bash", SCRIPT, "root", "other"], cwd=repo, env={**os.environ, "CDPATH": cdpath}, capture_output=True, text=True)
assert (p.returncode, p.stdout) == (0, repo + "\n"), "a relative dir ignores CDPATH"
os.makedirs(os.path.join(repo, "-x"))
assert run("root", "-x", cwd=repo) == (0, repo + "\n"), "a dir starting with -"

OPS = ["Find", "View", "Create", "Claim", "In review", "Done", "Reopen", "Blocked", "Comment", "Attachments", "My open tickets", "Next ticket"]


def tracker(claim="Labels map: hotfix → `hotfix/`, bug → bugfix/, else feature/. See docs/agents/ and owner/repo.", skip=(), intro="# tracker\n\n"):
    ops = "".join("### %s\n%s\n\n" % (o, claim if o == "Claim" else "none") for o in OPS if o not in skip)
    return intro + "## Tracker operations\n\n" + ops + "## Later section\n\n### Find\nnot an operation\n"


chk = os.path.join(tmp, "chk")
os.makedirs(os.path.join(chk, "sub"))
git("init", "-q", cwd=chk)
cfg = os.path.join(chk, "docs/agents/issue-tracker.md")
write(cfg, tracker())
assert run("check", cwd=os.path.join(chk, "sub")) == (0, "ok: " + cfg + "\n"), "all twelve headings, known prefixes"
assert run("check", chk) == (0, "ok: " + cfg + "\n"), "dir as argument"
write(cfg, tracker().replace("\n", "\r\n"))
assert run("check", cwd=chk) == (0, "ok: " + cfg + "\n"), "CRLF file"

write(cfg, tracker(skip=("Reopen", "Next ticket")))
assert run("check", cwd=chk) == (1, "missing: ### Reopen\nmissing: ### Next ticket\n"), "one missing: line per heading, in template order"
write(cfg, tracker(skip=("Next ticket",), intro="# tracker\n\n### Next ticket\nabove the section\n\n"))
assert run("check", cwd=chk) == (1, "missing: ### Next ticket\n"), "a heading outside the section does not count"

assert run("prefixes", cwd=os.path.join(chk, "sub")) == (0, "hotfix\nbugfix\nfeature\n"), "every <word>/ under ### Claim, in order, once"
write(cfg, tracker(claim="documentation → docs/, else `feature/`"))
assert run("check", cwd=chk) == (0, "ok: " + cfg + "\n"), "the repo's own prefix"
assert run("prefixes", chk) == (0, "docs\nfeature\n"), "dir as argument"
write(cfg, tracker(claim="docs → (docs/), wip/ or chore/, again docs/", skip=("Reopen",)))
assert run("prefixes", cwd=chk) == (0, "docs\nwip\nchore\n")
assert run("check", cwd=chk) == (1, "missing: ### Reopen\n")
write(cfg, tracker(claim="Branch: `hotfix/ACM-<n>-<slug>` from `master`, `bugfix/12-x` or `chore/<KEY>`, else `feature/ACM-<n>-<slug>`"))
assert run("prefixes", cwd=chk) == (0, "hotfix\nbugfix\nchore\nfeature\n"), "a prefix followed by its key pattern"
assert run("check", cwd=chk) == (0, "ok: " + cfg + "\n")
write(cfg, tracker(claim="assign to me; see docs/agents/ and owner/repo"))
no_prefix = "error: ### Claim in " + cfg + " names no branch prefix (<word>/)\n"
assert run("prefixes", cwd=chk) == (1, no_prefix), "no prefix"
assert run("check", cwd=chk) == (1, no_prefix), "no prefix"
write(cfg, tracker(skip=("Claim", "Reopen")))
assert run("check", cwd=chk) == (1, no_prefix + "missing: ### Claim\nmissing: ### Reopen\n"), "every problem, errors first"
assert run("prefixes", cwd=chk) == (1, no_prefix), "no Claim, no prefix"

write(cfg, "# tracker\n\n### Find\ngh\n")
assert run("check", cwd=chk) == (1, "error: " + cfg + " has no ## Tracker operations; run /setup\n"), "no section"
code, out = run("check", cwd=bare)
assert code == 1 and out.startswith("error: ") and "/setup" in out, "no config root is an error"
assert run("check", "a", "b")[0] == 2
assert run("prefixes", cwd=chk) == (1, "error: " + cfg + " has no ## Tracker operations; run /setup\n"), "no section"
code, out = run("prefixes", cwd=bare)
assert code == 1 and out.startswith("error: ") and "/setup" in out, "no config root is an error"
assert run("prefixes", "a", "b")[0] == 2

code, out = run("--help")
assert code == 0 and out.startswith("The one way") and "set -" not in out, "help is the header only"
assert "config.sh prefixes" in out and "TICKET_PREFIXES" not in out

assert run()[0] == 2
assert run("nope")[0] == 2
assert run("list", "x")[0] == 2
print("ok")
