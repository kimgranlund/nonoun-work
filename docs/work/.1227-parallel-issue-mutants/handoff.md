---
id: T-1227
issue: 562
title: "chore: sdlc: run the ticket_issues.py selftest mutants in parallel"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1227-t1227
worktree: ../nonoun-work.worktrees/T-1227-t1227
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The `ticket_issues.py` selftest finishes in minutes, with every case and every mutant still checked.

## Context
`plugins/sdlc/scripts/ticket_issues.py` `selftest()` runs its `MUTANTS` one after another, and each one reruns every case in a copied plugin. Measured 2026-12-20 on the maintainer machine: 16 mutants took 33:18 at 90% of one CPU. The same job is in the full `check.sh`, so it sets the floor for every release check. Running the mutants in a pool of 7 on main (12 mutants) took 180 s with the same results. Each mutant runs in its own temporary copy with its own fake remote, so they do not share state.

T-1185 adds cases and mutants to this file in another lane. Change only `selftest()` and its helper, never the case or mutant lists.

## Acceptance criteria
- [ ] `python3 -B plugins/sdlc/scripts/ticket_issues.py selftest` exits 0 and prints one `mutant <label> red` line per entry of `MUTANTS`, in list order, with the unmutated cases run as well.
- [ ] A mutant that survives, a mutant whose site is not found once, and a mutant red on the wrong case each still fail the selftest with the present messages. Show each with a disposable copy.
- [ ] With at least 7 workers free, the run takes under 6 minutes on the maintainer machine; the report gives the time before and after.
- [ ] `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass.

## Implementation plan

### Step 1: Run the mutants in a bounded pool
level: L1

#### Do
Move one mutant's copy, run and verdict into a helper that returns its result lines, and map it over `MUTANTS` with `concurrent.futures.ThreadPoolExecutor`. Use at most 8 workers and never more than the CPU count. Print and collect results in list order. Keep `--no-mutants` and the red rule unchanged.

#### Verification
Run the selftest, then the three disposable copies of the second criterion.

## Constraints
Drop no case or mutant. Local checks only, with the fake gh; never contact real GitHub.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 410e3f211c1e
- Changed: see commits
- Commits: adec9db T-1227: run the ticket_issues.py selftest mutants in a bounded pool; 3cbc83c T-1227: record lane T-1227-t1227
- Check: 1 selftest exits 0 with one `mutant <label> red` line per MUTANTS entry in list order, unmutated ca...: pass
- Check: 2 a survivor, a missing site and a red on the wrong case each fail with the present messages: pass
- Check: 3 under 6 minutes with at least 7 workers free, and the report gives before and after: pass
- Check: 4 check.py and `git diff --check` pass: pass
