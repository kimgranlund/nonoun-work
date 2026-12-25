---
id: T-1340
issue: 713
title: "sdlc: finish holds a resolved conflict to its files, and the Review sha line has a test"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-25
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1340-t1340
worktree: ../nonoun-work.wt/T-1340-t1340
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`lanes.py finish` keeps the promise of T-1311, criterion 3, and a test holds the rule of T-1331 on which commit a check judged.

## Intent
- Do: two corrections in `lane_landing.py` with their cases.
- Non-goals: the other notes on hand merges from T-1311; a change for commits that resolve no conflict.
- Done when: the criteria below hold.

## Context
T-1311 landed on 2026-12-25 at 01:36 with a pass on all five criteria. Three minutes later its verifier withdrew the pass on criterion 3, "A resolved conflict may touch only the files that were in conflict". In `rule_by_hand` the line marked `HAND-REGENERATED` takes the roadmap and the `lane_generated:` files out before the line marked `HAND-CONFLICT` looks for extra files. Seen by the verifier: a commit that resolved a conflict in `c.txt` and also changed `gen.txt` landed, and both were printed. `references/worktrees.md` and the help text of `finish` describe the exception.

The verifier of T-1331 found, after its pass was recorded, that `case_judged` stays green when the `^` before `Review sha:` in `judged_commit` is removed. The code is right; no case proves it.

## Acceptance criteria
- [ ] 1. A commit in the finish tree that resolves a conflict and also changes a `lane_generated:` file or the roadmap that was not in conflict stops the landing before main moves, and names the file. The same file in conflict is allowed.
- [ ] 2. A separate commit without a conflict may still change these files without a claim, as today.
- [ ] 3. `references/worktrees.md` and the help text say the same as the code.
- [ ] 4. A verifier brief with a sha quoted in the middle of a line after `Review sha:` counts as no such line. The case is red without the `^`.
- [ ] 5. Each rule has a case that fails when the rule is removed.

## Constraints
- Files: `plugins/sdlc/scripts/lane_landing.py`, `plugins/sdlc/scripts/lanes_tests/**`, `plugins/sdlc/scripts/lanes.py`
- Shared: `changelog.d/**`, `plugins/sdlc/references/worktrees.md`, `plugins/sdlc/AGENTS.md`

## Outcome

2026-12-25 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 02a05d08ab72
- Changed: see commits
- Commits: 4de351a T-1340: finish holds a resolved conflict to its files, and a case holds the Review sha line; 5b06f60 T-1340: record lane T-1340-t1340
- Check: 1 A resolved conflict that also changes a `lane_generated:` file or the roadmap not in conflict sto...: pass
- Check: 2 A separate commit without a conflict may still change these files without a claim: pass
- Check: 3 `references/worktrees.md` and the help text of `finish` say the same as the code: pass
- Check: 4 A sha quoted mid-line after `Review sha:` counts as no such line, and the case is red without the...: pass
- Check: 5 Each rule has a case that fails when the rule is removed: pass
- Follow-up: decide: plugins/sdlc/scripts/lane_landing.py:690 if finish is killed... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes_tests/landing.py the full lanes.py... -> notes.md
