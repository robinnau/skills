#!/usr/bin/env python3
"""Runnable check for comment-ratchet.sh: python3 test_comment_ratchet.py (prints ok or fails on an assert)."""
import hashlib, os, re, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RATCHET = os.path.join(HERE, "comment-ratchet.sh")
with open(RATCHET) as f:
    SCRIPT = f.read()


def new_repo(files=None):
    repo = tempfile.mkdtemp()
    subprocess.run(["git", "init", "-q", repo], check=True)
    for name, content in (files or {}).items():
        write(repo, name, content)
    return repo


def write(repo, name, content):
    path = os.path.join(repo, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)


def commit(repo):
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"], cwd=repo, check=True)


def run(repo, *args, script=RATCHET):
    return subprocess.run(["bash", script, *args], cwd=repo, capture_output=True, text=True)


rules_repo = new_repo()


def counted(name, content):
    write(rules_repo, name, content)
    r = run(rules_repo, "list", name)
    assert r.returncode == 0, (name, r.stderr)
    return [int(line.split(":")[0]) for line in r.stdout.splitlines()]


def check(name, content, expected):
    got = counted(name, content)
    assert got == expected, (name, got, expected)


check("a.swift", """// full line
let a = 1  // trailing after a value
var ids: [Int] = []  // trailing after a bracket
/* block start
 * block middle
 */
/// doc comment
let url = "https://example.com"
// swiftlint:disable:next force_cast
let b = a * 2
""", [1, 2, 3, 4, 5, 6])
check("Package.swift", "// swift-tools-version: 6.0\nimport PackageDescription\n", [])

TERRAFORM = """# full hash
// full slashes
/* block start
 * block middle
 */
resource "x" "y" {  # trailing hash
  name = "a" // trailing slashes
  size = 2 /* trailing block */
  url  = "https://example.com/#anchor"
  path = "logs/*"
  # tflint-ignore: terraform_unused_declarations
}
"""
check("main.tf", TERRAFORM, [1, 2, 3, 4, 5, 6, 7, 8])
check("prod.tfvars", "# full\nregion = \"eu\" # trailing\nname = \"a#b\"\n", [1, 2])
check("terragrunt.hcl", "// full\ninputs = { a = 1 } // trailing\n/* block\n */\nurl = \"http://x\"\n", [1, 2, 3, 4])

YAML = """# full
key: value  # trailing
color: "#fff"
url: http://x/#a
list:
  - a # trailing in a list
run: echo "$#"
"""
check("ci.yaml", YAML, [1, 2, 6])
check("ci.yml", "# full\na: 1 # trailing\nb: '#x'\n", [1, 2])
check("Atlas.base", "# full\nfilters: x # trailing\n", [1, 2])
check("pyproject.toml", "# full\na = 1 # trailing\nb = \"#x\"\n", [1, 2])
check("filter.lua", "-- full\nlocal x = 1 -- trailing\n--[[ block start\nlocal y = x - 1\n", [1, 2, 3])
check("tool.ps1", "# full\n<# block start\n#>\n#region helpers\n$x = 1\n", [1, 2, 3])
check("backup.timer", "# full\n; full\nOnCalendar=*-*-* 02:00:00\n", [1, 2])
check("nginx.conf", "# full\nlisten 80; # trailing\nlocation / {\n", [1, 2])
check("app/.npmrc", "# full\n; full\n//npm.example.com/:_authToken=${T}\n", [1, 2])
check(".gitignore", "# full\n*.log\n", [1])
check(".github/CODEOWNERS", "# full\n* @someone\n", [1])
check(".browserslistrc", "# full\nlast 2 versions\n", [1])
check(".envrc", "# full\nexport A=1\n", [1])
check("compose/.env.example", "# full\nA=1\n", [1])
check("init.js.tftpl", "// full\nconst a = 1; // trailing\nconst u = \"${url}\";\n", [1, 2])
check("tsconfig.json", "{\n  // full\n  /* block */\n  \"a\": \"//b\"\n}\n", [2, 3])
check("Names.tt", "<#@ template language=\"C#\" #>\n// full\nvar a = 1; // trailing\n", [2, 3])
check("Stid.typedid", "// full\npartial struct X {}\n", [1])
check("Template.resx", "<!-- full -->\n<root>\n", [1])
check("Web.config", "<!-- full -->\n<configuration>\n", [1])
check("Info.plist", "<!-- full -->\n<plist>\n", [1])
check("Dockerfile.dev", "# full\n# syntax=docker/dockerfile:1\nFROM x\n", [1])
check("bin/tool", "#!/usr/bin/env bash\n# full\necho hi\n", [2])
check("bin/py-tool", "#!/usr/bin/python3\n# full\nx = 1  # trailing\n", [2, 3])
check("ünïcode.py", "# full\nx = 1\n", [1])

write(rules_repo, "notes.foo", "# c\n")
unknown = run(rules_repo, "list", "notes.foo")
assert unknown.returncode != 0 and ".foo" in unknown.stderr, "list names an unknown type"

repo = new_repo({"a.ts": "// one\nconst a = 1;\n", "x/b.foo": "x\n", "x/c.foo": "y\n", "README.md": "# Title\n"})
r = run(repo, "init")
assert r.returncode != 0, "init refuses unknown types"
assert ".foo" in r.stderr and "2 files" in r.stderr, r.stderr
assert "local_rules" in r.stderr and ".comment-ratchet-ignore" in r.stderr, "names both ways out: " + r.stderr
assert not os.path.exists(os.path.join(repo, ".comment-baseline")), "no baseline on failure"
write(repo, ".comment-ratchet-ignore", "*.foo\n")
r = run(repo, "init")
assert r.returncode == 0, r.stderr
r = run(repo)
assert r.returncode == 0 and "ok (1 comment lines)" in r.stdout, (r.stdout, r.stderr)
write(repo, "d.bar", "z\n")
r = run(repo)
assert r.returncode != 0 and ".bar" in r.stderr and "1 files" in r.stderr, "a new language fails the check: " + r.stderr

repo = new_repo({"src/my file.ts": "// one\n// two\nconst a = 1;\n"})
assert run(repo, "init").returncode == 0
r = run(repo)
assert r.returncode == 0, "path with a space: " + r.stderr

repo = new_repo({
    "a.ts": "// one\nconst a = 1; // two\n", "b.ts": "const b = 2;\n", "c.md": "# Title\n", "logo.png": "x",
    "yarn.lock": "x\n", ".terraform.lock.hcl": "# generated\n", "vendor/v.py": "# vendored\n", "z.foo": "x\n",
    ".comment-ratchet-ignore": "vendor/*\n",
})
r = run(repo, "survey")
assert r.returncode == 0, r.stderr
rows = {}
for line in r.stdout.splitlines():
    cols = line.split()
    if len(cols) == 4 and cols[2].isdigit():
        rows[cols[1]] = (cols[0], int(cols[2]), cols[3])
assert rows[".ts"] == ("counted", 2, "2"), rows
assert rows[".md"][0] == "none" and rows[".png"][0] == "none", rows
assert rows["lockfile"] == ("none", 2, "-"), rows
assert rows[".py"] == ("ignored", 1, "-"), rows
assert rows[".foo"] == ("unknown", 1, "-"), rows
assert ".comment-ratchet-ignore" in r.stdout and "local_rules" in r.stdout, "survey names the ways out for unknown types"


def older(script_text, *edits):
    text = script_text.replace(f"\nversion={VERSION}\n", "\nversion=1\n")
    for old, new in edits:
        assert old in text, old
        text = text.replace(old, new, 1)
    return text


VERSION = int(re.search(r"^version=(\d+)$", SCRIPT, re.M).group(1))
LOCAL = "    .foo) full='^[[:space:]]*;' ;;\n"
CASE = "local_rules() {\n  case $1 in\n"
repo = new_repo({
    "app.ts": "// one\nconst a = 1;\n", "ci.yaml": "# one\n# two\na: 1 # three\n", "x.foo": "; one\nx\n",
    "scripts/comment-ratchet.sh": older(SCRIPT, (CASE, CASE + LOCAL), (".yaml|.yml|", ""), (".md|", ".md|.yaml|.yml|")),
})
assert run(repo, "init", script=os.path.join(repo, "scripts/comment-ratchet.sh")).returncode == 0
with open(os.path.join(repo, ".comment-baseline")) as f:
    assert f.read() == "1 app.ts\n1 x.foo\n", "old script did not count yaml"
commit(repo)
r = run(repo, "upgrade")
assert r.returncode == 0, (r.stdout, r.stderr)
assert ".foo" in r.stdout and "kept" in r.stdout, "upgrade reports the kept local rule: " + r.stdout
assert ".yaml" in r.stdout, "upgrade reports the newly counted type: " + r.stdout
with open(os.path.join(repo, "scripts/comment-ratchet.sh")) as f:
    upgraded = f.read()
assert f"\nversion={VERSION}\n" in upgraded and LOCAL in upgraded, "new script with the local rule"
with open(os.path.join(repo, ".comment-baseline")) as f:
    assert f.read() == "1 app.ts\n3 ci.yaml\n1 x.foo\n"
assert run(repo, script=os.path.join(repo, "scripts/comment-ratchet.sh")).returncode == 0, "upgraded repo passes its check"
commit(repo)
r = run(repo, "upgrade")
assert r.returncode == 0 and "up to date" in r.stdout, r.stdout

repo = new_repo({"ci.yaml": "# one\n", "scripts/comment-ratchet.sh": older(
    SCRIPT, (CASE, CASE + "    .yaml) full='^[[:space:]]*#' ;;\n"))})
assert run(repo, "init", script=os.path.join(repo, "scripts/comment-ratchet.sh")).returncode == 0
commit(repo)
r = run(repo, "upgrade")
assert r.returncode == 0 and "dropped" in r.stdout, (r.stdout, r.stderr)
with open(os.path.join(repo, "scripts/comment-ratchet.sh")) as f:
    assert ".yaml) full" not in f.read()

repo = new_repo({"x.foo": "-- one\nx\n", "scripts/comment-ratchet.sh": older(SCRIPT, ("    .lua)", "    .lua|.foo)"))})
assert run(repo, "init", script=os.path.join(repo, "scripts/comment-ratchet.sh")).returncode == 0
commit(repo)
r = run(repo, "upgrade")
assert r.returncode != 0 and "x.foo" in r.stderr and "local_rules" in r.stderr, (r.stdout, r.stderr)
with open(os.path.join(repo, ".comment-baseline")) as f:
    assert f.read() == "1 x.foo\n", "baseline untouched until the rule is ported"
path = os.path.join(repo, "scripts/comment-ratchet.sh")
with open(path) as f:
    text = f.read().replace(CASE, CASE + "    .foo) full='^[[:space:]]*--' ;;\n", 1)
with open(path, "w") as f:
    f.write(text)
r = run(repo, "rebase", script=path)
assert r.returncode == 0, r.stderr
assert run(repo, script=path).returncode == 0

repo = new_repo({"app.ts": "const a = 1;\n", "scripts/comment-ratchet.sh": older(SCRIPT)})
assert run(repo, "init", script=os.path.join(repo, "scripts/comment-ratchet.sh")).returncode == 0
write(repo, "app.ts", "// new\nconst a = 1;\n")
commit(repo)
r = run(repo, "upgrade")
assert r.returncode != 0 and "app.ts" in r.stderr, (r.stdout, r.stderr)

SCRIPT_SHA = {
    2: "c9a3c28b390d9fad5003a7cf313f3e69b37e9395e6adfe6cd10af07e3521074b",
}
sha = hashlib.sha256(SCRIPT.encode()).hexdigest()
assert SCRIPT_SHA.get(VERSION) == sha, f"comment-ratchet.sh changed: raise version= in it, then record {sha} for it here"

with open(os.path.join(HERE, "SKILL.md")) as f:
    embedded = f.read().split("```bash\n")[-1].split("```")[0]
assert embedded == SCRIPT, "SKILL.md must hold the script verbatim"
print("ok")
