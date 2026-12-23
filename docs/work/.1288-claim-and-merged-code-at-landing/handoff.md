---
id: T-1288
issue: 661
title: "sdlc: landing refuses files outside the claim and tests the merged code"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1287]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1288-t1288
worktree: ../nonoun-work.wt/T-1288-t1288
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A lane lands only the files it claimed, and only after the affected tests pass on the merged code.

## Intent
- Do: compare the lane's changed files with its own claim at `finish`; require a land gate.
- Non-goals: finding a loosened check (a later ticket), a full suite per ticket, changing a repository's test command.
- Done when: the criteria below hold.

## Context
Design: `docs/planning/sdlc/write-areas.md`, rule 7. `lanes.py finish` already stops on a file that another lane claims, but says nothing about a changed file that nobody claimed. `land_gate:` in `.sdlc/config` already runs a command on the merged tree before main moves; it is optional, and this repository does not set it, so `finish` prints `no land_gate` and only the lane was tested, not the merge. The `gate: full` line in a land log is a risk class, not a test run. In this repository the gate for a ticket is `check.sh --changed`, and the full `check.sh` stays with the release.

Seen on 2026-12-22 while landing T-1286: after main was merged into the lane, the claims step stopped `finish` on files that came from main, because `lane_paths` compares with the lane's base commit. The lane had not changed them.

It depends on T-1287 only because both change `lanes.py`.

## Acceptance criteria
- [ ] 1. With the setting on, `lanes.py finish` stops before any commit or merge when the lane changed a file outside its own claim (own or append), and names each file and the command that claims it. Deleted files and both sides of a rename count.
- [ ] 2. The ticket's own records and files a repository lists as generated (`lane_generated:`) need no claim.
- [ ] 3. A lane opened for a ticket with no `Files:` line is not stopped, because it ran alone.
- [ ] 4. With the setting on and no `land_gate:`, `finish` stops and says which line to add. `land_gate: none` is an explicit choice, and `finish` prints that the merged code was not tested.
- [ ] 5. Two lanes that each pass alone and fail together: the second does not land, and main stays where it was.
- [ ] 6. A stopped `finish` can be rerun after the claim or the fix, and goes on from where it stopped.
- [ ] 7. Files that reached the lane only by merging main do not count as changed by the lane, with the setting on or off. A file that both main and the lane changed does.
- [ ] 8. With the setting off, the existing `lanes.py` and `fanout.py` selftests pass unchanged.

## Constraints
- Off unless `.sdlc/config` has `write_areas: on`; without it every command prints and does what it does today.
- Each new guard has a case that fails when the guard is removed.
- The gate uses the existing gate lock and receipts, so two landings do not run it at once and an unchanged tree is not tested twice.
- Files: `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/fanout.py`, `plugins/sdlc/agents/**`, `plugins/sdlc/adapters/codex/agents/**`, `plugins/sdlc/references/worktrees.md`
- Shared: `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`, `changelog.d/**`

## Outcome

2026-12-22 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 946d133f4c8e
- Changed: see commits
- Commits: 357ea96 T-1288: landing refuses a file outside the claim and tests the merged code; af789d3 T-1288: record lane T-1288-t1288
- Check: 1 With the setting on, finish stops before any commit or merge on a changed file outside the claim,...: pass
- Check: 2 The ticket's own records and `lane_generated:` files need no claim: pass
- Check: 3 A lane for a ticket with no `Files:` line is not stopped: pass
- Check: 4 No `land_gate:` stops and names the line; `none` is explicit and prints untested: pass
- Check: 5 Two lanes that pass alone and fail together: the second does not land, main stays: pass
- Check: 6 A stopped finish can be rerun after the claim or the fix: pass
- Check: 7 Files that came only by merging main do not count, setting on or off; a file both changed does: pass
- Check: 8 With the setting off, the existing lanes.py and fanout.py selftests pass unchanged: pass
- Follow-up: fix-now: plugins/sdlc/references/worktrees.md:49 the "Open for a ticket"... -> notes.md
- Follow-up: fix-now: plugins/sdlc/references/worktrees.md:44 the Commands table has no... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/lanes.py:2404 fresh_land: a conflict resolved... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/lanes.py:2425 claims_stop: finish checks the... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/lanes.py:3856 lane_paths: a file both sides... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/lanes.py:2129 finish_steps: a normal landing... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes.py:2404 each rerun after a red gate or a... -> notes.md
- Follow-up: note: .sdlc/config:1 the config here has no lane_generated: line, so a... -> notes.md
