---
id: T-1262
issue: 618
title: "sdlc: lanes.py close and finish skip the ignored-file and process checks that sweep makes"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1254]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1262-t1262
worktree: ../nonoun-work.wt/T-1262-t1262
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`lanes.py close` and `finish` never delete work that `lanes.py sweep` would have kept, and no cleanup step touches a worktree registration it does not own.

## Repro
1. Open a lane, commit and land its branch, then leave a git-ignored file the user made in it, or a shell sitting in it.
2. Run `lanes.py sweep --apply`: it keeps the lane and says why.
3. Run `lanes.py close <lane>`: it removes the lane with `--force`, the ignored file included.

## Expected
- `close` and `finish` stop at the same ignored-file and process checks as `sweep`, name what they found, and go on only with an explicit flag. A lane with none of these closes as it does today, and a file the lane's own tooling makes (run records, caches) never stops it.
- `do_close` copies a lane's records to the primary checkout only after its last check has passed.
- `fanout.py`, `dispatch.py`, `run.sh`, `reap-tmp-worktrees.sh` and `steps.py` unregister only the worktrees they removed, in place of a global `git worktree prune`.
- `plugins/sdlc/references/worktrees.md` gives the command that sets `$SDLC`, which each of its commands uses.

## Actual
Found by T-1254's verifier; none of it failed a criterion there. `close`, `finish` and the fanout close skip the check that `sweep` runs before a removal.

## Context
The check is `retire_block` in `plugins/sdlc/scripts/lanes.py`. T-1254's plan step 3 asked for the sharing; `close` and `finish` were left as explicit requests behind an archive ref.

## Acceptance criteria
- [ ] A case per Expected line in the owning script's selftest, each red on the present code: `python3 plugins/sdlc/scripts/lanes.py selftest --shard 1/2` and `2/2`, plus the selftest of each other script changed.
- [ ] `python3 plugins/sdlc/scripts/check.py` and `git diff --check` exit 0.

## Constraints
- Disposable repositories only. No force on a lane the check stopped, without the flag.
- Files: `plugins/sdlc/**`, `CHANGELOG.md`
