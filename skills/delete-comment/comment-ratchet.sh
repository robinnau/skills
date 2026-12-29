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
