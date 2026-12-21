---
id: T-1251
issue: 591
title: "repo: a new skill without routing prompts passes the pull request checks and fails the release"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1251-t1251
worktree: ../nonoun-work.worktrees/T-1251-t1251
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A pull request that adds a skill without its routing prompts fails in the checks its author runs.

## Context
Every model-invocable skill needs two positive and one near-miss request in `scripts/context_review_probes.json`. Only `scripts/context_review.py selftest` checks that, and only the full `check.sh` runs it. The pull request template names `scripts/check-packaging.py`, which does not. It has happened three times: T-1174, `ui-style-frames` (1.0.82 was red on its first full run, fixed in `6b3046e96`) and pull request #587 (`ui-iconographer`).

## Acceptance criteria
- [ ] `python3 scripts/check-packaging.py` exits non-zero and names the skill and `scripts/context_review_probes.json` when a model-invocable skill lacks two positive and one near-miss probe. A negative control removes one probe in a copy and is caught.
- [ ] The rule has one home: `check-packaging.py` and `context_review.py selftest` use the same function.
- [ ] A skill with `disable-model-invocation: true` still needs no probe.
- [ ] `python3 scripts/check-packaging.py`, `python3 scripts/context_review.py selftest` and `git diff --check` pass.

## Constraints
Local checks only.

## Outcome

2026-12-21 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 58da75976e6a
- Changed: see commits
- Commits: 7a24134 T-1251: check-packaging fails a skill without routing probes; 1534920 T-1251: record lane T-1251-t1251
- Check: 1 check-packaging fails and names the skill and probes file: pass
- Check: 2 one home for the rule: pass
- Check: 3 `disable-model-invocation: true` needs no probe: pass
- Check: 4 the three checks pass: pass
