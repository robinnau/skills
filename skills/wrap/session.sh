SESSION_CACHE=~/.cache/work-memory

session_cache() {
  mkdir -p "$SESSION_CACHE"
  printf '%s\n' "$SESSION_CACHE"
}

session_record() {
  printf '%s/%s.json\n' "$SESSION_CACHE" "$1"
}

session_field() {
  local rec
  rec=$(session_record "$1")
  [ -f "$rec" ] && jq -r "$2 // empty" "$rec"
}

session_start() {
  local rec
  rec=$(session_record "$1")
  mkdir -p "$SESSION_CACHE"
  [ -f "$rec" ] || jq -n --arg start "$(date -u +%FT%TZ)" --arg head "$(git -C "$2" rev-parse HEAD 2>/dev/null)" \
    --arg cwd "$2" --arg remote "$3" '{start:$start, head:$head, cwd:$cwd, remote:$remote}' > "$rec"
}

session_is_wrapped() {
  [ -f "$SESSION_CACHE/$1.wrapped" ]
}

session_mark_wrapped() {
  mkdir -p "$SESSION_CACHE"
  touch "$SESSION_CACHE/$1.wrapped"
}

transcript_dir() {
  printf '%s/.claude/projects/%s\n' "$HOME" "$(printf %s "$1" | sed 's#[/.]#-#g')"
}
