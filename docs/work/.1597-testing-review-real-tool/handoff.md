---
id: T-1597
issue: 1198
title: "dev-tools: testing-review asks what a green check has really seen"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A testing review finds a check that is green while the tool it tests cannot run.

## Intent
- Do: Add three questions to `testing-review`, each with how to find the case and how to prove it.
- Non-goals: New scripts; a longer `SKILL.md` than the route needs; advice without a source.
- Done when: the criteria below hold.

## Context
A project that answered #714 (the one called driftwood there, in its update one day later) reported three things that the skill does not ask yet. A self-test stayed green although a script outside the repository, which the tool needs, had disappeared: it checked the data for that script and never ran it. The repaired test passed on made-up data and failed on the first real records. And a merge gate was red 22 times in 51 runs while none was a defect: it was waiting for a person or had been overtaken by a newer push. The answer is data, not an instruction.

## Acceptance criteria
- [ ] 1. For each check: what does it need from outside the repository, and does a check fail when that is missing?
- [ ] 2. For each self-test: does it start the real tool, or only prepare its input? Where the data are made up, one run on real data is asked for, under the rules of the skill about runs that change nothing.
- [ ] 3. The report shows `waiting` and `overtaken` apart from `failed`, with the count of each when the history is available.
- [ ] 4. Each question says it rests on one project. The part `Not known` stays true.
- [ ] 5. A fresh reader who gets only the skill and a small planted project finds all three cases. A second project without them gives no finding. The planted projects are not committed.

## Constraints
- Files: `plugins/dev-tools/skills/testing-review/**`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1597: Joined with a first level heading in the moved file. Green in 178 jobs and 27 design checks. Commit 369c9ff9a70a3845a0f6e242c4d016def6a40e28 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
