# Picking the ticket

Only when the user passed no ticket. List every open ticket, whoever it is assigned to, rank it, print the ranked list and let the user pick; never take the top row on your own. The operations of the config root track work in Jira → § Jira; any other tracker → § Other trackers.

## Jira

`<PROJECT>` is the Jira project the operations name. A `### Next ticket` operation other than `none` replaces the query and ranking below.

### 1. List the current sprint

`searchJiraIssuesUsingJql`, `maxResults: 100`, `fields: ["summary","issuetype","priority","status","updated","labels"]`:

```
project = <PROJECT> AND sprint in openSprints() AND resolution = Unresolved
```

The sprint is the only limit; no assignee filter. A limit the user names (an assignee, a label) joins the query.

### 2. Rank

Sort by each rule in order; a later rule only breaks ties of the earlier ones.

1. **Hotfix** bugs first ([SKILL.md § Terms](SKILL.md#terms)).
2. Jira priority, most urgent first (tie: lower `priority.id`).
3. Type bucket: bug > story > epic > task > spike > other.
4. Status category In Progress before To Do.
5. `updated`, newest first.
6. Lower key number.

| Bucket | Jira type names                |
| ------ | ------------------------------ |
| bug    | Bug, Defect, Bugfix, Sub-bug   |
| story  | Story, User Story              |
| epic   | Epic                           |
| task   | Task                           |
| spike  | Spike, Research, Investigation |

Nothing open → stop and ask for a ticket. Print the ranked list (key, title, assignee, the rule that placed it) and ask the user which one.

## Other trackers

Run the `### Next ticket` operation: it lists the open tickets and ranks them. It is `none` or missing → `### Find` for every open ticket, whoever it is assigned to; never `### My open tickets`, which lists only the user's. Then rank, each rule breaking ties of the earlier ones:

1. **Hotfix** first ([SKILL.md § Terms](SKILL.md#terms)).
2. In work before To do (an issue's state as the View operation defines it).
3. Lower number.

Nothing open → stop and ask for a ticket. Print the ranked list (number or key, title, assignee, the rule that placed it) and ask the user which one.

**Done when:** the user picked exactly one ticket.
