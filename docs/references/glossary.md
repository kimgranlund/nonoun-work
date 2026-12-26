# Glossary

One term, one part of speech, one definition. An alias in the last column is unapproved: one in backticks is checked, and `docs_check.py` warns where it stands (S-8); one without backticks is advice, because the word also has correct uses. Do not write either for the term, and replace it where you find it. The rules for this file are in [the knowledge and operations card](../specs/doc-standards/knowledge-ops.md).

| Term | Part of speech | Definition | Unapproved aliases |
|---|---|---|---|
| close-first | adjective | Of the doctrine that builders, solo, and the factory lean toward closing and merging a step or ticket, not toward layered verification (T-0428). | `close-early` |
| fanout lane | noun | A lane that `/fanout` opens: its tickets are written one at a time in that worktree and branch, in parallel with other fanout lanes, and it is merged into an integration branch behind gates. | worker, shard |
| folder route | noun | A line in the `## Folder routes` block of the root `AGENTS.md` that sends an agent to a folder's entry file. Not a ticket's route. | |
| handoff | noun | The self-contained file a role reads as its whole brief: a task's or ticket's `handoff.md`, or a step's `step-N/handoff.md`. | brief file, prompt file |
| land gate | noun | The checks that must pass on the merged code before a lane lands: the `land_gate:` line in the project settings (the block in the root `AGENTS.md`, else `.sdlc/config`). | |
| lane | noun | The git worktree and branch one ticket is written in, opened and closed with `lanes.py`. The way the ticket is worked is its route. | |
| lane gate | noun | The check before a planner, builder or plan-reviewer starts that refuses a ticket whose route is `solo`. It keeps its name, though it reads the route. | |
| level | noun | A rung from L1 to L5. A ticket's `size:` is its level; a role's level fixes its model and effort (`adapters/claude/levels.json`). | size class, rank |
| plan doc | noun | One file with the goal, outcome block, measures, authorization, stop rules, and ordered ticket steps with runnable criteria, linted by `plan_check.py plan` and run by `run-plan`. | plan file |
| route | noun | The way a ticket is worked: `solo`, `fix` or `chain`. `steps.py lane` prints `solo`, or `lean` or `full` for the two forms of `chain`. That command and the `Lane:` line keep their names. | track, mode, pipeline |
| step | noun | One ordered unit of a plan, with acceptance criteria and a builder level, briefed in `step-N/handoff.md`. | phase |
| status verb | noun | One verb from the closed list built, verified, merged, closed, filed, released, blocked, deferred, stopped, queued, waiting, used in a status line; its tense is the status: past for finished work, present progressive for running work, future with a trigger for next work ([core.md](../specs/doc-standards/core.md)). | `status action` |
| ticket | noun | One typed unit of work with a `T-NNNN` id, a folder in the work root (`.sdlc/` when the settings name none), and front matter per [ticket.json](../assets/schemas/ticket.json). | `work card`, story |
| verifier | noun | The role that independently checks one built step or ticket against its acceptance criteria and returns pass or fail with evidence; it never edits. | checker, QA |
| write area | noun | The paths a lane may change, claimed from the `Files:` and `Shared:` lines of its ticket when `write_areas: on` is set. The lane is where the ticket is written; the write area is what it may write. | |
