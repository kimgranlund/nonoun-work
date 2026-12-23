---
id: T-1294
issue: 667
title: "four small fixes built and checked in the write-area trial"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1294-t1294
worktree: ../nonoun-work.wt/T-1294-t1294
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The four changes that passed their own check in the trial of `write_areas` are on main, unchanged.

## Context
The trial ran on private copies of this repository. Each change was built there from its own ticket and passed one independent verifier. This ticket brings them over without rebuilding them: the bench skill's cleanup step, the failure text of a unittest failure in `gate_receipt.py`, the CI wall time in ship-digest, and missing files in design skill links in `check-packaging.py`.

## Acceptance criteria
- [ ] 1. `plugins/sdlc/skills/bench/SKILL.md`: the cleanup step removes only the worktree the run made and has no repository-wide `git worktree prune`.
- [ ] 2. `plugins/sdlc/scripts/gate_receipt.py`: the failure text of a unittest failure ends with its own traceback, without the closing rule or the `Ran N tests` line; `gate_receipt.py selftest` passes.
- [ ] 3. `plugins/design/skills/ship-digest`: a CI run without a conclusion adds nothing to the CI wall time, even with a finish time; the skill's `scripts/check.mjs` has a case that fails without the change.
- [ ] 4. `scripts/check-packaging.py`: an inline link in a design skill to a file that does not exist fails and names the file and the link; `check-packaging.py` and `check-packaging.py --selftest` pass on this repository.
- [ ] 5. Nothing else changes, and one changelog entry per changelog names the four.

## Constraints
- Touch only the files below, plus one changelog fragment.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/skills/bench/SKILL.md`, `plugins/sdlc/scripts/gate_receipt.py`, `plugins/design/skills/ship-digest/**`, `scripts/check-packaging.py`
- Shared: `changelog.d/**`, `plugins/design/changelog.d/**`

## Outcome

2026-12-22 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: bfb4e1080c45
- Changed: see commits
- Commits: 337244f T-1294: four small fixes built and checked in the write-area trial; b1bd818 T-1294: the selftest is a flag; d4b409c T-1294: record lane T-1294-t1294
- Check: 1 bench cleanup removes only the run's worktree, no repository-wide prune: pass
- Check: 2 unittest failure text ends with its own traceback; selftest passes: pass
- Check: 3 a CI run without a conclusion adds no wall time; check.mjs has a case that fails without the change: pass
- Check: 4 a missing file in an inline design skill link fails, naming file and link; both commands pass here: pass
- Check: 5 nothing else changes, one changelog entry per changelog names the four: pass
- Follow-up: note: plugins/sdlc/skills/bench/SKILL.md:32 the claims that the command... -> notes.md
- Follow-up: note: the Goal's "unchanged" from the trial copies was not checked; the... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/check.sh:148 runs check-packaging.py without... -> notes.md
- Follow-up: fix-now: plugins/sdlc/hooks/block-stray-worktree.sh allows only... -> notes.md
