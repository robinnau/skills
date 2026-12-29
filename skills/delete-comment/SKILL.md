---
name: delete-comment
description: Delete a repo's code comments and ratchet their count so it only drops. Each comment is sorted as usage, stale, excuse, decision record or tautology, then moved into --help, filed as an issue, moved into the decision log, or deleted. Use when the user types /delete-comment or asks to clean up, ban or ratchet code comments.
argument-hint: "[folder or glob that limits the run]"
---

# Delete comment

A **comment** is a line the ratchet counts: `bash scripts/comment-ratchet.sh list <file>` prints a file's comments with their line numbers. The **ratchet** is that script plus the baseline `.comment-baseline` in the repo root: a check fails when a file holds more comments than its baseline line allows, or when a tracked file has a type the script does not know; `update` lowers the baseline. `--help` prints its modes.

Code says what it does. A reason worth keeping moves to where the repo keeps reasons, a hack becomes an issue, and everything else goes. Config that can hold comments (YAML, Terraform, `.gitignore`, `tsconfig.json`, ...) counts like code; prose, data and binaries are not counted.

## 1. Ratchet

`R` is `scripts/comment-ratchet.sh` in the repo root. `S` is `comment-ratchet.sh` in this skill's folder, the same text as the block at the end of this file. Comment rules have one home: S, kept in the repo `robinnau/skills`. A repo adds its own only in R's `local_rules`, and every such rule goes upstream as an issue.

1. Bring R to S's version:
   - `.comment-baseline` exists → `bash S upgrade`. It replaces an older R with S, keeps R's `local_rules` (drops the ones S now has built in), and rewrites the baseline so a type counted for the first time starts at today's count. Keep its output for the report. It prints `up to date` when R is current.
     - It stops because the old R counted a type S has no rule for → copy that rule from `git show HEAD:scripts/comment-ratchet.sh` into `local_rules` as in 3, then `bash R rebase`.
     - It stops because the repo already failed its old check → report the files it names and end the run.
   - Else → write S to R and make it executable.
2. **Survey**: `bash R survey` prints one row per file type: its kind, number of files, counted comment lines. Kinds: `counted` (a rule exists), `none` (the script lists the type as free of comments), `ignored` (`.comment-ratchet-ignore` matches), `unknown`. Act on every row:
   - Paths whose counted lines no deletion can reach: third-party or generated code (`vendor/*`, migrations, build output), documents written as HTML, fixture-heavy files (see Limits) → one glob line each in `.comment-ratchet-ignore`. Lines starting with `#` there are notes.
   - `unknown`, holding code or config that can carry comments → a local rule, step 3.
   - `unknown`, free of comments by nature (data, prose, binary) → `*<type>` in `.comment-ratchet-ignore`, and note an upstream issue `delete-comment: list <type> as free of comments` for step 4.
   Run the survey again until no `unknown` row is left.
3. **Local rule**: one line per type above `*) return 1 ;;` in R's `local_rules`, in the form `--help` shows; S's `builtin_rule` holds patterns to copy. Pick one real file of that type with comments and read it beside `bash R list <file>`: the rule is proven when the list holds every comment line and no code line. Then note an upstream issue for step 4, titled `delete-comment: comment rule for <type>`: the rule line, what the type is (language, tool), the proof (file kind, lines listed of lines in the file), and any comment shape the rule misses.
4. Baseline:
   - New ratchet → `bash R init`.
   - Upgraded or existing ratchet → `bash R rebase`. It compares with the committed R and baseline, so it counts what step 3 added as new, and it is safe to rerun.
5. New ratchet → wire `bash scripts/comment-ratchet.sh` into the entry point the repo already runs before a merge: its lint script, test script, pre-commit hook or CI workflow, the first that exists. The script needs git, so it can't run inside a Docker build whose context excludes `.git`; use a CI step on the checkout instead. Nothing exists → say so in the report.

The ratchet reads tracked files only: `git add` a new file before a check, or its comments go uncounted.

Limits: the script counts by the shape of a line and types a file by its last extension.

- Counted though no comment: a line starting with the comment marker inside a heredoc, a Python multi-line string or an HCL heredoc (a Markdown list `* item` there too); a CSS selector line starting with `* {`; a ` #` or ` //` after whitespace inside a quoted YAML, TOML or HCL string. A few such lines stay in the baseline; a file full of them goes into `.comment-ratchet-ignore`.
- Missed: a trailing comment in a shell script, Dockerfile, SQL file or `.gitignore`-style file; a Lua trailing `--` without a space before it; a shell comment inside a Jenkinsfile `sh` block; continuation lines of a `/* … */`, `<!-- … -->`, `<# … #>` or `--[[ … ]]` block that do not start with a marker; comments in Markdown and in `.txt` files such as `requirements.txt`. Step 2 finds those by reading the file.
- Wrong rule: a type whose extension several formats share is counted by the common one: `.config` as XML, `.conf` as `#`, `.base` as YAML, `.json` as JSON with `//` comments. A file in another format there goes into `.comment-ratchet-ignore` or gets a local rule.
- A template without an inner extension (`pdf.template`) is typed by its suffix and lands in `unknown`; `x.js.tftpl` counts as `.js`.

`bash R` prints `ok (<n> comment lines)`. That `<n>` is **before**.

**Done when:** the survey shows no `unknown` row, every local rule is proven and noted for step 4, `bash R` passes, the entry point runs it, and you hold **before**.

## 2. Sort and act

Scope: every file in `.comment-baseline`; with `$ARGUMENTS`, only the files under that folder or matching that glob. For each file run `bash R list <file>` and read the code around every line it prints. Give each comment the first **kind** that fits, and act:

| Kind | The comment… | Act |
| --- | --- | --- |
| Usage | is a script's or module's header: how to call it, what it prints, its exit codes | Move what is true today into its `-h`/`--help` output (add the option when missing), or into the doc that tells callers to run it. Delete the comment. |
| Stale | names code or behaviour that no longer exists | Delete. |
| Excuse | justifies a hack, shortcut or known limit a change could remove (`TODO`, `FIXME`, "for now", "workaround", "until …") | Note it for step 4. Delete the comment. |
| Decision record | holds a why the code cannot show: a trade-off, a rejected alternative, a constraint, a quirk of an outside system | Note it for step 3. Delete the comment. |
| Tautology | repeats what the code beside it shows | Delete. |

- Code that reads unclear without its comment gets a better name or an extracted, well-named function, then loses the comment. Behaviour stays the same.
- Tool directives (shebang, `noqa`, `eslint-disable`, `@ts-expect-error`, `#pragma`, `///` docs in C# and Swift, `swift-tools-version`, `tflint-ignore`, `yaml-language-server:`, Python docstrings) stay; the ratchet does not count them.
- A comment you cannot resolve safely in this run stays, with its reason in the report. The baseline covers it.
- In a repo with more than a few hundred comments, give each top-level area to a subagent that sorts, deletes and returns its decision records and excuses as lists. Steps 3 and 4 stay in the main session, so related notes from different areas group into one record or one issue.

Run the repo's checks (tests, else lint) after each area. A failing test means a deletion took more than a comment: restore that line.

**Done when:** every comment in scope has a kind and is deleted, moved, noted for step 3 or 4, or named as kept with its reason; the checks pass.

## 3. Decision records

Decisions go where the repo keeps them: an existing decision log first (`docs/adr/`, `docs/decisions/`, a decisions file the README or `CLAUDE.md` names), in its own format. Without one, create `docs/adr/` with files `NNNN-<slug>.md`: a title that states the decision, then one to three sentences on context, decision and why. Add a `Consequences` list only for effects a reader would not expect.

- Group by topic: twenty comments about one rule are one record.
- Write only what the comments and the code state. A why you would have to guess stays out.

**Done when:** every noted decision record is in the log.

## 4. Issues

Two sets: excuses from step 2 go to this repo; rule issues from step 1 go to `robinnau/skills`, where the rules live.

One excuse issue per fix: the same limit in two places is one issue; two fixes in one file are two. Write each about behaviour: what works once fixed, what the code does today and where, and the fix idea when the comment gave one.

- `gh auth status` succeeds → read three recent issues of each target (`gh issue list --limit 3`, `gh issue view <n>`; `--repo robinnau/skills` for the rule issues) for their style, then ask the user once, showing every title of both sets with its target, before filing them with `gh issue create --title … --body …`. Excuses need this repo's `origin` on GitHub; without it they go to the report.
- Otherwise, or for each issue the user declines → file nothing; the report lists its title, body and target.

**Done when:** every noted excuse and rule issue is filed or listed.

## 5. Lock in

1. A line in the repo's `CLAUDE.md`, README or contribution guide that asks for comments is rewritten: code carries no comments, the ratchet fails a rise, usage lives in `--help`, a why goes into the decision log.
2. Run the repo's checks.
3. `bash R update` lowers the baseline. Its last line names **after**.
4. Commit by concern: deletions per area, decision records, the ratchet with its wiring and baseline. Don't push unless the user asks.

**Done when:** `bash R` prints `ok (<after> comment lines)` and the work is committed.

## 6. Report

Start with comment lines **before** → **after**. Then: the ratchet's version change and each type counted for the first time with its count; local rules kept, dropped or added; ignore lines added; count per kind; issues filed or listed, with links; decision records written; comments kept, grouped by reason; anything you could not fix, with its cause.

## The script

```bash
#!/usr/bin/env bash
version=2
print_help() {
  cat <<'HELP'
Comment ratchet: no tracked file may hold more comment lines than the baseline allows.
  comment-ratchet.sh          check; fails when a file's count rises above its baseline
                              or when a tracked file has a type the script does not know
  comment-ratchet.sh init     write the baseline from today's counts (first setup only)
  comment-ratchet.sh update   check, then rewrite the baseline to today's counts (only lowers it)
  comment-ratchet.sh list F   print the counted comment lines of file F with line numbers
  comment-ratchet.sh survey   per file type: kind, number of files, counted comment lines
  NEW/comment-ratchet.sh upgrade
                              run a newer copy of this script inside the repo: it replaces
                              scripts/comment-ratchet.sh, keeps its local_rules, then rebases
  comment-ratchet.sh rebase   rewrite the baseline to today's counts after a rule change; the
                              old script and baseline are the committed ones (HEAD)
Run from anywhere inside the repo. The baseline is .comment-baseline in the repo root
(lines "<count> <path>"); a file missing from it is allowed zero comments.
Every tracked file is counted, not counted on purpose, or unknown:
  counted   its type has a comment rule
  none      its type holds no comments or is not code (Markdown, images, lock files, ...)
  ignored   a line of .comment-ratchet-ignore (shell globs) matches its path
  unknown   anything else; the check fails until the type gets a rule or an ignore line
A type is the file's extension (.ts), a known name (Dockerfile, CODEOWNERS), the interpreter
of an extensionless script (#!bash), or the name itself. Template suffixes (.tftpl, .tpl,
.template, .example, .sample, .dist, .j2) take the type of the name before them.
Rules this repo adds go into local_rules at the top of this script, one line per type:
    .ext) full='<regex of a whole comment line>'; trailing='<regex of a trailing one>' ;;
upgrade keeps them, and drops one once the script has its own rule for that type.
Tool directives (shebang, noqa, eslint-, @ts-, shellcheck, C# ///, ...) are not counted.
A line of a heredoc that starts with the comment marker is counted like any other line.
HELP
}
case ${1:-} in -h|--help) print_help; exit 0 ;; esac
set -eu
self="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
cd "$(git rev-parse --show-toplevel)"
baseline=.comment-baseline
ignore=.comment-ratchet-ignore
script=scripts/comment-ratchet.sh

local_rules() {
  case $1 in
    *) return 1 ;;
  esac
}

allowed='^[0-9]+:#!|noqa|type: ?ignore|pylint:|pyright:|fmt: ?(off|on|skip)|eslint-|@ts-|prettier-ignore|istanbul |c8 ignore|v8 ignore|biome-ignore|shellcheck |ReSharper |pragma |#(nullable|region|endregion|if|else|elif|endif|define)|^[0-9]+:[[:space:]]*///|SPDX-License|syntax=|swift-tools-version|swiftlint:|tflint-ignore|checkov:skip|tfsec:ignore|trivy:ignore|yamllint |yaml-language-server:|hadolint |#Requires'

hash='^[[:space:]]*#'
c_full='^[[:space:]]*(//|/\*|\{/\*|\*[[:space:]/]|\*$)'

builtin_rule() {
  trailing=
  case $1 in
    .py|'#!python'*) full=$hash; trailing='[^[:space:]][[:space:]]+#[[:space:]]' ;;
    .yaml|.yml|.base|.toml) full=$hash; trailing='[^[:space:]][[:space:]]+#' ;;
    .sh|.bash|.zsh|.envrc|'#!sh'|'#!bash'|'#!zsh'|'#!dash'|'#!ksh'|Dockerfile|.env|.gitignore|.gitattributes|.dockerignore|.prettierignore|.worktreeinclude|.browserslistrc|.prettierrc|CODEOWNERS)
      full=$hash ;;
    .npmrc|.service|.timer|.socket|.mount|.target) full='^[[:space:]]*[#;]' ;;
    .conf) full=$hash; trailing=';[[:space:]]*#' ;;
    .ps1|.psm1) full='^[[:space:]]*(#|<#)' ;;
    .tf|.tfvars|.hcl) full='^[[:space:]]*(#|//|/\*|\*[[:space:]/]|\*$)'; trailing='[^[:space:]][[:space:]]+(#|//|/\*)' ;;
    .ts|.tsx|.js|.jsx|.mjs|.cjs|'#!node'|.cs|.tt|.typedid|.groovy|Jenkinsfile|.css|.scss)
      full=$c_full; trailing='([];,){}][[:space:]]*//[[:space:]]|[>)][[:space:]]*\{/\*)' ;;
    .swift) full='^[[:space:]]*(//|/\*|\*[[:space:]/]|\*$)'; trailing='[^[:space:]][[:space:]]+//[[:space:]]' ;;
    .json) full='^[[:space:]]*(//|/\*)' ;;
    .html|.htm|.svg|.xml|.xaml|.xslt|.csproj|.fsproj|.sqlproj|.props|.targets|.pubxml|.slnx|.resx|.config|.plist|.vue|.svelte)
      full='^[[:space:]]*<!--'; trailing='>[[:space:]]*<!--' ;;
    .sql) full='^[[:space:]]*--' ;;
    .lua) full='^[[:space:]]*--'; trailing='[^[:space:]-][[:space:]]+--' ;;
    *) return 1 ;;
  esac
}

no_comments() {
  case $1 in
    .md|.mdx|.markdown|.adoc|.rst|.txt|.csv|.tsv|.jsonl|.ndjson|.webmanifest|.map|.gitkeep|.keep|.nojekyll|lockfile|.comment-baseline|.comment-ratchet-ignore|LICENSE|LICENCE|COPYING|NOTICE) return 0 ;;
    .png|.jpg|.jpeg|.gif|.ico|.icns|.bmp|.webp|.avif|.tif|.tiff|.heic|.psd|.eot|.ttf|.otf|.woff|.woff2) return 0 ;;
    .pdf|.doc|.docx|.dotx|.xls|.xlsx|.ppt|.pptx|.potx|.odt|.ods|.odp) return 0 ;;
    .zip|.gz|.tgz|.tar|.7z|.jar|.nupkg|.dll|.exe|.so|.dylib|.a|.o|.class|.pyc|.wasm|.mp3|.mp4|.mov|.wav|.webm|.ogg) return 0 ;;
    *) return 1 ;;
  esac
}

ftype() {
  local f=$1 b=${1##*/} x line i
  case $b in
    Dockerfile|Dockerfile.*|*.dockerfile|*.Dockerfile|Containerfile) t=Dockerfile; return ;;
    Jenkinsfile|Jenkinsfile.*) t=Jenkinsfile; return ;;
    *.lock|*.lock.hcl|*-lock.json|*-lock.yaml|go.sum) t=lockfile; return ;;
    *.tftpl|*.tpl|*.template|*.example|*.sample|*.dist|*.j2) x=${b%.*}; case $x in *.*) b=$x ;; esac ;;
  esac
  case $b in
    *.*) t=".${b##*.}"; case $t in *[A-Z]*) t=$(printf '%s' "$t" | tr '[:upper:]' '[:lower:]') ;; esac ;;
    *)
      line=
      IFS= read -r line < "$f" 2>/dev/null || true
      case $line in
        '#!'*)
          set -f
          # shellcheck disable=SC2086
          set -- ${line#??}
          set +f
          i=${1:-}; i=${i##*/}
          if [ "$i" = env ]; then
            shift
            while [ $# -gt 0 ]; do case $1 in -*) shift ;; *) break ;; esac; done
            i=${1:-}; i=${i##*/}
          fi
          t="#!$i" ;;
        *) t=$b ;;
      esac ;;
  esac
}

ignore_pats=
[ ! -f "$ignore" ] || ignore_pats=$(grep -vE '^(#|[[:space:]]*$)' "$ignore" || true)
ignored() {
  [ -n "$ignore_pats" ] || return 1
  while IFS= read -r pat; do
    # shellcheck disable=SC2254
    case $1 in $pat) return 0 ;; esac
  done <<< "$ignore_pats"
  return 1
}

rule() { trailing=; local_rules "$1" || builtin_rule "$1"; }

count_lines() {
  grep -nE "${full}${trailing:+|$trailing}" "$1" 2>/dev/null | grep -vE "$allowed" || true
}

scan() {
  git -c core.quotePath=false ls-files | while IFS= read -r f; do
    [ -f "$f" ] || continue
    ftype "$f"
    if ignored "$f"; then
      printf 'ignored\t%s\t0\t%s\n' "$t" "$f"
    elif rule "$t"; then
      printf 'counted\t%s\t%s\t%s\n' "$t" "$(count_lines "$f" | wc -l | tr -d ' ')" "$f"
    elif no_comments "$t"; then
      printf 'none\t%s\t0\t%s\n' "$t" "$f"
    else
      printf 'unknown\t%s\t0\t%s\n' "$t" "$f"
    fi
  done
}

unknown_types() {
  printf '%s\n' "$1" | awk -F'\t' -v s="$script" -v i="$ignore" '$1 == "unknown" { n[$2]++; if (!($2 in e)) e[$2] = $4 }
    END { for (t in n) printf "comment-ratchet: unknown file type %s (%d files, e.g. %s). Add a rule for it to local_rules in %s, or a glob such as '\''*%s'\'' to %s.\n", t, n[t], e[t], s, t, i }' | sort
}

counts() {
  printf '%s\n' "$1" | awk -F'\t' '$1 == "counted" && $3 > 0 { print $3 " " $4 }' | sort -k2
}

total() { awk '{ s += $1 } END { print s + 0 }'; }

over_baseline() {
  awk -v base="$2" -v msg="$3" '
    BEGIN { while ((getline l < base) > 0) { i = index(l, " "); a[substr(l, i + 1)] = substr(l, 1, i - 1) + 0 } }
    NF { i = index($0, " "); n = substr($0, 1, i - 1) + 0; f = substr($0, i + 1); m = (f in a) ? a[f] : 0
         if (n > m) { printf "comment-ratchet: %s has %d comment lines, baseline allows %d. ", f, n, m
                      if (msg == "list") printf "Delete comments; '\''comment-ratchet.sh list %s'\'' shows them.\n", f; else print msg
                      bad = 1 } }
    END { exit bad }' <<< "$1"
}

die() { echo "comment-ratchet: $*" >&2; exit 1; }

rebase() {
  local old oldbase s unknown rows lost
  git cat-file -e "HEAD:$script" 2>/dev/null || die "rebase compares with the committed $script; commit it first."
  old=$(mktemp); oldbase=$(mktemp)
  git show "HEAD:$script" > "$old"
  git show "HEAD:$baseline" > "$oldbase" 2>/dev/null || true
  s=$(scan)
  rows=$(printf '%s\n' "$s" | while IFS=$'\t' read -r kind ty n f; do
    [ "$kind" != ignored ] || continue
    printf '%s\t%s\t%s\t%s\t%s\n' "$kind" "$ty" "$(bash "$old" list "$f" 2>/dev/null | wc -l | tr -d ' ')" "$n" "$f"
  done)
  lost=$(printf '%s\n' "$rows" | awk -F'\t' -v s="$script" '$1 != "counted" && $3 > 0 {
    printf "comment-ratchet: the old script counted %d comment lines in %s (type %s), this one counts none. Port its rule into local_rules in %s, or ignore the path, then run '\''bash %s rebase'\''.\n", $3, $5, $2, s, s }')
  [ -z "$lost" ] || { printf '%s\n' "$lost" >&2; exit 1; }
  unknown=$(unknown_types "$s")
  [ -z "$unknown" ] || { printf '%s\n' "$unknown" >&2; exit 1; }
  printf '%s\n' "$rows" | awk -F'\t' '$3 > 0 { print $3 " " $5 }' > "$old.counts"
  over_baseline "$(cat "$old.counts")" "$oldbase" "The repo failed its old check before this change; fix that first." >&2 || exit 1
  printf '%s\n' "$rows" | awk -F'\t' '{ o[$2] += $3; n[$2] += $4 }
    END { for (t in n) if (n[t] != o[t]) printf "comment-ratchet: %s: %d -> %d comment lines counted%s.\n", t, o[t], n[t], (o[t] == 0 ? " (counted for the first time)" : "") }' | sort
  counts "$s" > "$baseline"
  rm -f "$old" "$old.counts" "$oldbase"
  echo "comment-ratchet: baseline now allows $(total < "$baseline") comment lines."
}

upgrade() {
  local old_v body line keys k all
  [ -f "$script" ] || die "no $script here; install it and run init."
  [ "$self" != "$PWD/$script" ] || die "run the newer script (the skill's copy) with upgrade, not the repo's."
  git cat-file -e "HEAD:$script" 2>/dev/null || die "commit $script and $baseline first."
  git diff --quiet HEAD -- "$script" "$baseline" || die "$script or $baseline has uncommitted changes; commit or revert them first."
  old_v=$(sed -n 's/^version=\([0-9][0-9]*\)$/\1/p' "$script" | head -n 1)
  old_v=${old_v:-1}
  [ "$old_v" -le "$version" ] || die "$script is version $old_v, newer than this one ($version); update the skill instead."
  [ "$old_v" -lt "$version" ] || { echo "comment-ratchet: $script is up to date (version $version)."; return 0; }
  body=$(mktemp)
  awk '/^local_rules\(\) \{$/ { f = 1; next } f && /^  case / { g = 1; next } g && /^    \*\) return 1 ;;$/ { exit } g { print }' "$script" |
  while IFS= read -r line; do
    keys=${line%%)*}; keys=${keys//[[:space:]\']/}
    [ -n "$keys" ] || continue
    all=1
    IFS='|' read -r -a ks <<< "$keys"
    for k in "${ks[@]}"; do builtin_rule "$k" || all=; done
    if [ -n "$all" ]; then
      echo "comment-ratchet: dropped local rule, built in now: $line"
    else
      echo "comment-ratchet: kept local rule (file it upstream if not done yet): $line"
      printf '%s\n' "$line" >> "$body"
    fi
  done
  awk -v body="$body" '{ print } /^local_rules\(\) \{$/ { f = 1 } f && /^  case / { while ((getline l < body) > 0) print l; f = 0 }' "$self" > "$body.new"
  cat "$body.new" > "$script"
  rm -f "$body" "$body.new"
  echo "comment-ratchet: $script upgraded from version $old_v to $version."
  bash "$script" rebase
}

case ${1:-} in
  list)
    ftype "$2"
    if rule "$t"; then count_lines "$2"
    elif ! no_comments "$t"; then die "unknown file type $t of $2; add a rule to local_rules in $script."
    fi
    exit 0 ;;
  upgrade) upgrade; exit 0 ;;
  rebase) rebase; exit 0 ;;
esac

s=$(scan)
unknown=$(unknown_types "$s")

if [ "${1:-}" = survey ]; then
  printf '%-8s %-24s %6s %s\n' kind type files 'comment lines'
  printf '%s\n' "$s" | awk -F'\t' '{ k = $1 "\t" $2; n[k]++; c[k] += $3 }
    END { for (k in n) { split(k, p, "\t"); r = (p[1] == "unknown") ? 0 : (p[1] == "counted") ? 1 : (p[1] == "none") ? 2 : 3
          printf "%d\t%s\t%s\t%d\t%s\n", r, p[1], p[2], n[k], (p[1] == "counted") ? c[k] : "-" } }' |
    sort -t "$(printf '\t')" -k1,1n -k4,4nr -k3,3 | awk -F'\t' '{ printf "%-8s %-24s %6d %s\n", $2, $3, $4, $5 }'
  [ -z "$unknown" ] || printf '%s\n' "$unknown"
  exit 0
fi

[ -z "$unknown" ] || { printf '%s\n' "$unknown" >&2; exit 1; }
now=$(counts "$s")

if [ "${1:-}" = init ]; then
  [ ! -s "$baseline" ] || die "$baseline exists; use update."
  printf '%s\n' "$now" | sed '/^$/d' > "$baseline"
  echo "comment-ratchet: baseline allows $(total < "$baseline") comment lines."
  exit 0
fi
touch "$baseline"
over_baseline "$now" "$baseline" list >&2 || exit 1

if [ "${1:-}" = update ]; then
  printf '%s\n' "$now" | sed '/^$/d' > "$baseline"
  echo "comment-ratchet: baseline now allows $(total < "$baseline") comment lines."
else
  now_total=$(printf '%s\n' "$now" | total)
  base=$(total < "$baseline")
  [ "$now_total" -ge "$base" ] || echo "comment-ratchet: $((base - now_total)) fewer comment lines than the baseline; run 'comment-ratchet.sh update' to lock it in."
  echo "comment-ratchet: ok ($now_total comment lines)"
fi
```
