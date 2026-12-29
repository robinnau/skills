---
name: ticket
description: File a ticket through a repo's create operation, or change one's state (start, done, reopen) through its claim, done and reopen operations. Needs a repo set up with /setup.
argument-hint: "<text> [#tag …] [Client]"
disable-model-invocation: true
---

# Ticket

`<skills>` is the folder that holds this skill's folder; the other skills of this set sit next to it.

`/ticket <text> [#tag …] [Client]` files one **ticket** through a repo's **tracker operations**: the `## Tracker operations` section of `<config root>/docs/agents/issue-tracker.md`, written by `/setup`. Where the ticket goes, its labels, milestone and links are what that repo's `### Create` says; this skill names operations, never a tracker. An operation whose heading is missing (a repo set up before the heading existed) counts as `none`; say that a `/setup` rerun adds it.

`$ARGUMENTS` is only a number, a key (`ACM-21`), `owner/repo#n` or a ticket URL → that names an existing ticket: reply `/ticket files a new ticket; /work <ref> starts one` and stop.

**Registered clients**: the `## Clients` tables (Client, Label, Mail domains) in `docs/agents/work.md` of every config root `<skills>/setup/config.sh list` prints; skip `missing:` lines and entries without the table. Each row belongs to its config root. `/mail-to-ticket` and `/brief` read them too.

## 1. Resolve

A caller (`/mail-to-ticket`, `/work`) may pass the config root, client, title, body and due date; resolve only what it didn't pass.

- **Config root**: `<skills>/setup/config.sh root` from the working directory:
  - a path → that config root; the ticket files there, whatever client the text names.
  - `none: … is not in a git repo` → outside a repo. A Client name of **Registered clients** in the text (case-insensitive, trailing words first) → its config root. None, or clients of several repos → ask which, listing the registered config roots with their clients. No entries → stop: `/ticket: no repo here and none registered; run /setup in the repo`.
  - any other `none: …` → a repo without config: stop with that line.
- **Create operation**: `### Create` in the config root's `issue-tracker.md`. `none` → stop: `/ticket: <config root> files no tickets (Create: none)`.
- **Client**: a Client name of the config root's `work.md` `## Clients` in `$ARGUMENTS` (trailing words first) → that row and its `Label`. No match or no table → no client.
- **Links**: the links the create operation asks for. A parent link the text doesn't give → file without it only when the user typed `/ticket` and the create operation allows that; otherwise ask for the parent.
- **Title**: a short task phrase in the text's language, like the existing tickets (`Renew the certificate`, `Update the price list`). No ID and no project name.
- **Due date**: only when the text names one → `YYYY-MM-DD`.
- **Tags**: only the `#tags` written in the text, as given (`#bug`, `#area/billing`). Never a client tag (`#acme`).
- **Body**: the text as given, minus the client name, due date and tags; then `Due: YYYY-MM-DD` when there is a due date.

**Done when:** config root, create operation, title and body are set; the client is a row of its table or none.

## 2. Write

Run the operation's commands from the config root, so a command without an explicit repo resolves to it.

1. Tags: a tag whose name (without `#`) is one of the labels `### Create` lists → a label; otherwise append it to the body as written.
2. Create the ticket as `### Create` says, with its labels (the client's label among them), milestone and links. It starts unclaimed: no assignee, no status change.

**Done when:** every ticket has a URL or key, and the labels and milestone the create operation asks for.

## 3. Report

One line per ticket: `<URL or key> [labels] <milestone>`.

## Move

The text asks to change tickets' state (start, done, reopen) → per ticket, instead of steps 1–3:

1. Config root as in § 1; outside a repo, a ref with `owner/repo` (or its URL) → the registered config root whose git `origin` is that repo.
2. Find it with `### Find`: by URL, key, `owner/repo#n`, a migrated card ID (title starts `[SHOP-12]`), or title text. None or several → ask which. Its current state from `### View`.
3. Apply the operation: start = `### Claim` (every step but the branch; `/work` cuts branches), done = `### Done`, reopen = `### Reopen`. A step marked "after asking" → ask first; the user's move request is the telling for "only when told". In review comes from the PR, never from this skill.

Report one line per ticket: `moved: <URL or key> <old> → <new>`, `unchanged: <URL or key> already <state>`, or `skipped: <URL or key> <operation> is none in <config root>`.
