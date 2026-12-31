# Ticket front matter fields

Detail for the handoff-format skill's `## Ticket front matter` section.

`<work root>/<task>/handoff.md` may open with a YAML front matter block that makes the handoff double as a ticket:

```
---
id: T-NNNN
title: "..."
type: feature|bug|chore|spike|idea
status: proposed|ready|claimed|paused|blocked|done|dropped
size: L1|L2|L3|L4|L5   # the ticket level: L1 small, L2 medium, L3 large, L4 extra large, L5 reserved
priority: P1|P2|P3
depends: [T-NNNN, file:<path>, cap:<name>, ...]
created: YYYY-MM-DD
source_issues: [612]   # optional, plain GitHub issues this ticket solves
from: T-NNNN   # optional, origin ticket id
provides: [name, ...]   # optional, capability names this ticket delivers
successor: T-NNNN|<repo>:T-NNNN   # optional, the ticket that supersedes, delivers, verifies or fixed this one
claimed_by: <harness> <YYYY-MM-DD>   # optional, who works on it; a second claimant checks it first; required when status is claimed
paused_reason: <one line>   # required when status is paused
branch: <lane branch>   # optional, written by the lane opener (lanes.py open, tickets.py branch); removed when the lane closes
worktree: <path>   # optional, beside branch: the lane worktree relative to the main checkout (../<repo>.wt/<lane>); check warns when it is not registered on that branch
area: <name>   # optional, one of the areas: setting; a domain, never a lane
router: .sdlc/AGENTS.md   # only where there is a router, stamped by new; on an old ticket the file may be gone
---
```

## Closing in numbered mode

In numbered mode, `close` renames the folder `NNNN-<slug>` to `.NNNN-<slug>`; tools still treat it as a closed ticket. Before the rename, `close` refuses, writing nothing, when files outside the folder cite `<root>/NNNN-<slug>` (found with `git grep`), naming each; `--rewrite-refs` rewrites them to the dot path with the rename, and `--force` closes and leaves them.

## Field rules

A `file:` depends entry is repo-relative and met once the path exists; it never orders tickets. A `cap:` entry is met once a `done` ticket provides it, and orders the ticket after every provider. `check` fails a malformed entry or an unprovided `cap:`.

A `successor:` names the one ticket that took this one over: it superseded it, delivered it, verified it in an integration ticket, or fixed it in another repository (`<repo>:T-NNNN`). While this ticket is open and a local successor is `done`, `check` prints the ready-to-run `close <folder> --reason "..."` line; a successor in another repository is shown, never resolved. `check` fails a malformed value or a local id no ticket has.

`source_issues:` lists the plain GitHub issues the ticket solves, by number and without `#`: `[612, 613]`. `check` fails any other entry. Each issue carries the label `status:claimed` while a claimed ticket names it: `claim` sets it, and the `release` or `close` of the last such ticket removes it. With tickets in files this needs `issue_labels: on` in the project settings (the block in the root `AGENTS.md`, else `.sdlc/config`).

Front matter is purely additive: a handoff with no front matter keeps working unchanged, and no runner requires or parses it. `board.py` reads `id`/`status` from front matter for display only (via `tickets.py`'s parser, so a task without front matter or an unreadable handoff.md just gets empty cells); it still never requires, validates, or writes front matter. `/ticket new` stamps these fields, `/ticket check` validates them, and `scripts/tickets.py` remains the sole parser and writer of front matter semantics. `tickets.py close` sets `status: done` and stamps `from: <id>` on each follow-up idea ticket it creates. `board.py` also uses ticket status to decide which tasks it lists at all: a `dropped` ticket, or a `done` ticket with no recorded step work, is left off the board entirely.

`size` is the ticket level, on the same L1 to L5 scale as the role levels: L1 and L2 go to the `solo` lane by default, L3 and above to the chain (`steps.py lane` decides). A ticket written by an older plugin version may still carry the one-letter size names; `tickets.py` reads each as its level and stores the level whenever it writes the front matter, and `tickets.py migrate-size --apply` rewrites them all at once.

`status` here is a person's decision (proposed, ready to build, claimed by someone working on it, paused with a reason, blocked, done, dropped), not build progress. `claimed` requires `claimed_by:` and `paused` requires `paused_reason:`; `area:` must name one of the `areas: a, b, c` names in the project settings. It never tracks how far a task got through the roles; that stays derived by `/board` from `.sdlc/` run state. The two are independent: a ticket can sit at `status: ready` while `/board` shows no runs yet, or `status: blocked` while a step has already built.

## Origin

Origin: this convention comes from the `.sdlc/_templates/` and `CONTEXT.md` of the gen-ui-system-svelte-lite project. The ticket templates this plugin ships are in `skills/ticket/templates/`.

## Files and Shared

Two lines under `## Constraints`, written before the ticket is claimed (T-1286):

```
- Files: `src/parser.py`, `tests/parser/**`
- Shared: `changelog.d/**`
```

`Files:` holds the paths the ticket changes, `Shared:` the ones it only adds lines to (a changelog folder, a guide every ticket extends). Put each path in backticks, from the repository root: a file, a glob or the smallest folder, made or not. List files, not a whole plugin or top-level folder, because with `write_areas: on` in the project settings opening the lane claims both lists: a `Files:` path another open lane claims refuses the open, two `Shared:` claims on one path are allowed, and a ticket with no `Files:` path opens only while no other writer lane is open (the Write areas section of `${CLAUDE_PLUGIN_ROOT}/references/worktrees.md`). Every backticked word on those lines counts as a path, so keep other names off them. Once it has read the code the writer releases what it will not change; it claims a further file before it edits it (`lanes.py claim`) and stops when that claim is refused.

## Spending limit

For paid calls, add one line under `## Constraints`, for example `- Spending limit: $2.50`. Use US dollars and two decimal places for the total across the ticket. Each role sees the ticket limit in its prompt, including on steps. Missing, repeated, zero or malformed limits mean no paid calls. This line does not track spending.
