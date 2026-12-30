---
id: T-1556
issue: 1115
title: "sdlc: an example handoff for work that moves to another session or account"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A new session can go on safely without the earlier chat, and does not take over a checkout that belongs to somebody else.

## Intent
- Do: Add one worked example to the references of `handoff-format` and a fixture with fault cases. It covers the part of #743 that needs no real project.
- Non-goals: The two trials in real projects that #743 asks for: they stay open there. A change of the roles, of result files or of the format itself. Real names, paths or receipts from a project.
- Done when: the criteria below hold.

## Context
#743 describes the need and has one comment with a test that separates two questions: can we find the evidence again, and what does it prove about the present commit. `references/multi-target-release.md` with `release-fixture.py` is the model for an example with a fixture. `SKILL.md` has about 500 characters of room left.

## Acceptance criteria
- [ ] 1. The example names: the commit that counts and how it was read, the branch and checkout of each owner, work that only exists on one machine, files that Git ignores, approvals with the version they are for, running automations with their owner, the next step, and what stops the work. It keeps observed earlier apart from true now, each with its date.
- [ ] 2. A fixture makes disposable repositories for four cases: everything is there; the old machine cannot be reached; the checkout belongs to somebody else; a receipt is there but belongs to an earlier commit. A script gives for each case the first safe step, and only the first case allows writing. One test for each.
- [ ] 3. In the fourth case the answer says that the evidence was found and that the present commit is not verified. With a matching receipt and an open question of ownership it still allows no writing.
- [ ] 4. `SKILL.md` links the example in one line and stays under its limit. The generated copies for both hosts are current.
- [ ] 5. A fresh reader who gets only the example handoff names owner, evidence, first step and stop. The report has the answers, and says that this was no real project.

## Constraints
- Files: `plugins/sdlc/skills/handoff-format/SKILL.md`, `plugins/sdlc/skills/handoff-format/references/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1556: Read in full and tested in batch 5. The example and the five practice cases follow the rules for a moved session. Commit 0a64a13a6d3560465867d736a4116160ac515943 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
