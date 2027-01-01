# Closing a lane

Sections 17 and 18 of the [lane lifecycle design](../lane-lifecycle.md) take precedence.

## 7. Close: the landed test and the truth table (item 3)

The landed test names every ref in full (`refs/heads/<b>`, `refs/remotes/<r>/<b>`), so a local branch named like a remote-tracking ref (`pr/4297`) is never ambiguous:

1. `into` must resolve to a commit, else `cannot decide`. When `into` is a remote-tracking ref, its remote is fetched first; a failed fetch with a ref that still resolves goes on against the stale ref, which can only make the test stricter, and says so.
2. Ancestor: `git merge-base --is-ancestor refs/heads/<b> <into>` exit 0 means landed (`ancestor`). This is the fanout path: a lane merges `--no-ff` into the integration branch, and main moves by `--ff-only`.
3. Content: else `m = git merge-base <into> refs/heads/<b>` and `git diff --no-renames --name-only m refs/heads/<b>`; either command failing means `cannot decide`, never an empty list. Landed (`content`) when every listed path has the same blob id at `refs/heads/<b>:<path>` and `<into>:<path>`, absent on both counting as equal. This catches a squash merge, one made on another host, and a lane whose content reached main through `roll`.
4. Else not landed, naming the first path that differs.

Negative controls, in `lanes.py selftest`, each also run against a mutant copy that drops the guard and must then fail the case, as gate_lock's selftest does: a lane with one change the target lacks refuses; a lane that renamed a file whose old path the target keeps refuses (the mutant without `--no-renames` closes it); an unresolvable target refuses (the mutant that reads a failed diff as empty closes it, which is the shell script's behavior); a lane that deleted a file the target keeps refuses. Positive cases: a real `git merge --squash` on the target closes by content, and a `--no-ff` merge closes by ancestry.

Truth table for `close` and `sweep`; the first matching row wins:

| # | State | Outcome | Exit | Changes |
|---|---|---|---|---|
| 1 | Not a plugin lane (section 3) | `not a plugin lane: <path>` | 2 | nothing |
| 2 | Neither tree nor branch exists | `no lane <name>` | 1 | nothing |
| 3 | The branch is checked out in another worktree | `branch <b> checked out at <path>` | 1 | nothing |
| 4 | An integration tree with an open lane whose `into` is its branch | `lanes still open into <b>: <names>` | 1 | nothing |
| 5 | `into` does not resolve, or a git read fails | `cannot decide: <reason>` | 1 | nothing |
| 6 | Tracked changes, or untracked files outside `.sdlc/` and `.lane.json`, and no `--discard` | `uncommitted changes in <lane>: <first path>` | 1 | nothing |
| 7 | `sweep` only: no commit since `base_sha` | kept, `no commits` | 0 | nothing |
| 8 | `sweep` only: a host lane queued in `prune.json` less than 6 hours ago | kept, `agent not pruned` | 0 | nothing |
| 9 | Landed by ancestry | `closed <lane> (ancestor)` | 0 | record, archive, remove, delete, prune |
| 10 | Same content, no proof (T-1281) | `kept <lane>: <why no merged PR proves it>; equal files in <into> do not prove ...` | 1 | the tree, record and branch stay |
| 11 | Not landed, no `--discard` | `not landed in <into>: first <path>; merge it or --discard` | 1 | nothing |
| 12 | `--discard` on row 6, 7 or 11 | `closed <lane> (discarded <sha>)` | 0 | as row 9, plus `refs/sdlc/discarded/<b>` kept |

Rows 1 to 5 refuse even with `--discard`. Row 7 keeps a lane `prep` just made for a solo about to start; an explicit `close` of an empty lane goes on to row 9. The 6 hours in row 8 is the TTL of solo_run's live marker. In `sweep`, a refusing row prints `kept <lane>: <outcome>` and the sweep goes on; its exit is 0 unless a git command failed.

A close (rows 9, 10, 12) runs these steps in order, so a failure leaves a lane that a rerun closes:

1. Append `<utc> <branch> <sha> <reason> <into>` to `<lanes root>/closed-lanes.txt`. For `--discard`, also `git update-ref refs/sdlc/discarded/<b> <sha>`, so the commits survive gc (a deleted branch's objects are otherwise pruned after the grace period) and `git branch` does not list them.
2. Copy the tree's untracked and ignored `.sdlc/` files, which the branch does not hold, to `<lanes root>/archive/<lane>/`. A failed write stops the close here.
3. `git worktree remove --force <path>`; a missing tree skips this step.
4. `git update-ref -d refs/heads/<b> <sha>`: it deletes by full name, and only while the branch still points at the sha the test read, so a branch that moved since the test fails here and the close says so.
5. `git worktree prune`; remove a host record from `<lanes root>/host/`; print the port line when a listener holds the lane's port.

## 8. Who calls close, and `lane still open` (item 5)

- `fanout.py run`: setup opens each lane through `lanes.open`. After the run, every lane whose tickets all merged is closed. A lane that stopped keeps its tree and WIP commit for inspection, and the report adds `lane still open: <path> (<outcome>)`. The integration tree stays until main contains it, and the report says so.
- `fanout.py prep` and `run` begin with `lanes.sweep()`, which is the spec's "reaped on the next factory run". `lane_sweep: off` in `.sdlc/config` turns it off [D]. Before touching a fanout lanes dir, `sweep` takes that dir's `merge.lock`, so it never closes a lane a `land` is merging.
- `fanout.py land`: on `merged` it queues the solo for prune as today and leaves the host lane open, because the sub-agent stays alive and the parent may still message it until it is stopped. A `full` lane closes after its last ticket lands. Fanout step 5 runs `lanes.py sweep` right after the user-approved `git merge --ff-only`, which closes the integration tree and every landed lane.
- `fanout.py roll`: removes `<lanes-dir>/rolling`, detached and without a branch, at the end of each roll.
- `dispatch.py prune --done <name>`: after the parent stopped the agent, closes that agent's host lane through `lanes.close` and prints `closed lane <path> (<reason>)` or `lane still open: <path> (<reason>)`. The prune listing adds `; lane open <path>` to an entry whose lane exists. This is the spec's "prune and close run together", ordered stop first, then remove [D].
- `tickets.py close`: after a successful close, prints one `lane still open: <path> (branch <b>, <reason>)` line per plugin lane whose record lists the ticket or whose host name is `<id>-solo`. Its exit code is unchanged. Inside `fanout.py land` the line names the host lane awaiting prune, which is the true state.
- `solo_run.py --worktree`: makes its tree through `lanes.open` with kind `solo`.

`lanes.still_open(root, ticket)` builds the line; the callers only print it. steps.py does not change: `tickets.py close` is the one place a ticket closes.

### 8.1 Every lane has a ticket (tracker-agnostic) [D]

The lane lifecycle skills and commands carry one directive, whatever tracker the repo uses (local `.sdlc` tickets, GitHub Issues, or Linear): no ticket, no lane.

| Phase | Directive |
|---|---|
| Open | Claim the existing ticket, or create one if none exists, before any lane, branch or worktree. A claim names who holds it and when: `claimed_by: <who> <date>` for local tickets, the assignee on GitHub or Linear. The branch carries the ticket id (`lane/<ticket>-<slug>`). |
| Work | One lane per ticket. A new idea becomes a new ticket, not a larger lane. |
| Finish | In a repo that uses pull requests, open a PR that links the ticket (`Closes #123`, `Fixes ENG-45`, or the local id). A repo with no PR flow merges the lane directly. |
| Close | After the work is merged, close the ticket with a one-line result and a link to the PR or commit, then close the lane (archive ref first). An unmerged lane keeps its ticket open. |
| Detect | Use the tracker the repo already has (`.sdlc/`, a Linear config, a GitHub remote). Never create a second tracker. With none, use local `.sdlc` tickets. |

The rule in four words: no ticket, no lane; no merge, no close. `lane-open` refuses a lane with no claimed ticket; `lane-close` prints `ticket still open` when it closes a merged lane whose ticket is open. Local tickets are enforced by `tickets.py` and `lanes.py`; for GitHub and Linear the skills carry the directive and call the repo's own CLI or MCP tool (`gh issue`, `gh pr`, or the Linear tool; a Claude Code cloud thread's proxy refuses GraphQL and every REST write, so a ticket update needs a local session and a cloud thread says `ticket not updated: cloud proxy refuses writes`) when present, and say `ticket not updated: <why>` when absent. This section adds scope to T-0422; the GitHub and Linear half is directive text in the skills only, with no new script.

### 8.2 Ticket fields on Linear and GitHub

How the local ticket fields map onto each tracker. This is mapping text only: no integration is built.

| Field | Linear | GitHub |
|---|---|---|
| status proposed | Backlog | open, label `status:proposed` |
| status ready | Todo | open, label `status:ready` |
| status claimed | In Progress, with the assignee | open, the assignee, label `status:claimed` |
| status paused | a `Paused` state when the team has one, else Backlog with label `paused` | open, label `status:paused`, the `paused_reason` as a comment |
| status blocked | label `blocked` (Linear has no default blocked state) | open, label `status:blocked` |
| status done | Done | closed as completed |
| status dropped | Canceled | closed as not planned |
| area | a team when the workspace has one team per area, else label `area:<name>` | label `area:<name>` |
| size L1 to L4 | estimate 1 to 4 on the linear scale | labels `size:L1` to `size:L4` |

L5 is reserved and unmapped. No migration: existing tickets need no migration, an absent `area` is valid and every existing status stays valid.
