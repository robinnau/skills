#!/usr/bin/env python3
"""PreToolUse hook for Write|Edit: denies wiki writes that break the shape of the wiki pages.

Registered by the plugin's hooks/hooks.json. Exit 2 with the reason on stderr denies the call; exit 0 allows it.
Checks only files inside the wiki folder of the written file's repo (where.sh: the config root's `wiki:` key);
no `wiki:` key, or a file outside that folder → allowed; on a case-insensitive filesystem the folder matches in any
case. Checks the file as it would be after the call: the wiki is flat (pages in the folder, old ones in Archive/),
secrets, a page's `# Title` line, no new heading after the start page's `## Pages`, no new `## Now` / `## Open` (open
work lives on the tickets). Rules that only deny what the call adds leave a page's existing content editable.
Check: python3 test_wiki_guard.py.
"""
import json, os, re, subprocess, sys


def nearest_folder_with_letters(path):
    while os.path.basename(path) == os.path.basename(path).swapcase() and os.path.dirname(path) != path:
        path = os.path.dirname(path)
    return path


def case_insensitive_fs(path):
    probe = nearest_folder_with_letters(path)
    other = os.path.join(os.path.dirname(probe), os.path.basename(probe).swapcase())
    return other != probe and os.path.exists(other) and os.path.samefile(other, probe)


call = json.load(sys.stdin)
args = call.get("tool_input", {})
if not args.get("file_path"):
    sys.exit(0)
path = os.path.realpath(args["file_path"])
d = os.path.dirname(path)
while not os.path.isdir(d):
    d = os.path.dirname(d)
where = os.path.join(os.path.dirname(os.path.abspath(__file__)), "where.sh")
out = subprocess.run([where, d], capture_output=True, text=True).stdout
info = dict(l.split(": ", 1) for l in out.splitlines() if l.startswith(("root: ", "dir: ", "start: ")))
if "dir" not in info:
    sys.exit(0)
wiki = os.path.realpath(info["dir"])
fold = str.casefold if case_insensitive_fs(os.path.realpath(info["root"])) else str
n = len(wiki.split(os.sep))
if [fold(c) for c in path.split(os.sep)[:n]] != [fold(c) for c in wiki.split(os.sep)] or path.count(os.sep) < n:
    sys.exit(0)
rel = os.sep.join(path.split(os.sep)[n:])


def deny(reason):
    print(f"wiki guard: {rel}: {reason}. Wiki rules: {info['root']}/docs/agents/work.md § Wiki", file=sys.stderr)
    sys.exit(2)


parts = rel.split(os.sep)
if len(parts) > 1 and fold(parts[0]) != fold("Archive"):
    deny("the wiki is flat; pages go directly in the wiki folder, old pages in Archive/")

if os.path.isdir(path):
    sys.exit(0)
old = open(path, encoding="utf-8", errors="replace").read() if os.path.exists(path) else ""
if call.get("tool_name") == "Write":
    new = args.get("content", "")
else:
    a, b = args.get("old_string", ""), args.get("new_string", "")
    new = old.replace(a, b) if args.get("replace_all") else old.replace(a, b, 1)

SECRETS = [
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"\b(sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|xox[abp]-[A-Za-z0-9-]{10,})",
    r"(AccountKey|SharedAccessKey|client_secret)\s*=\s*[^\s;]{8,}",
    r"(?i)\b(password|passwort|passcode|secret|api[_-]?key|token)\b\s*[:=]\s*(?=\S*\d)(?=\S*[a-z])\S{8,}",
]
for p in SECRETS:
    if re.search(p, new) and not re.search(p, old):
        deny("adds something that looks like a secret; link to where it lives instead")

if len(parts) > 1:
    sys.exit(0)
if not re.search(r"(?m)^# \S", new):
    deny("a wiki page needs a '# Title' line")
state = lambda s: set(re.findall(r"(?m)^## (?:Now|Open)$", s))
if state(new) - state(old):
    deny("no ## Now / ## Open on wiki pages; open work and state live on the tickets")
if fold(path) == fold(os.path.join(wiki, os.path.basename(info["start"]))):
    after = lambda s: re.findall(r"(?m)^#.*", s.split("\n## Pages\n", 1)[1]) if "\n## Pages\n" in s else []
    if set(after(new)) - set(after(old)):
        deny("a start page ends with ## Pages; put that content on a topic page")
