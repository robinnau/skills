# The work log is local and written at session end

The work log records how the user works with the agents: flow events, steers and decisions. Three things were lost without it: decisions made while shaping a ticket (the after-merge cleanup deletes the ticket's files), the stage history (`stage.sh` overwrites its record), and steering that no agent saved.

- It is files in the Claude config folder, never in a repo. Local files survive the after-merge cleanup and span every repo on the machine, and work for a customer stays off the host.
- Steers and decisions are extracted by `/wrap`, which reads every session's transcript at its end anyway. A rule that tells agents to log while they work was dropped: it is followed unevenly. A prompt hook was dropped too. Mining the raw session logs in each review was dropped: it gets heavier with every review.
- Flow events come from `stage.sh set`, the one place a stage changes.
- Only a repo with a config root is logged, because `/wrap` runs only there.
- An item says how the work went, not what it was about, so that a review of the log can be kept anywhere. `/wrap` holds that content rule, because it writes the items.
- A month's file is deleted 3 months later. The log feeds a regular review, not an archive.
- No skill works from the log. Whatever reviews it lives outside this repo.
