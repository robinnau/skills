#!/usr/bin/env python3
"""Runnable check for gather.sh's Sentry target: python3 test_gather.py (prints ok or fails on an assert).
A temp repo with docs/agents/; sentry, acli and gh faked on PATH; HOME is a temp dir; the script runs under /bin/bash."""
import os, subprocess, tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gather.sh")
tmp = os.path.realpath(tempfile.mkdtemp())
bin_dir = os.path.join(tmp, "bin")
home = os.path.join(tmp, "home")
os.makedirs(bin_dir)
os.makedirs(home)
log = os.path.join(bin_dir, "sentry-calls")
fakes = {
    "sentry": f"""#!/bin/bash
echo "$*" >> {log}
case "$1 $2" in
  "project view") echo '[{{"organization":{{"slug":"o"}},"slug":"p"}}]' ;;
  "api projects/o/p/environments/") echo '[{{"name":"production"}}]' ;;
  "issue list") echo '{{"data":[{{"shortId":"P-1","count":"3","firstSeen":"2020-01-01T00:00:00Z","substatus":"ongoing"}}]}}' ;;
  *) exit 3 ;;
esac
""",
    "acli": "#!/bin/bash\necho 'not logged in'; exit 1\n",
    "gh": "#!/bin/bash\necho '[]'\n",
}
for name, body in fakes.items():
    with open(os.path.join(bin_dir, name), "w") as f:
        f.write(body)
    os.chmod(os.path.join(bin_dir, name), 0o755)
env = {**os.environ, "PATH": bin_dir + os.pathsep + os.environ["PATH"], "HOME": home,
       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
env.pop("CLAUDE_CONFIG_DIR", None)

repo = os.path.join(tmp, "repo")
web = os.path.join(repo, "src/web")
os.makedirs(os.path.join(web, "docs/agents"))
os.makedirs(os.path.join(repo, "docs/agents"))
subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
subprocess.run(["git", "-C", repo, "commit", "-q", "--allow-empty", "-m", "init"], env=env, check=True)


def write(path, text):
    with open(path, "w") as f:
        f.write(text)


def sentry(cwd):
    """gather.sh's SENTRY section, run from cwd."""
    open(log, "w").close()
    p = subprocess.run(["/bin/bash", SCRIPT], cwd=cwd, env=env, capture_output=True, text=True)
    assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
    out = p.stdout
    return out[out.index("# SENTRY\n") + 9:out.index("# DEPENDABOT\n")], open(log).read()


def test_no_config_root_no_sentry_group():
    out, calls = sentry(repo)
    assert out.startswith("none: no config root") and calls == "", (out, calls)


def test_config_root_without_sentry_key_no_sentry_group():
    write(os.path.join(repo, "docs/agents/issue-tracker.md"), "# tracker\n")
    write(os.path.join(repo, "docs/agents/work.md"), "test: make test\n\n## Deploy\nsentry: not/this\n")
    out, calls = sentry(repo)
    assert out == "none: no sentry: key in docs/agents/work.md\n" and calls == "", (out, calls)


def test_sentry_key_is_the_target():
    write(os.path.join(repo, "docs/agents/work.md"), "test: make test\nsentry: o/p\n")
    out, calls = sentry(repo)
    assert "production: 1 issues, 3 events\n" in out, out
    assert "project view o/p --json" in calls, calls


def test_subfolder_with_own_config_uses_its_key_not_the_repo_roots():
    write(os.path.join(web, "docs/agents/issue-tracker.md"), "# web\n")
    write(os.path.join(web, "docs/agents/work.md"), "test: dotnet test\n")
    out, calls = sentry(web)
    assert out == "none: no sentry: key in docs/agents/work.md\n" and calls == "", (out, calls)
    write(os.path.join(web, "docs/agents/work.md"), "sentry: o/p\n")
    out, calls = sentry(web)
    assert "production: 1 issues, 3 events\n" in out, out


test_no_config_root_no_sentry_group()
test_config_root_without_sentry_key_no_sentry_group()
test_sentry_key_is_the_target()
test_subfolder_with_own_config_uses_its_key_not_the_repo_roots()
print("ok")
