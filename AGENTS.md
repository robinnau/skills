## Workflow

Every skill here serves one stage of one ticket workflow, or the private-project flow beside it (`shape`, `build`). Read [WORKFLOW.md](WORKFLOW.md) before changing `work`, `to-plan`, `send`, `ticket`, `wrap`, `brief`, `shape` or `build`; change the skill and that file together.

## Code comments

Scripts carry no comments: usage goes in `--help` (a Python module docstring for hooks), a why goes into `docs/adr/`. `scripts/comment-ratchet.sh` (the `delete-comment` ratchet) fails when a file's count rises above `.comment-baseline`.

## Agent skills

### Issue tracker

Issues live as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
