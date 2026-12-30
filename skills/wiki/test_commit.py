#!/usr/bin/env python3
"""Runnable check for where.sh, commit.sh and wrap's write.sh: python3 test_commit.py (prints ok or fails on an assert).
Runs the scripts with /bin/bash (3.2 on macOS); gh is faked on PATH."""
import os, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
WHERE, COMMIT = os.path.join(HERE, "where.sh"), os.path.join(HERE, "commit.sh")
WRITE = os.path.join(HERE, "..", "wrap", "write.sh")
SESSION = os.path.join(HERE, "..", "wrap", "session.sh")
tmp = os.path.realpath(tempfile.mkdtemp())
home, bin_dir = os.path.join(tmp, "home"), os.path.join(tmp, "bin")
os.makedirs(home)
os.makedirs(bin_dir)
merged = os.path.join(tmp, "merged")
open(merged, "w").close()
with open(os.path.join(bin_dir, "gh"), "w") as f:
    f.write(f"""#!/bin/bash
[ "$1 $2 $3" = "pr list --head" ] && [ -f {merged} ] || exit 3
grep -qxF "$4" {merged} && echo 1 || echo 0
""")
os.chmod(os.path.join(bin_dir, "gh"), 0o755)
env = dict(os.environ)
env.update(HOME=home, PATH=bin_dir + os.pathsep + os.environ["PATH"], GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
           GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True).stdout.strip()


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    return path


def run(script, *args, cwd=tmp):
    p = subprocess.run(["/bin/bash", script, *args], cwd=cwd, env=env, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


origin = os.path.join(tmp, "origin.git")
subprocess.run(["git", "init", "-q", "--bare", origin], check=True)
r = os.path.join(tmp, "checkout")
os.makedirs(r)
git("init", "-q", "-b", "main", cwd=r)
put(os.path.join(r, "docs/agents/issue-tracker.md"), "# tracker\n")
put(os.path.join(r, "docs/agents/work.md"), "test: make\nwiki: wiki/\n\n# Work\n")
put(os.path.join(r, "wiki/R.md"), "# R\n")
git("add", "-A", cwd=r)
git("commit", "-qm", "init", cwd=r)
git("remote", "add", "origin", origin, cwd=r)
git("push", "-q", "-u", "origin", "main", cwd=r)
git("remote", "set-head", "origin", "main", cwd=r)
git("config", "remote.origin.url", "git@github.com:o/R.git", cwd=r)
git("config", "remote.origin.pushurl", origin, cwd=r)
wt = os.path.join(r, ".claude/worktrees/K")
git("worktree", "add", "-q", "-b", "feature/1-x", wt, cwd=r)
wiki = os.path.join(wt, "wiki")
page = os.path.join(wiki, "R.md")
other_clone = os.path.join(tmp, "other")


def test_where_names_the_flat_wiki_folder_of_the_config_root():
    assert run(WHERE, cwd=r) == (0, f"root: {r}\nrepo: R\ndir: {r}/wiki\nstart: {r}/wiki/R.md\n", ""), run(WHERE, cwd=r)
    assert run(WHERE, os.path.join(wt, "docs"))[1] == f"root: {wt}\nrepo: R\ndir: {wiki}\nstart: {wiki}/R.md\n", "worktree: its own wiki, name from origin"
    nowiki = os.path.join(tmp, "nowiki")
    os.makedirs(nowiki)
    git("init", "-q", cwd=nowiki)
    put(os.path.join(nowiki, "docs/agents/issue-tracker.md"), "# tracker\n")
    code, out, _ = run(WHERE, nowiki)
    assert code == 0 and out.startswith("none: no wiki: key in ") and out.count("\n") == 1, out
    code, out, _ = run(WHERE, os.path.join(tmp, "home"))
    assert code == 0 and out.startswith("none: ") and "not in a git repo" in out, out
    code, out, _ = run(WHERE, os.path.join(tmp, "gone"))
    assert code == 1 and out.startswith("error: "), out
    assert run(WHERE, "a", "b")[0] == 2, "usage"
    for bad in (".", "./", "../w", "a/../../w", "/abs"):
        put(os.path.join(nowiki, "docs/agents/work.md"), f"wiki: {bad}\n")
        code, out, _ = run(WHERE, nowiki)
        assert code == 1 and out.startswith("error: wiki: "), (bad, out)


def test_commit_on_ticket_branch_commits_only_named_wiki_files_then_pushes():
    put(page, "# R\n\nmore\n")
    put(os.path.join(wiki, "Other.md"), "# O\n")
    code_file = put(os.path.join(wt, "src/x.txt"), "x")
    code, out, err = run(COMMIT, wiki, "wiki: build R", page)
    assert code == 0 and out.startswith("committed: ") and out.endswith("pushed\n"), (out, err)
    assert git("log", "-1", "--format=%s", cwd=wt) == "wiki: build R"
    assert sorted(git("status", "--porcelain", cwd=wt).splitlines()) == ["?? src/", "?? wiki/Other.md"], "only the named file"
    assert git("rev-parse", "HEAD", cwd=wt) == git("--git-dir", origin, "rev-parse", "feature/1-x", cwd=tmp), "pushed"
    assert run(COMMIT, wiki, "m", page)[1] == "nothing to commit\n", "unchanged"
    assert run(COMMIT, wiki, "m", os.path.join(wiki, "gone.md"))[1] == "nothing to commit\n", "an unknown path is dropped"
    code, out, err = run(COMMIT, wiki, "m", code_file)
    assert code == 0 and out == "nothing to commit\n" and "outside the wiki" in err, (out, err)
    assert run(COMMIT, wiki, "m")[0] == 2, "usage: no files"
    code, out, err = run(COMMIT, wiki, "m", os.path.join(wiki, "..", "src", "x.txt"))
    assert out == "nothing to commit\n" and "outside the wiki" in err, ".. leaves the wiki"
    put(os.path.join(wiki, "Rel.md"), "# Rel\n")
    code, out, err = run(COMMIT, "wiki", "wiki: rel", os.path.join(wiki, "Rel.md"), cwd=wt)
    assert out.startswith("committed: "), ("a relative wiki dir", out, err)


def test_write_marks_then_commits_every_wiki_change_not_the_code():
    code, out, err = run(WRITE, "s1", wiki, cwd=wt)
    assert code == 0 and out.startswith("marked: s1\ncommitted: ") and out.endswith("pushed\n"), (out, err)
    assert subprocess.run(["/bin/bash", "-c", '. "$0" && session_is_wrapped s1', SESSION], env={**os.environ, "HOME": home}).returncode == 0
    assert git("log", "-1", "--format=%s", cwd=wt) == "wrap: feature/1-x"
    assert git("status", "--porcelain", cwd=wt) == "?? src/", "--all: the wiki only"
    assert run(WRITE, "s9", wiki, "x", cwd=wt)[0] == 2, "usage"
    assert run(WRITE, "s2", wiki, cwd=wt)[1] == "marked: s2\n", "a clean wiki: only the marker"
    assert run(WRITE, "s3", cwd=wt)[1] == "marked: s3\n", "no wiki: only the marker"
    code, _, err = run(WRITE, "", wiki, cwd=wt)
    assert code == 1 and "session id is empty" in err


def test_moved_remote_branch_is_merged_never_rebased_then_pushed():
    git("config", "remote.origin.url", origin, cwd=r)
    git("clone", "-q", "-b", "feature/1-x", origin, other_clone, cwd=tmp)
    put(os.path.join(other_clone, "wiki/Other2.md"), "# O2\n")
    git("add", "-A", cwd=other_clone)
    git("commit", "-qm", "other", cwd=other_clone)
    git("push", "-q", "origin", "feature/1-x", cwd=other_clone)
    put(os.path.join(wiki, "Moved.md"), "# Moved\n")
    code, out, err = run(COMMIT, wiki, "wiki: moved", os.path.join(wiki, "Moved.md"))
    assert code == 0 and out.startswith("committed: ") and out.endswith("merged origin/feature/1-x\npushed\n"), (out, err)
    assert git("rev-parse", "HEAD", cwd=wt) == git("--git-dir", origin, "rev-parse", "feature/1-x", cwd=tmp), "pushed after the merge"
    assert len(git("log", "-1", "--format=%P", cwd=wt).split()) == 2, "a merge commit, no rebase"
    assert os.path.exists(os.path.join(wiki, "Other2.md"))


def test_merge_conflict_aborts_with_error_and_keeps_the_commit_local():
    git("pull", "-q", "--no-rebase", "origin", "feature/1-x", cwd=other_clone)
    put(os.path.join(other_clone, "wiki/Moved.md"), "# Moved\n\ntheirs\n")
    git("commit", "-qam", "theirs", cwd=other_clone)
    git("push", "-q", "origin", "feature/1-x", cwd=other_clone)
    put(os.path.join(wiki, "Moved.md"), "# Moved\n\nours\n")
    code, out, err = run(COMMIT, wiki, "wiki: ours", os.path.join(wiki, "Moved.md"))
    assert code == 1 and out.startswith("committed: "), (code, out, err)
    assert "error: " in err and "conflict" in err and "wiki/Moved.md" in err, err
    assert git("log", "-1", "--format=%s", cwd=wt) == "wiki: ours" and git("status", "--porcelain", "--", "wiki", cwd=wt) == "", "merge aborted"
    assert git("--git-dir", origin, "log", "-1", "--format=%s", "feature/1-x", cwd=tmp) == "theirs", "nothing pushed"
    git("reset", "-q", "--hard", "HEAD~1", cwd=wt)
    git("merge", "-q", "--no-edit", "FETCH_HEAD", cwd=wt)
    git("config", "remote.origin.url", "git@github.com:o/R.git", cwd=r)


def test_merged_pr_default_branch_or_detached_head_leave_pages_uncommitted():
    put(page, "# R\n\nmerged\n")
    with open(merged, "w") as f:
        f.write("feature/1-x\n")
    head = git("rev-parse", "HEAD", cwd=wt)
    code, out, _ = run(COMMIT, wiki, "m", "--all")
    assert code == 0 and out == "uncommitted: the PR of feature/1-x is merged\n", out
    assert git("rev-parse", "HEAD", cwd=wt) == head
    put(os.path.join(r, "wiki/R.md"), "# R\n\nmain\n")
    code, out, _ = run(COMMIT, os.path.join(r, "wiki"), "m", os.path.join(r, "wiki/R.md"))
    assert code == 0 and out == "uncommitted: main is the default branch\n", out
    os.remove(merged)
    code, out, _ = run(COMMIT, wiki, "m", "--all")
    assert out.startswith("uncommitted: gh can't tell"), ("gh fails on a GitHub origin", out)
    git("checkout", "-q", "--detach", cwd=wt)
    assert run(COMMIT, wiki, "m", "--all")[1] == "uncommitted: detached HEAD\n"


test_where_names_the_flat_wiki_folder_of_the_config_root()
test_commit_on_ticket_branch_commits_only_named_wiki_files_then_pushes()
test_write_marks_then_commits_every_wiki_change_not_the_code()
test_moved_remote_branch_is_merged_never_rebased_then_pushed()
test_merge_conflict_aborts_with_error_and_keeps_the_commit_local()
test_merged_pr_default_branch_or_detached_head_leave_pages_uncommitted()
print("ok")
