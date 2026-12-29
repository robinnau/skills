#!/usr/bin/env python3
"""Runnable check for cleanup.sh: python3 test_cleanup.py (prints ok or fails on an assert).
A temp repo with a bare origin, a ticket worktree with its ticket files, a pushed branch; gh faked on PATH; the script runs under /bin/bash."""
import json, os, subprocess, tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cleanup.sh")
bin_dir = tempfile.mkdtemp()
with open(os.path.join(bin_dir, "gh"), "w") as f:
    f.write(f"""#!/bin/bash
d={bin_dir}
arg() {{ local want=$1; shift; while [ $# -gt 0 ]; do [ "$1" = "$want" ] && {{ echo "$2"; return; }}; shift; done; }}
[ "$1 $2" = "pr list" ] && [ "$(arg --state "$@")" = all ] || exit 3
b=$(arg --head "$@"); [ "$b" = broken ] && {{ echo "HTTP 401: Bad credentials" >&2; exit 1; }}
prs=$(jq -c --arg b "$b" '.[$b] // []' "$d/prs.json")
q=$(arg --jq "$@"); if [ -n "$q" ]; then jq -r "$q" <<<"$prs"; else echo "$prs"; fi
""")
os.chmod(os.path.join(bin_dir, "gh"), 0o755)
env = {**os.environ, "PATH": bin_dir + os.pathsep + os.environ["PATH"],
       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


def git(cwd, *args):
    return subprocess.run(["git", "-C", cwd, *args], env=env, capture_output=True, text=True, check=True).stdout.strip()


def prs_by_branch_newest_first(table):
    with open(os.path.join(bin_dir, "prs.json"), "w") as f:
        json.dump(table, f)


def touch(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def setup(key="ACM-12", branch="feature/ACM-12", sub="web"):
    """Main checkout on main, a ticket worktree on <branch> pushed to origin, ticket files in both checkouts."""
    tmp = os.path.realpath(tempfile.mkdtemp())
    origin, main = os.path.join(tmp, "origin.git"), os.path.join(tmp, "main")
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", origin], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", main], check=True)
    touch(os.path.join(main, ".gitignore"), "node_modules/\n")
    touch(os.path.join(main, sub, "a.txt"))
    git(main, "add", "-A"); git(main, "commit", "-qm", "init")
    git(main, "remote", "add", "origin", origin); git(main, "push", "-qu", "origin", "main")
    wt = os.path.join(main, ".claude", "worktrees", key)
    git(main, "worktree", "add", "-q", "-b", branch, wt, "main")
    touch(os.path.join(wt, sub, "b.txt")); git(wt, "add", "-A"); git(wt, "commit", "-qm", "b")
    git(wt, "push", "-qu", "origin", "HEAD")
    touch(os.path.join(wt, sub, ".scratch", f"{key}-login-form", "jira.md"))
    touch(os.path.join(wt, sub, ".scratch", key, "issues", "01-x.md"))
    touch(os.path.join(wt, sub, ".handoffs", f"HANDOFF-{key}.md"))
    touch(os.path.join(wt, sub, "node_modules", "dep.js"))
    touch(os.path.join(main, sub, ".scratch", f"{key}-login-form", "jira.md"))
    touch(os.path.join(main, sub, ".scratch", "ACM-123-other", "jira.md"))
    touch(os.path.join(main, ".handoffs", f"HANDOFF-{key}.md"))
    touch(os.path.join(main, ".handoffs", "HANDOFF-ACM-123.md"))
    return tmp, origin, main, wt


def run(*args, cwd):
    p = subprocess.run(["/bin/bash", SCRIPT, *args], cwd=cwd, env=env, capture_output=True, text=True)
    return p.returncode, p.stdout.splitlines()


def branches(repo, *pattern):
    return git(repo, "branch", "--list", *pattern)


def remote_has(origin, branch):
    return bool(git(origin, "branch", "--list", branch))


def test_merged_deletes_the_ticket_keeps_other_tickets_and_a_rerun_prints_only_gone():
    tmp, origin, main, wt = setup()
    prs_by_branch_newest_first({"feature/ACM-12": [{"state": "MERGED", "headRefOid": git(wt, "rev-parse", "HEAD")}]})
    code, out = run("ACM-12", "feature/ACM-12", cwd=main)
    assert code == 0, out
    assert not any(l.startswith(("error:", "gone:")) for l in out), out
    assert f"deleted: worktree {wt}" in out and "deleted: branch feature/ACM-12" in out and "deleted: origin/feature/ACM-12" in out, out
    assert f"deleted: {main}/web/.scratch/ACM-12-login-form" in out and f"deleted: {main}/.handoffs/HANDOFF-ACM-12.md" in out, out
    assert not os.path.exists(wt) and wt not in git(main, "worktree", "list")
    assert branches(main, "feature/ACM-12") == "" and not remote_has(origin, "feature/ACM-12")
    assert git(main, "branch", "-r", "--list", "origin/feature/ACM-12") == "", "no stale remote-tracking ref"
    assert not os.path.exists(os.path.join(main, "web", ".scratch", "ACM-12-login-form"))
    assert os.path.exists(os.path.join(main, "web", ".scratch", "ACM-123-other", "jira.md")), "another ticket's files stay"
    assert os.path.exists(os.path.join(main, ".handoffs", "HANDOFF-ACM-123.md"))

    code, again = run("ACM-12", "feature/ACM-12", cwd=main)
    assert code == 0 and again and all(l.startswith("gone: ") for l in again), again
    assert f"gone: worktree {wt}" in again and "gone: branch feature/ACM-12" in again and "gone: origin/feature/ACM-12" in again, again


def test_empty_scratch_and_handoffs_dirs_go():
    tmp, origin, main, wt = setup()
    os.remove(os.path.join(main, ".handoffs", "HANDOFF-ACM-123.md"))
    prs_by_branch_newest_first({"feature/ACM-12": [{"state": "MERGED", "headRefOid": git(wt, "rev-parse", "HEAD")}]})
    code, out = run("ACM-12", "feature/ACM-12", main, cwd=tmp)
    assert code == 0, out
    assert not os.path.exists(os.path.join(main, ".handoffs")), "empty .handoffs/ removed"
    assert os.path.exists(os.path.join(main, "web", ".scratch")), "still holds another ticket's folder"


def test_run_from_inside_the_worktree():
    tmp, origin, main, wt = setup()
    prs_by_branch_newest_first({"feature/ACM-12": [{"state": "MERGED", "headRefOid": git(wt, "rev-parse", "HEAD")}]})
    code, out = run("ACM-12", "feature/ACM-12", cwd=os.path.join(wt, "web"))
    assert code == 0 and not os.path.exists(wt) and branches(main, "feature/ACM-12") == "", out


def test_origin_branch_deleted_on_merge_is_gone():
    tmp, origin, main, wt = setup()
    head = git(wt, "rev-parse", "HEAD")
    git(main, "push", "-q", "origin", "--delete", "feature/ACM-12")
    prs_by_branch_newest_first({"feature/ACM-12": [{"state": "MERGED", "headRefOid": head}]})
    code, out = run("ACM-12", "feature/ACM-12", cwd=main)
    assert code == 0 and "gone: origin/feature/ACM-12" in out and "deleted: branch feature/ACM-12" in out, out
    assert not os.path.exists(wt)


def untouched(main, wt, origin):
    assert os.path.exists(os.path.join(wt, "web", ".scratch", "ACM-12-login-form", "jira.md"))
    assert os.path.exists(os.path.join(main, ".handoffs", "HANDOFF-ACM-12.md"))
    assert branches(main, "feature/ACM-12") != "" and remote_has(origin, "feature/ACM-12")


def test_open_closed_or_no_pr_refuses():
    for table, why in [({"feature/ACM-12": [{"state": "OPEN", "headRefOid": "x"}]}, "is open"),
                       ({"feature/ACM-12": [{"state": "OPEN", "headRefOid": "x"}, {"state": "MERGED", "headRefOid": "y"}]}, "is open"),
                       ({"feature/ACM-12": [{"state": "CLOSED", "headRefOid": "x"}]}, "found: CLOSED"),
                       ({}, "no PR of feature/ACM-12 is merged")]:
        tmp, origin, main, wt = setup()
        prs_by_branch_newest_first(table)
        code, out = run("ACM-12", "feature/ACM-12", cwd=main)
        assert code == 1 and len(out) == 1 and out[0].startswith("error: ") and why in out[0] and "nothing deleted" in out[0], out
        untouched(main, wt, origin)


def test_commits_after_merge_or_uncommitted_changes_refuse():
    tmp, origin, main, wt = setup()
    prs_by_branch_newest_first({"feature/ACM-12": [{"state": "MERGED", "headRefOid": git(wt, "rev-parse", "HEAD")}]})
    touch(os.path.join(wt, "web", "c.txt")); git(wt, "add", "-A"); git(wt, "commit", "-qm", "after merge")
    code, out = run("ACM-12", "feature/ACM-12", cwd=main)
    assert code == 1 and len(out) == 1 and "not in the merged PR" in out[0] and "nothing deleted" in out[0], out
    untouched(main, wt, origin)

    tmp, origin, main, wt = setup()
    prs_by_branch_newest_first({"feature/ACM-12": [{"state": "MERGED", "headRefOid": git(wt, "rev-parse", "HEAD")}]})
    touch(os.path.join(wt, "web", "b.txt"), "changed")
    code, out = run("ACM-12", "feature/ACM-12", cwd=main)
    assert code == 1 and len(out) == 1 and "uncommitted" in out[0] and "nothing deleted" in out[0], out
    untouched(main, wt, origin)


def test_branch_checked_out_in_main_refuses():
    tmp, origin, main, wt = setup()
    prs_by_branch_newest_first({"feature/ACM-12": [{"state": "MERGED", "headRefOid": git(wt, "rev-parse", "HEAD")}]})
    git(main, "worktree", "remove", "--force", wt); git(main, "switch", "-q", "feature/ACM-12")
    code, out = run("ACM-12", "feature/ACM-12", cwd=main)
    assert code == 1 and len(out) == 1 and "checked out" in out[0] and "nothing deleted" in out[0], out
    assert branches(main, "feature/ACM-12") != ""


def refuses_keeping_work(prepare, why, branch="feature/ACM-12"):
    tmp, origin, main, wt = setup()
    prs_by_branch_newest_first({branch: [{"state": "MERGED", "headRefOid": git(wt, "rev-parse", "HEAD")}]})
    prepare(tmp, origin, main, wt)
    code, out = run("ACM-12", "feature/ACM-12", cwd=main)
    assert code == 1 and len(out) == 1 and why in out[0] and "nothing deleted" in out[0], (why, out)
    assert os.path.exists(os.path.join(wt, "web", ".scratch", "ACM-12-login-form", "jira.md")), why
    assert os.path.exists(os.path.join(main, ".handoffs", "HANDOFF-ACM-12.md")), why
    assert remote_has(origin, "feature/ACM-12"), why


def pushed_after_merge(tmp, origin, main, wt):
    """Someone else pushed a commit to the branch after the merge."""
    other = os.path.join(tmp, "other")
    subprocess.run(["git", "clone", "-q", "-b", "feature/ACM-12", origin, other], env=env, check=True)
    touch(os.path.join(other, "late.txt")); git(other, "add", "-A"); git(other, "commit", "-qm", "late")
    git(other, "push", "-q")


def detached_commit(tmp, origin, main, wt):
    git(wt, "switch", "-q", "--detach")
    touch(os.path.join(wt, "web", "d.txt")); git(wt, "add", "-A"); git(wt, "commit", "-qm", "detached")


def test_refusals_keep_work():
    refuses_keeping_work(pushed_after_merge, "origin/feature/ACM-12 has commits not in the merged PR")
    refuses_keeping_work(detached_commit, "is on detached, not feature/ACM-12")
    refuses_keeping_work(lambda tmp, origin, main, wt: git(main, "worktree", "lock", wt), "is locked")
    refuses_keeping_work(lambda tmp, origin, main, wt: touch(os.path.join(wt, "web", "notes.txt")), "uncommitted changes: web/notes.txt")
    refuses_keeping_work(lambda tmp, origin, main, wt: prs_by_branch_newest_first({"feature/ACM-12": [{"state": "MERGED", "headRefOid": "0" * 40}]}), "not in this repo")


def test_gh_failure_refuses_with_its_message():
    tmp, origin, main, wt = setup(branch="broken")
    code, out = run("ACM-12", "broken", cwd=main)
    assert code == 1 and out == ["error: gh pr list --head broken failed: HTTP 401: Bad credentials; nothing deleted"], out


def test_unreachable_origin_refuses():
    tmp, origin, main, wt = setup()
    prs_by_branch_newest_first({"feature/ACM-12": [{"state": "MERGED", "headRefOid": git(wt, "rev-parse", "HEAD")}]})
    git(main, "remote", "set-url", "origin", os.path.join(tmp, "nowhere.git"))
    code, out = run("ACM-12", "feature/ACM-12", cwd=main)
    assert code == 1 and len(out) == 1 and "cannot reach origin" in out[0] and "nothing deleted" in out[0], out
    assert os.path.exists(wt)


def test_issue_key_works_like_a_jira_key():
    tmp, origin, main, wt = setup(key="23-groesse-der-bilder", branch="chore/23-groesse-der-bilder", sub=".")
    prs_by_branch_newest_first({"chore/23-groesse-der-bilder": [{"state": "MERGED", "headRefOid": git(wt, "rev-parse", "HEAD")}]})
    code, out = run("23-groesse-der-bilder", "chore/23-groesse-der-bilder", cwd=main)
    assert code == 0 and not os.path.exists(wt), out


def test_usage_errors():
    tmp, origin, main, wt = setup()
    assert run("ACM-12", cwd=main)[0] == 2
    assert run("a", "feature/a", cwd=main)[0] == 2, "a key too short to match safely"
    assert run("ACM-12/x", "feature/ACM-12", cwd=main)[0] == 2
    assert run("ACM-12", "feature/ACM-12", main, "x", cwd=main)[0] == 2
    assert run("ACM-12", "feature/ACM-12", "/nonexistent", cwd=main)[0] == 1


for name, test in list(globals().items()):
    if name.startswith("test_"):
        test()
print("ok")
