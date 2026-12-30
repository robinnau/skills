# Brain and spec page

What `shape` and `build` share. Both read it on every run.

## Brain

The **brain** (`<brain>`) is the user's notes repo: `$SECOND_BRAIN`; unset → the git root of the working folder; no git root → stop and ask where it is.

The **brain rules** are the instruction file at the brain's root (`CLAUDE.md` or `AGENTS.md`). Read it on every run and write everything the way it says: where a page goes, how it is named and linked, where raw material goes, what else a write updates, how a commit is worded. No such file → ask once where pages go.

**Push the brain** to its default branch. Refused → push a branch, open a PR of the brain, and say so.

## Spec page

A **project page** is the brain's page for one project. A **spec page** is its own page per buildable thing (a new project, or a feature of an existing one), linked from and to its project page. It is the page with this block, found by `grep -rlE --include='*.md' --exclude-dir='.*' '^- status: (shaping|ready|building|built)' <brain>`:

```
## Build
- repo: <owner/name> | new: <name>
- status: shaping | ready | building | built
- branch: <set by build>
- pr: <set by build>
- stuck: <set by build, only when stuck>
```

Its name (`<spec>`) is its file name without the extension. Only `shape` sets `ready`, after the user's yes.

## Build-ready

A spec page is **build-ready** when it has every part; other sections are free:

- What and why.
- Decisions (stack, hosting, data), each with its reason.
- Out of scope.
- How it is checked: where the tests sit, what the user looks at.
- Build order: numbered **chunks**, each runnable and checkable alone, or one line when it is one session of work.
- No open question.
- The `## Build` block with `repo:` and `status:`.

## Decision trail

For every decision the user makes, save where the brain rules put raw material: the options, the user's answer in their words, and what tipped it. It records how the user decides, not only what.

## Pocock's skills

`grilling`, `prototype`, `tdd` and `code-review` are Matt Pocock's. Run one in this session: read its file and follow it.

```bash
find "$(jq -r '[.plugins | to_entries[] | select(.key | startswith("mattpocock-skills@")) | .value[0].installPath][0]' ~/.claude/plugins/installed_plugins.json)/skills" -path '*/<skill>/SKILL.md'
```
