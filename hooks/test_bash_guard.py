#!/usr/bin/env python3
"""Runnable check for bash-guard.sh: python3 test_bash_guard.py (prints ok or fails on an assert)."""
import json, os, stat, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GUARD = os.path.join(HERE, "bash-guard.sh")
tmp = os.path.realpath(tempfile.mkdtemp())


def git(cwd, *args):
    subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True)


def run(command, cwd=tmp, path=None):
    env = dict(os.environ)
    if path is not None:
        env["PATH"] = path
    call = {"tool_name": "Bash", "cwd": cwd, "tool_input": {"command": command}}
    p = subprocess.run(["/bin/bash", GUARD], input=json.dumps(call), env=env, capture_output=True, text=True)
    return p.returncode, p.stderr


def clone(name, default="main"):
    remote = os.path.join(tmp, name + ".git")
    seed = os.path.join(tmp, name + "-seed")
    os.makedirs(seed)
    git(seed, "init", "-q", "-b", default)
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "init")
    subprocess.run(["git", "clone", "-q", "--bare", seed, remote], check=True)
    work = os.path.join(tmp, name)
    subprocess.run(["git", "clone", "-q", remote, work], check=True, capture_output=True)
    return work


on_main = clone("on-main")
feature = clone("feature")
git(feature, "checkout", "-q", "-b", "feature/x")
tracks_main = clone("tracks-main")
git(tracks_main, "checkout", "-q", "-b", "fix/y", "--track", "origin/main")
develop = clone("develop", default="develop")
git(develop, "checkout", "-q", "-b", "feature/z")
aliased = clone("aliased")
git(aliased, "checkout", "-q", "-b", "feature/a")
git(aliased, "config", "alias.p", "push")
git(aliased, "config", "alias.ship", "!git push origin main")
configured = clone("configured")
git(configured, "checkout", "-q", "-b", "feature/c")
os.makedirs(os.path.join(configured, "docs", "agents"))
os.makedirs(os.path.join(configured, "app", "src"))
with open(os.path.join(configured, "docs", "agents", "work.md"), "w") as f:
    f.write("test: npm test\ndeploy: vercel --prod, ./ops/release.sh\n\n## Deploy\n\ndeploy: not-a-key here\n")
with open(os.path.join(configured, "docs", "agents", "issue-tracker.md"), "w") as f:
    f.write("# tracker\n")
below_blank = clone("below-blank")
git(below_blank, "checkout", "-q", "-b", "feature/b")
os.makedirs(os.path.join(below_blank, "docs", "agents"))
with open(os.path.join(below_blank, "docs", "agents", "work.md"), "w") as f:
    f.write("test: npm test\n\ndeploy: vercel\n")
with open(os.path.join(below_blank, "docs", "agents", "issue-tracker.md"), "w") as f:
    f.write("# tracker\n")
no_root = clone("no-root")
git(no_root, "checkout", "-q", "-b", "feature/n")
os.makedirs(os.path.join(no_root, "docs", "agents"))
with open(os.path.join(no_root, "docs", "agents", "work.md"), "w") as f:
    f.write("deploy: vercel\n")
CONFIG = os.path.join(HERE, "..", "skills", "setup", "config.sh")


def key(name, cwd):
    return subprocess.run(["/bin/bash", CONFIG, "key", name], cwd=cwd, capture_output=True, text=True).stdout


assert key("deploy", configured) == "vercel --prod, ./ops/release.sh\n"
assert key("deploy", below_blank) == "", "a deploy: line below the leading block's blank line is prose"
assert key("deploy", no_root).startswith("none: "), "without issue-tracker.md work.md is not read"

DENIED = {
    "merge a pull request": [
        "gh pr merge 1",
        "gh pr merge --squash --auto",
        "gh -R o/r pr merge 1",
        "gh --repo o/r pr merge 1",
        "/opt/homebrew/bin/gh pr merge 1",
        "$(command -v gh) pr merge 1",
        "$GH pr merge 1",
        "sh -c 'gh pr merge 1'",
        'bash -c "gh pr merge 1"',
        'zsh -lc "gh pr merge 1"',
        "env FOO=1 gh pr merge 1",
        "FOO=1 gh pr merge 1",
        "sudo -u x gh pr merge 1",
        "nohup gh pr merge 1 &",
        "timeout 10 gh pr merge 1",
        "echo 1 | xargs gh pr merge",
        "echo $(gh pr merge 1)",
        'echo "$(gh pr merge 1)"',
        "echo `gh pr merge 1`",
        "git status && gh pr merge 1",
        "git status; gh pr merge 1",
        "false || gh pr merge 1",
        "git status\ngh pr merge 1",
        "(cd /x && gh pr merge 1)",
        'eval "gh pr merge 1"',
        "env -S 'gh pr merge 1'",
        "bash <<EOF\ngh pr merge 1\nEOF",
        "gh api -X PUT repos/o/r/pulls/1/merge",
        "gh api repos/o/r/merges -f base=main -f head=x",
        "gh api graphql -f query='mutation { mergePullRequest(input: {}) { clientMutationId } }'",
    ],
    "read or write secrets": [
        "bw get password x",
        "exec bw list items",
        "command bw unlock",
        "/usr/local/bin/bw get item x",
        "FOO=1 bw sync",
        'bash -c "bw get item x"',
        "cat .env",
        "cat ./sub/.env.local",
        "cat '.env'",
        "source .env",
        ". .env.production",
        "grep KEY < .env",
        "echo x >> .env",
        "cp .env.example .env",
        "docker run --env-file=.env x",
        "env $(cat .env | xargs) node app.js",
    ],
    "deploy": [
        "./deploy.sh",
        "./scripts/deploy-prod.sh staging",
        "bash deploy.sh",
        "sh -c './deploy.sh prod'",
        "npm run deploy",
        "pnpm run deploy:prod",
        "yarn deploy",
        "make deploy",
        "fly deploy",
        "firebase deploy --only hosting",
        "npx wrangler deploy",
        "gcloud app deploy",
        "gh workflow run deploy.yml",
    ],
}
for rule, commands in DENIED.items():
    for command in commands:
        code, err = run(command, cwd=feature)
        assert code == 2, f"denied: {command!r} -> {code} {err}"
        assert f"never: {rule}" in err, f"names the rule: {command!r} -> {err}"

PUSH = "never: push to the default branch"
for command, cwd in [
    ("git push origin main", feature),
    ("git push -u origin main", feature),
    ("git push origin HEAD:main", feature),
    ("git push origin +main", feature),
    ("git push --force origin feature/x:refs/heads/main", feature),
    ("git push origin master", feature),
    ("git push origin :main", feature),
    ("git push origin --delete main", feature),
    ("git push --all", feature),
    ("git push --mirror origin", feature),
    ("git push origin 'refs/heads/*'", feature),
    ("git push origin :", feature),
    ("git push", on_main),
    ("git push -u origin HEAD", on_main),
    ("git push origin @", on_main),
    (f"git -C {on_main} push", feature),
    (f"cd {on_main} && git push", feature),
    (f"sh -c 'cd {on_main}; git push'", feature),
    ("git push", tracks_main),
    ("git push origin develop", develop),
    ("git push origin main", develop),
    ("/usr/bin/git push origin main", feature),
    ("$(which git) push origin main", feature),
    ("$GIT push origin main", feature),
    ("git -c push.default=current push origin main", feature),
    ("sh -c 'git push origin main'", feature),
    ('git push origin "$BRANCH"', feature),
    ("git push origin $(git branch --show-current)", feature),
    ("echo main | xargs git push origin", feature),
    ('git -C "$DIR" push', feature),
    ("git p origin main", aliased),
    ("git ship", aliased),
]:
    code, err = run(command, cwd=cwd)
    assert code == 2 and PUSH in err, f"denied push: {command!r} in {os.path.basename(cwd)} -> {code} {err}"

for command, cwd in [("vercel --prod", configured), ("./ops/release.sh", configured), ("bash ops/release.sh", configured),
                     ("vercel --prod", os.path.join(configured, "app", "src"))]:
    code, err = run(command, cwd=cwd)
    assert code == 2 and "never: deploy" in err and "docs/agents/work.md" in err, f"repo deploy: {command!r} -> {code} {err}"

for command in ["echo 'unbalanced", 'echo "unbalanced', "echo $(git status", "echo `x", "cat <"]:
    code, err = run(command, cwd=feature)
    assert code == 2 and "could not be parsed" in err, f"unparsable: {command!r} -> {code} {err}"

for command, cwd in [
    ("git status", feature),
    ("git push -u origin HEAD", feature),
    ("git push origin feature/x", feature),
    ("git push origin main-fix", feature),
    ("git push origin HEAD:feature/x", feature),
    ("git push --tags", feature),
    (f"git -C {feature} push -u origin HEAD", on_main),
    (f"cd {feature} && git push -u origin HEAD", on_main),
    ("git p -u origin HEAD", aliased),
    ("git log --grep push", feature),
    ('echo "git push origin main"', feature),
    ("echo 'gh pr merge 1'", feature),
    ("gh pr view 1", feature),
    ("gh pr create --fill", feature),
    ("gh api repos/o/r/pulls/1", feature),
    ("cat README.md", feature),
    ("cat .envrc.md", feature),
    ("cat .env.example", feature),
    ("cat sub/.env.sample", feature),
    ("cat .env.template", feature),
    ("bwrap --ro-bind / / true", feature),
    ('git commit -m "deploy notes"', feature),
    ("grep -r deploy .", feature),
    ("cat docs/deploy.md", feature),
    ("npm run build && git diff --stat", feature),
    ("git commit -m \"$(cat <<'EOF'\nDon't git push origin main.\nbw is closed, gh pr merge too.\nEOF\n)\"", feature),
    ("vercel", configured),
    ("vercel", below_blank),
    ("vercel --prod", no_root),
    ("vercel --prod", feature),
    ("ls /", "/"),
    ('"$HOME/bin/tool" --help', feature),
    ("$EDITOR README.md", feature),
    ("$(which git) push -u origin HEAD", feature),
]:
    code, err = run(command, cwd=cwd)
    assert code == 0, f"allowed: {command!r} in {os.path.basename(cwd)} -> {code} {err}"

locked = os.path.join(feature, "locked")
os.makedirs(locked)
os.chmod(locked, 0)
code, err = run("ls", cwd=locked)
os.chmod(locked, 0o755)
assert code == 2 and "could not be read" in err and "config.sh" in err, f"unreadable config -> {code} {err}"

empty = os.path.join(tmp, "empty-path")
os.makedirs(empty)
code, err = run("git status", path=empty)
assert code == 2 and "refused" in err, f"no python3 -> {code} {err}"
broken = os.path.join(tmp, "broken-path")
os.makedirs(broken)
fake = os.path.join(broken, "python3")
with open(fake, "w") as f:
    f.write("#!/bin/sh\nexit 1\n")
os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
code, err = run("git status", path=broken)
assert code == 2 and "refused" in err, f"crashing guard -> {code} {err}"

p = subprocess.run(["/bin/bash", "bash-guard.sh"], cwd=HERE, capture_output=True, text=True,
                   input=json.dumps({"cwd": feature, "tool_input": {"command": "git status"}}))
assert p.returncode == 0, f"called by a bare name -> {p.returncode} {p.stderr}"

print("ok")
