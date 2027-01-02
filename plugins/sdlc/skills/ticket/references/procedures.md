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

1. Git worktree only. Claim first or add `--claim` to `lanes.py open`. With `write_areas: on`, list the paths under `- Files:` and append-only paths under `- Shared:` in the handoff. Commit the filled ticket before opening so the new worktree has it.
2. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lanes.py probe <name> --kind solo --ticket <id>`. Follow its instructions. If blocked, report why. To open, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lanes.py open <name> --kind solo --ticket <id>`. Use the lane name it prints (for example `T-0042-parser`) as `<lane>`. For a worktree made by hand: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc branch <id> <branch> --worktree <path>`.
3. Build in the lane. With `write_areas: on`, claim any further path before editing it with `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lanes.py claim <lane> <path>`. If refused, stop and report the path and holder.

## Close a ticket

For work already delivered elsewhere, skip the verifier route below. Preview with `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc close <folder> --reason "delivered in <sha>" --dry-run`. Check the evidence and follow-ups, then repeat without `--dry-run`. Confirm `status: done` and `## Outcome` in the handoff (numbered folders gain a leading dot).

For new work in an SDLC host with verifier access, have one independent verifier check the work with `/sdlc:verify` in the checkout where it was built. After a pass, keep writers out. The factory lands from the main checkout with the required approvals. Choose one route:

- **Lane opened with `lanes.py`** (including solo, one local ticket targeting the main checkout): `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lanes.py finish <lane>`. It checks the verdict, lands the work, closes the ticket and retires the lane. With `write_areas: on` it checks claims, the reviewed commit and the configured land gate on the merge. At `not claimed:`, main has not moved. For an in-scope file run the claim command it prints. Otherwise take the change out of the lane. Verify again if the work changed. Retry the same `finish` after correcting a stop, even if some steps succeeded.
- **Fanout lane**: use the exact `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fanout.py land <branch> --ticket <id> ...` command from `prep`, including its gates. It closes the ticket on the integration branch. Follow the fanout guide to settle that branch.
- **Branch without a lane only**: before a plain merge, compare the changed paths with the ticket and active claims (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lanes.py owners`). Check that the clean branch tip is the commit that passed review. Run the project's landing checks on the proposed merge with the current target. Land only that tested result. If the inputs change, repeat the affected checks and verify changed work again. Then close the ticket below.
- **Work on the target itself**: after the project checks pass, close the ticket below.

Never switch to a plain merge after a lane stops. After either lane succeeds, skip the separate close. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lanes.py close <lane>` retires an already landed lane and clears its branch and worktree lines. It does not close the ticket.

If a draft was requested, give `/sdlc:file` the folder containing the ticket handoff after landing. It skips closure for a closed ticket and replaces the two steps below for an open one.

### Close separately

1. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc close <folder> --dry-run` checks the verdict, lists follow-ups and ends with `expect <digest>`.
2. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc close <folder> --changed "<one line>"` adds `## Outcome` to the handoff. Finish a `fix-now:` item before; one `decide:` item can become a ticket with `--ticket <i> --expect <digest>`; the others go to the notes file.

Several delivered elsewhere at once: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc close --batch <file>` reads one ticket ID or folder and its reason per line, `-` reads stdin. Each line is a close with `--reason`. Only `--dry-run` goes with it. A ticket that is refused is named, the others close and the exit is not 0. After an interrupt run the same command again: finished tickets are skipped.

## Delivered work

Delivered work is detected, not trusted to memory: `check` warns (exit 0) for each open ticket whose id starts a commit subject (`T-NNNN:`) on the default branch (`origin/HEAD`, else `main`, else `master`; a commit on an unmerged branch never counts) and prints its `close <folder> --reason "delivered in <sha>"` line. Lane records (`<ids>: record lane <leaf>`, `<id>: lane <name> closed`) changing only handoffs, roadmap and router are skipped. An optional `successor: T-NNNN` (or `<repo>:T-NNNN` for another repository) records one ticket superseded, delivered under another, verified by an integration ticket, or fixed elsewhere; when the local successor is `done`, `check` prints the ready-to-run `close <folder> --reason "..."` line, and a cross-repository successor is shown but not resolved. The roadmap Status cell carries `(successor <ref>)`. `check` fails a malformed `successor:` or a local id no ticket has.

## What lies where

In a project with its settings in the root `AGENTS.md`, a `work_root:` among them and typed folder files in `docs/layout.md` (what `onboard.py setup --init` makes in a new repository):

- `<work>` holds everything about tickets that is in git: the ticket folders, `ROADMAP.md`, `NOTES.md`, `by-hand.md`, and `gate-ledger.jsonl` once `fanout.py cover` has run.
- `.sdlc/` holds run records, mail and locks. It is not in git. The first command that writes there makes it, with a `.gitignore` that holds `*`, so the project needs no line for it, and a command that only reads makes nothing. A lane has a folder of its own.
- There is no router: a new ticket has no `router:` line. An older ticket keeps its line, which may name a file that is gone.

Any other project keeps `CONTEXT.md` or `AGENTS.md`, `by-hand.md` and `gate-ledger.jsonl` in `.sdlc/`, in git: [layout-and-router.md](layout-and-router.md).
