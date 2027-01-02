# Create, claim, open a lane, close

Run from the project root. Use the path printed by `new`: its parent directory is the ticket dir, its name is `<folder>`, and its parent is `<work>` (the `tickets` row of `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/roots.py paths --root .sdlc` **after** creation). Without the plugin see `by-hand.md` beside the default roadmap in `.sdlc/` or in the configured work root.

## Create a ticket

1. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc new <feature|bug|chore|spike|idea> <slug> "<title>"`. Never pick an id by hand: `new` takes the next id above every worktree's.
2. Read `id:` from that file. Keep the front matter, set `size:`, replace the prompts and set the ticket budget as in the skill. For a single build without a plan, put the agreed checks under `## Acceptance criteria` there, numbered for the verifier. For a bug, use the repro and expected result. After front matter edits run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc roadmap` then `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc check`.
3. Only with `ticket_store: github` in the project settings: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc push <id>` puts the filled handoff into its GitHub issue.

## Claim a ticket

After `git init`, the role runner needs an initial commit. If `git rev-parse --verify HEAD` fails, stop for the repository owner to review and commit the starting files unless already authorized to do so.

1. Open its `handoff.md`. A `claimed_by:` line means that somebody works on it: pick another ticket or ask the user.
2. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc claim <id> --by <agent>`. It reserves `refs/sdlc/claims/<id>` first, so a second claim from any worktree is refused and names the holder. To take over a stale claim, add `--handover --reason "<why>"`.
3. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/steps.py lane <work>/<folder>` prints `solo`, `lean`, or `full`. Run `/sdlc:fix` only when the user asks. On `solo` use the solo agent. A separate builder on that lane stops with exit 5 unless the caller supplies `SDLC_LANE_OVERRIDE` with a stated reason for the chain. For a requested one-step build without a planner, give `/sdlc:build` and `/sdlc:verify` that same `handoff.md`. Progress shows on `/sdlc:board`.
4. To give it back: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc release <id>`. To pause it: set `status: paused`, add a one-line `paused_reason:`, and run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc roadmap`.

## Open a lane

1. Git worktree only. Claim first or add `--claim`. Commit the filled ticket before opening so the new worktree has it.
2. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lanes.py open <name> --kind solo --ticket <id>` makes the worktree and the branch and writes both into the ticket. For a worktree made by hand: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc branch <id> <branch> --worktree <path>`.
3. After landing and closing the ticket, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lanes.py close <lane>` with the lane name printed by open. This removes the lane and clears both lines.

## Close a ticket

For work already delivered elsewhere, skip the verifier route below. Preview with `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc close <folder> --reason "delivered in <sha>" --dry-run`. Check the evidence and follow-ups, then repeat without `--dry-run`. Confirm `status: done` and `## Outcome` in the handoff (numbered folders gain a leading dot).

For new work in an SDLC host with verifier access:

1. Run one independent verifier per ticket (`/sdlc:verify`). After a pass, land the branch (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fanout.py land <branch>` for a Git fanout lane, otherwise merge it). If a draft was requested, give `/sdlc:file` the folder containing the ticket handoff. It handles closure in place of steps 2 and 3.
2. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc close <folder> --dry-run` checks the verdict, lists follow-ups and ends with `expect <digest>`.
3. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc close <folder> --changed "<one line>"` adds `## Outcome` to the handoff. Finish a `fix-now:` item before; one `decide:` item can become a ticket with `--ticket <i> --expect <digest>`; the others go to the notes file.

Several delivered elsewhere at once: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc close --batch <file>` reads one ticket ID or folder and its reason per line, `-` reads stdin. Each line is a close with `--reason`. Only `--dry-run` goes with it. A ticket that is refused is named, the others close and the exit is not 0. After an interrupt run the same command again: finished tickets are skipped.

## Delivered work

Delivered work is detected, not trusted to memory: `check` warns (exit 0) for each open ticket whose id starts a commit subject (`T-NNNN:`) on the default branch (`origin/HEAD`, else `main`, else `master`; a commit on an unmerged branch never counts) and prints its `close <folder> --reason "delivered in <sha>"` line. Lane records (`<ids>: record lane <leaf>`, `<id>: lane <name> closed`) changing only handoffs, roadmap and router are skipped. An optional `successor: T-NNNN` (or `<repo>:T-NNNN` for another repository) records one ticket superseded, delivered under another, verified by an integration ticket, or fixed elsewhere; when the local successor is `done`, `check` prints the ready-to-run `close <folder> --reason "..."` line, and a cross-repository successor is shown but not resolved. The roadmap Status cell carries `(successor <ref>)`. `check` fails a malformed `successor:` or a local id no ticket has.

## What lies where

In a project with its settings in the root `AGENTS.md`, a `work_root:` among them and typed folder files in `docs/layout.md` (what `onboard.py setup --init` makes in a new repository):

- `<work>` holds everything about tickets that is in git: the ticket folders, `ROADMAP.md`, `NOTES.md`, `by-hand.md`, and `gate-ledger.jsonl` once `fanout.py cover` has run.
- `.sdlc/` holds run records, mail and locks. It is not in git. The first command that writes there makes it, with a `.gitignore` that holds `*`, so the project needs no line for it, and a command that only reads makes nothing. A lane has a folder of its own.
- There is no router: a new ticket has no `router:` line. An older ticket keeps its line, which may name a file that is gone.

Any other project keeps `CONTEXT.md` or `AGENTS.md`, `by-hand.md` and `gate-ledger.jsonl` in `.sdlc/`, in git: [layout-and-router.md](layout-and-router.md).
