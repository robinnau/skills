# Next step

A session that ends where the next step is a command for a session of its own (`/work <ref>` after a grill, `/build <spec>` after `/shape`) proposes that step in the same turn, as the last thing it does. Naming the command is not enough: the user starts the step with one click or one paste.

The step is `/<skill> <arguments>` and the `<folder>` it runs in (none → this session's folder). `<skills>` is the folder that holds this file's folder.

- `start_session` exists → propose the session: `initiation: "own_initiative"`, `context: "fresh"`, `title` = what the work is called (the ticket's key, the spec page's name), `prompt` = the **run line** `Read <skill file> and follow it with <arguments>`, `background` = the work in a sentence and where its record is. With a `<folder>`: `cwd` = `<folder>`, `use_worktree: false` (it works in the checkout that stands there). A started session cannot type a slash command, and its Skill tool refuses user-invoked skills (`work`, `build`, `implement`, `grill-with-docs`, …), so the run line names the skill's file by its absolute path: `<skills>/<skill>/SKILL.md` for a skill of this set; for one of Pocock's, with `<skill>` the name after `mattpocock-skills:`:
  ```bash
  find "$(jq -r '[.plugins | to_entries[] | select(.key | startswith("mattpocock-skills@")) | .value[0].installPath][0]' ~/.claude/plugins/installed_plugins.json)/skills" -path '*/<skill>/SKILL.md'
  ```
  It prints nothing → the Else row.
- Else → report the command, alone in a `bash` block at the end of the report (`cd <folder> &&` only with a `<folder>`):
  ```bash
  cd <folder> && claude "/<skill> <arguments>"
  ```

Several skills in a row for one session → one run line per skill, in order; the command names the first.

**Done when:** the session is proposed, or the command ends the report.
