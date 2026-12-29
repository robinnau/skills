#!/usr/bin/env python3
"""PreToolUse hook for Bash: refuses what an agent never does, however the command is written.

Run through bash-guard.sh (registered in hooks.json), which refuses the command when this script fails.
Exit 2 with the reason on stderr refuses the command; exit 0 allows it. Never:
- merge a pull request: gh pr merge, gh api .../pulls/<n>/merge, .../merges, mergePullRequest
- read or write secrets: bw, any word or redirection naming .env or .env.* (not .env.example, .sample, .template)
- deploy: a program named *deploy*, a runner (npm, make, fly, ...) or gh workflow run given a *deploy* word,
  a command prefix in the `deploy:` key (comma-separated) of the config root's docs/agents/work.md, read by
  skills/setup/config.sh like every work.md key; a folder whose key config.sh cannot read refuses every command
- push to the default branch: main, master or <remote>/HEAD, by name, HEAD, @, a bare push from it or to its upstream,
  --all, --mirror, globs, git aliases; a target only known at run time ($VAR, $( ), xargs) is refused
It parses the command like a shell (quotes, $( ), backticks, heredocs, ;, &&, |, subshells) and looks through
eval, sh -c, env, sudo, xargs and other wrappers; a program only known at run time ($GIT, $(which gh))
is checked as git and as gh; a command it cannot parse is refused. A script file the
command runs is not read. Port of software-factory's cockpit/server/command.ts. Check: python3 test_bash_guard.py.
"""
import json, os, re, shlex, subprocess, sys


class Refused(Exception):
    pass


class ParseError(Exception):
    pass


def refuse(rule, detail):
    raise Refused(f"{detail} (never: {rule})")


class Cmd:
    def __init__(self):
        self.words, self.files, self.stdin, self.sub = [], [], "", False


OPS = re.compile(r"(<<<|<<-|<<|&>>|&>|>>|>&|<&|<>|>\||<|>)")


class Parser:
    def __init__(self, s, nested):
        self.s, self.i, self.nested, self.cmds, self.heredocs = s, 0, nested, [], []

    def at(self, k):
        return self.s[k] if k < len(self.s) else ""

    def quoted(self, end):
        s, out = self.s, ""
        while self.i < len(s):
            c = s[self.i]
            if end and c == end:
                self.i += 1
                return out
            if c == "\\":
                n = self.at(self.i + 1)
                out += "" if n == "\n" else n if n and n in '$`"\\' else c + n
                self.i += 2
            elif c == "`":
                self.i += 1
                self.list("`", True)
                out += "…"
            elif c == "$" and self.at(self.i + 1) == "(":
                self.i += 2
                self.list(")", True)
                out += "…"
            else:
                out += c
                self.i += 1
        if end:
            raise ParseError("unbalanced quote")
        return out

    def read_heredocs(self):
        s = self.s
        docs, self.heredocs = self.heredocs, []
        for delim, was_quoted, strip, cmd in docs:
            lines = []
            while self.i < len(s):
                nl = s.find("\n", self.i)
                end = len(s) if nl < 0 else nl
                line = s[self.i:end]
                self.i = end + 1
                if (line.lstrip("\t") if strip else line) == delim:
                    break
                lines.append(line)
            self.i = min(self.i, len(s))
            body = "\n".join(lines)
            cmd.stdin += body + "\n"
            if not was_quoted:
                self.cmds.extend(parse(body, heredoc_body=True))

    def list(self, until, nested=False):
        s = self.s
        st = {"cmd": Cmd(), "word": None, "role": "word", "strip": False, "quoted": False, "depth": 0}

        def add(t):
            st["word"] = (st["word"] or "") + t

        def end_word():
            word = st["word"]
            if word is None:
                return
            role, cmd = st["role"], st["cmd"]
            if role == "file":
                cmd.files.append(word)
            elif role == "herestring":
                cmd.stdin += word + "\n"
            elif role == "heredoc":
                self.heredocs.append((word, st["quoted"], st["strip"], cmd))
            else:
                cmd.words.append(word)
            st.update(word=None, role="word", quoted=False)

        def end_cmd():
            end_word()
            if st["role"] != "word":
                raise ParseError("a redirection without its target")
            cmd = st["cmd"]
            if cmd.words or cmd.files:
                cmd.sub = nested or self.nested or st["depth"] > 0
                self.cmds.append(cmd)
            st["cmd"] = Cmd()

        while self.i < len(s):
            c, n = s[self.i], self.at(self.i + 1)
            if until and c == until and (until == "`" or st["depth"] == 0):
                self.i += 1
                end_cmd()
                return
            if c in " \t":
                end_word()
                self.i += 1
            elif c == "\n":
                end_cmd()
                self.i += 1
                self.read_heredocs()
            elif c == "#" and st["word"] is None:
                while self.i < len(s) and s[self.i] != "\n":
                    self.i += 1
            elif c == "\\":
                if n != "\n":
                    add(n)
                self.i += 2
            elif c == "'":
                end = s.find("'", self.i + 1)
                if end < 0:
                    raise ParseError("unbalanced quote")
                add(s[self.i + 1:end])
                st["quoted"] = True
                self.i = end + 1
            elif c == '"':
                self.i += 1
                add(self.quoted('"'))
                st["quoted"] = True
            elif c == "`":
                self.i += 1
                self.list("`", True)
                add("…")
            elif c in "$<>" and n == "(":
                self.i += 2
                self.list(")", True)
                add("…")
            elif c in "<>" or (c == "&" and n == ">"):
                if st["word"] is not None and st["word"].isdigit():
                    st["word"] = None
                end_word()
                op = OPS.match(s, self.i).group(1)
                self.i += len(op)
                st["role"] = "herestring" if op == "<<<" else "heredoc" if op.startswith("<<") else "file"
                st["strip"] = op == "<<-"
            elif c == "(":
                end_cmd()
                st["depth"] += 1
                self.i += 1
            elif c == ")":
                if not st["depth"]:
                    raise ParseError("unbalanced parenthesis")
                end_cmd()
                st["depth"] -= 1
                self.i += 1
            elif c in ";&|":
                end_cmd()
                self.i += 1
            else:
                add(c)
                self.i += 1
        if until:
            raise ParseError(f"no closing {until}")
        if st["depth"]:
            raise ParseError("unbalanced parenthesis")
        end_cmd()


def parse(s, heredoc_body=False):
    p = Parser(s, heredoc_body)
    if heredoc_body:
        p.quoted("")
    else:
        p.list("")
    return p.cmds


ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\+?=")
KEYWORDS = {"!", "{", "}", "if", "then", "else", "elif", "fi", "do", "done", "while", "until", "esac"}
WRAPPERS = {
    "env": (["-u", "--unset", "-C", "--chdir", "-S", "--split-string"], 0),
    "command": ([], 0),
    "builtin": ([], 0),
    "exec": (["-a"], 0),
    "nohup": ([], 0),
    "time": (["-f", "-o"], 0),
    "nice": (["-n"], 0),
    "timeout": (["-s", "--signal", "-k", "--kill-after"], 1),
    "sudo": (["-u", "-g", "-h", "-p", "-C", "-D", "-U", "-r", "-t"], 0),
    "xargs": (["-I", "-L", "-n", "-P", "-s", "-E", "-d", "-a"], 0),
    "source": ([], 0),
    ".": ([], 0),
}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
SHELL_VALUED = ["-o", "+o", "-O", "+O", "--rcfile", "--init-file"]
RUNTIME = re.compile(r"[$`…]")


def past_options(words, at, valued=(), plus=False):
    while at < len(words) and (words[at].startswith("-") or (plus and words[at].startswith("+"))):
        option = words[at]
        at += 1
        if option in ("--", "-"):
            break
        if option in valued:
            at += 1
    return at


def scan(command, ctx, depth=0):
    if depth > 10:
        raise ParseError("nested too deep")
    for cmd in parse(command):
        secret(cmd)
        layers(cmd, ctx, depth)


def layers(cmd, ctx, depth):
    words, appended = cmd.words, False
    while True:
        at = 0
        while at < len(words) and (ASSIGNMENT.match(words[at]) or words[at] in KEYWORDS):
            at += 1
        words = words[at:]
        if not words:
            return
        check(words, ctx, depth, appended)
        program = os.path.basename(words[0])
        if program in ("cd", "pushd"):
            change_dir(ctx, words[1:], cmd.sub)
            return
        if program == "eval":
            return scan(" ".join(words[1:]), ctx, depth + 1)
        if program in WRAPPERS:
            valued, skip = WRAPPERS[program]
            at = past_options(words, 1, valued)
            opts = words[1:at]
            split = next((k for k, o in enumerate(opts) if o in ("-S", "--split-string")), -1)
            if program == "env" and split >= 0:
                return scan(" ".join(words[split + 2:]), ctx, depth + 1)
            appended = appended or program == "xargs"
            words = words[at + skip:]
            continue
        if program in SHELLS:
            at = past_options(words, 1, SHELL_VALUED, True)
            if any(re.match(r"^-[a-zA-Z]*c", o) for o in words[1:at]):
                if at < len(words):
                    scan(words[at], {"dirs": list(ctx["dirs"])}, depth + 1)
                return
            if at < len(words):
                words = words[at:]
                continue
            if cmd.stdin:
                scan(cmd.stdin, {"dirs": list(ctx["dirs"])}, depth + 1)
            return
        return


def join_dir(base, target):
    if base is None or target is None or RUNTIME.search(target):
        return None
    path = os.path.normpath(os.path.join(base, os.path.expanduser(target)))
    return path if os.path.isdir(path) else None


def change_dir(ctx, args, sub):
    args = [a for a in args if a not in ("-L", "-P", "-e", "-@")]
    target = None if args[:1] == ["-"] else (args[0] if args else "~")
    new = [join_dir(d, target) for d in ctx["dirs"]]
    ctx["dirs"] = ctx["dirs"] + new if sub else new


def git_out(d, *args):
    p = subprocess.run(["git", "-C", d, *args], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else ""


EXAMPLES = {".env.example", ".env.sample", ".env.template"}
RUNNERS = {"npm", "pnpm", "yarn", "bun", "npx", "pnpx", "bunx", "make", "just", "task", "mise", "rake",
           "fly", "flyctl", "firebase", "netlify", "vercel", "wrangler", "serverless", "sls", "cdk",
           "gcloud", "az", "aws", "eb", "heroku", "kamal", "cap", "dokku"}
GH_VALUED = ["-R", "--repo", "--hostname"]
GIT_VALUED = ["-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env"]


def secret(cmd):
    for word in cmd.words + cmd.files:
        name = os.path.basename(word.split("=")[-1])
        if (name == ".env" or name.startswith(".env.")) and name not in EXAMPLES:
            refuse("read or write secrets", f"it names the secrets file {word}")


def check(words, ctx, depth, appended):
    if RUNTIME.search(words[0]):
        for program in ("git", "gh"):
            check([program] + words[1:], ctx, depth, appended)
        return
    name = os.path.basename(words[0])
    if name == "bw":
        refuse("read or write secrets", "bw is the Bitwarden CLI")
    if name == "gh":
        check_gh(words)
    if name == "git":
        check_git(words, ctx, depth, appended)
    if "deploy" in name.lower():
        refuse("deploy", f"{words[0]} is a deploy command")
    if name in RUNNERS and any("deploy" in w.lower() for w in words[1:]):
        refuse("deploy", f"{name} {' '.join(words[1:])} runs a deploy")
    for d in ctx["dirs"]:
        for prefix in deploy_prefixes(d) if d else []:
            if starts_with(words, prefix.split()):
                refuse("deploy", f"`{prefix}` is a deploy command in the deploy: key of docs/agents/work.md ({d})")


def check_gh(words):
    rest, sub, at = words[1:], [], 0
    while len(sub) < 2:
        at = past_options(rest, at, GH_VALUED)
        if at >= len(rest):
            break
        sub.append(rest[at])
        at += 1
    rest = rest[at:]
    if sub == ["pr", "merge"]:
        refuse("merge a pull request", "gh pr merge merges a pull request")
    if sub[:1] == ["api"]:
        for w in sub + rest:
            if re.search(r"/pulls/[^/]+/merge$|/merges$", w) or "mergePullRequest" in w:
                refuse("merge a pull request", f"gh api {w} merges")
    if sub == ["workflow", "run"] and any("deploy" in w.lower() for w in rest):
        refuse("deploy", f"gh workflow run {' '.join(rest)} runs a deploy")


def check_git(words, ctx, depth, appended):
    dirs, at = list(ctx["dirs"]), 1
    while at < len(words) and words[at].startswith("-"):
        option = words[at]
        at += 1
        if option == "-C":
            target = words[at] if at < len(words) else None
            dirs = [join_dir(d, target) for d in dirs]
            at += 1
        elif option in GIT_VALUED:
            at += 1
    if at >= len(words):
        return
    sub, rest = words[at], words[at + 1:]
    if sub == "push":
        return check_push(rest, dirs, appended)
    if depth > 10:
        raise ParseError("nested too deep")
    for d in dirs:
        alias = git_out(d, "config", "--get", f"alias.{sub}") if d else ""
        if alias.startswith("!"):
            scan(alias[1:] + "".join(" " + shlex.quote(w) for w in rest), {"dirs": [d]}, depth + 1)
        elif alias:
            check(["git"] + shlex.split(alias) + rest, {"dirs": [d]}, depth + 1, appended)


PUSH = "push to the default branch"
PUSH_VALUED = {"--repo", "-o", "--push-option", "--receive-pack", "--exec"}


def check_push(args, dirs, appended):
    if appended:
        refuse(PUSH, "git push gets its targets from xargs, so they are only known at run time")
    positional, delete, tags, k = [], False, False, 0
    while k < len(args):
        a = args[k]
        k += 1
        if a == "--":
            positional += args[k:]
            break
        if a.startswith("-") and len(a) > 1:
            if a in ("--all", "--mirror", "--branches"):
                refuse(PUSH, f"git push {a} pushes every branch")
            if a == "--delete" or re.match(r"^-[a-zA-Z]*d[a-zA-Z]*$", a):
                delete = True
            tags = tags or a == "--tags"
            if a in PUSH_VALUED:
                k += 1
            continue
        positional.append(a)
    for a in positional:
        if RUNTIME.search(a):
            refuse(PUSH, f"the push target {a} is only known at run time")
    remote, refspecs = (positional[0] if positional else None), positional[1:]
    for d in dirs:
        protected = default_branches(d, remote)
        specs, bare = refspecs, False
        if not specs and not delete and not tags:
            if d and git_out(d, "config", "push.default") == "matching":
                refuse(PUSH, "push.default is matching, so a bare git push pushes every branch")
            configured = git_out(d, "config", "--get-all", f"remote.{remote or 'origin'}.push") if d else ""
            specs, bare = (configured.splitlines() or ["HEAD"]), not configured
        for spec in specs:
            spec = spec[1:] if spec.startswith("+") else spec
            if spec in ("", ":") or "*" in spec:
                refuse(PUSH, f"the refspec {spec or ':'} pushes every matching branch")
            src, _, dst = spec.partition(":")
            dst = dst or src
            if dst in ("HEAD", "@"):
                if d is None:
                    refuse(PUSH, "git push runs in a directory only known at run time")
                dst = git_out(d, "symbolic-ref", "--short", "-q", "HEAD")
            if dst.startswith("refs/heads/"):
                dst = dst[len("refs/heads/"):]
            if dst in protected:
                refuse(PUSH, f"git push targets {dst}, a default branch")
            if bare and dst:
                upstream = git_out(d, "config", f"branch.{dst}.merge")
                upstream = upstream[len("refs/heads/"):] if upstream.startswith("refs/heads/") else upstream
                if upstream in protected:
                    refuse(PUSH, f"git push sends {dst} to its upstream {upstream}, a default branch")


def default_branches(d, remote):
    names = {"main", "master"}
    if d:
        name = remote if remote and re.match(r"^[\w.-]+$", remote) else "origin"
        head = git_out(d, "symbolic-ref", "--short", "-q", f"refs/remotes/{name}/HEAD")
        if head.startswith(name + "/"):
            names.add(head[len(name) + 1:])
    return names


CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "setup", "config.sh")
DEPLOY_CACHE = {}


def deploy_prefixes(d):
    """The comma-separated prefixes of `config.sh key deploy` for directory d; none without a config root.
    config.sh failing (e.g. d unreadable) leaves the key unknown, so the command is refused."""
    if not os.path.isdir(d):
        return []
    if d not in DEPLOY_CACHE:
        p = subprocess.run(["/bin/bash", CONFIG, "key", "deploy", d], capture_output=True, text=True)
        if p.returncode != 0:
            refuse("deploy", f"the deploy: key for {d} could not be read, so it is unknown "
                             f"(config.sh: {(p.stdout + p.stderr).strip()})")
        out = p.stdout.strip()
        DEPLOY_CACHE[d] = [] if out.startswith("none:") else [x.strip() for x in out.split(",") if x.strip()]
    return DEPLOY_CACHE[d]


def starts_with(words, prefix):
    if not prefix or len(words) < len(prefix):
        return False
    bare = lambda w: w[2:] if w.startswith("./") else w
    program = bare(words[0]) == bare(prefix[0]) or os.path.basename(words[0]) == prefix[0]
    return program and words[1:len(prefix)] == prefix[1:]


def main():
    call = json.load(sys.stdin)
    command = call.get("tool_input", {}).get("command", "")
    cwd = call.get("cwd") or os.getcwd()
    try:
        scan(command, {"dirs": [cwd]})
    except Refused as e:
        print(f"bash guard: refused: {e}. Ask the user to run it.", file=sys.stderr)
        sys.exit(2)
    except ParseError as e:
        print(f"bash guard: refused: the command could not be parsed ({e}).", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
