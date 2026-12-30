---
name: shape
description: Turn an idea into a build-ready spec page in the second brain. Use when the user describes something they want built and decisions are still open; not for a thought to keep, a question, or a session on a ticket.
argument-hint: "<idea or spec page>"
---

# Shape

`<skills>` is the folder that holds this skill's folder; the other skills of this set sit next to it.

`/shape <idea>` turns an idea into a **build-ready** spec page in the brain; `/build` builds it. Read [SPEC-PAGE.md](SPEC-PAGE.md) first: the brain, the brain rules, the spec page and its `## Build` block, build-ready, the decision trail, Pocock's skills.

Started without the user typing `/shape` → say in one line that you are shaping, then go on.

Shape writes only in the brain. It creates no repo and writes no code in a project repo.

## 1. Find

Search the brain for the idea's project page and its spec page. None → new ones, written in step 5. A spec page with `status: shaping` → resume at its open questions.

Record the stage under the spec page's name (a new page: the name it will get): `<skills>/work/stage.sh set --ticket <spec> --stage shape`.

**Done when:** it is known which pages exist and which are new.

## 2. Read

The project page, every page it links, and the repo's code when a checkout exists (among the session's folders, else next to the brain).

**Done when:** every build-ready part is marked settled or open.

## 3. Settle

Settle every open part with the user, the repo included (`<owner/name>` of an existing one, or `new: <name>`). Pick what fits the question: `grilling` for a decision, `prototype` for one that needs to be seen or tried. Look up facts yourself; ask the user only what they alone decide.

A prototype is throwaway: it lives in a scratch folder outside the brain and the project repo, is committed nowhere, and only its decision is recorded.

**Done when:** every build-ready part but the build order is settled and no question is open.

## 4. Chunk

More than one session of work → split the build order into numbered chunks, each runnable and checkable alone. Else the build order is one line.

**Done when:** the build order is settled.

## 5. Write

Show a short summary: what, the decisions, out of scope, the build order, the repo. On the user's yes:

1. Write the spec page, and the project page for a new project, and link both ways.
2. Save what the user said about the idea, in their words, and the decision trail, where the brain rules put raw material.
3. Set `status: ready`, commit as the brain rules say, and push the brain.

Stopped before the yes → write the page with `status: shaping` and its open questions, save the user's words and the trail so far, commit and push. `/shape` again resumes there.

**Done when:** the spec page is pushed, build-ready with `status: ready`, or with `status: shaping` and its open questions.

## 6. Hand over

Only for `status: ready`. Propose the build session and stop:

- `start_session` exists → `initiation: "own_initiative"`, `context: "fresh"`, `title` = `<spec>`, `prompt` = `Read <skills>/build/SKILL.md and follow it with <spec>`, `background` = what the spec page builds, its path, `<brain>` and its `repo:`.
- Else report the command: `/build <spec>`.

**Done when:** the session is proposed or the command is reported.
