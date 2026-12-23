---
id: T-1287
issue: 660
title: "sdlc: a verdict counts only for the commit it judged"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1286]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1287-t1287
worktree: ../nonoun-work.wt/T-1287-t1287
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A verifier judges one fixed commit, and its pass counts only while the lane still holds that commit's content.

## Intent
- Do: pin the lane when a verifier is prepared; refuse to land a lane that changed after its verdict.
- Non-goals: a new verdict value, a change to what a verifier checks, claims.
- Done when: the criteria below hold.

## Context
Design: `docs/planning/sdlc/write-areas.md`, rule 6. `lanes.py ready` (T-0590) pins a lane's state as `refs/sdlc/ready/<id>`, uncommitted work included, and `dispatch.py prepare verifier` hands that sha to the verifier as `Review sha:`. `tickets.py close` calls a pass stale only when a newer builder result exists (T-1187), so a solo's later edit or a merge of main does not count. A factory that builds with solo lanes never runs `ready`, so its verifiers read the live folder. On 2026-12-22 main was merged into the T-1282 lane while its verifier was working there.

It depends on T-1286 only because both change `lanes.py`.

## Acceptance criteria
- [ ] 1. With the setting on, `dispatch.py prepare verifier` for a ticket's lane pins the lane's present state when no fresh pin exists, and the prompt carries `Review sha:`. A lane with uncommitted work is pinned with that work.
- [ ] 2. `lanes.py finish` stops before any commit or merge when the lane's content differs from the commit its newest pass judged. It names the changed files and says to verify again.
- [ ] 3. Files the pipeline itself writes after the verdict (run records, the ticket's own handoff and front matter) do not count as a change, and a source file beside them does.
- [ ] 4. Merging main into the lane during or after the check counts as a change.
- [ ] 5. A second verifier after a fix gets a new pin, and an earlier pass cannot land the fixed lane.
- [ ] 6. With the setting off, the existing `lanes.py` and `dispatch.py` selftests pass unchanged.

## Constraints
- Off unless `.sdlc/config` has `write_areas: on`; without it every command prints and does what it does today.
- Each new guard has a case that fails when the guard is removed.
- Use the ready ref that exists; no second kind of pin.
- Files: `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/agents/**`, `plugins/sdlc/adapters/codex/agents/**`, `plugins/sdlc/references/worktrees.md`
- Shared: `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`, `changelog.d/**`

## Outcome

2026-12-22 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: ee58bc5a7ecf
- Changed: see commits
- Commits: c740026 T-1287: a verdict counts only for the commit it checked; cb6a448 T-1287: record lane T-1287-t1287
- Check: 1 prepare pins the lane and the prompt carries `Review sha:`, uncommitted work included: pass
- Check: 2 finish stops before any commit or merge and names the files: pass
- Check: 3 pipeline files do not count and a source file beside them does: pass
- Check: 4 merging main into the lane counts, during or after the check: pass
- Check: 5 a second verifier gets a new pin and an earlier pass cannot land the fixed lane: pass
- Check: 6 with the setting off, existing selftests pass unchanged: pass
- Follow-up: fix-now: docs/planning/sdlc/write-areas.md:7 still says rules 6 and 7 are... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes.py:3483 RUN_RECORD lets a file with a... -> notes.md
- Follow-up: note: main moving without a merge into the lane still lands observed -> notes.md
- Follow-up: note: an ignored file added after the pass is not named by the verdict... -> notes.md
- Follow-up: note: a pass copied from another scratch repo stopped on cannot read the... -> notes.md
- Follow-up: decide: with write_areas: on, a run.sh Codex verdict has no review_sha, so... -> notes.md
- Follow-up: note: a two-step chain ticket in my scratch solo lane stopped at land... -> notes.md
- Follow-up: note: not tested: fanout.py land by hand, tickets.py close and finish... -> notes.md
- Follow-up: note: the base control used git archive into the scratch dir, because the... -> notes.md
- Follow-up: note: a ready ref is now also made by a verifier prepare, so lanes.py... -> notes.md
- Follow-up: note: a merge of main that changes no file outside the ticket handoff and... -> notes.md
- Follow-up: note: the selftest shard call passed the 598 s foreground cap and the... -> notes.md
