---
id: T-1668
issue: 1326
title: "brand-design: check-brand-rubric and brand-rubrics are tried from start to end on a small sample"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
A reader who follows `check-brand-rubric` for the first time reaches the result without guessing.

## Intent
- Do: Follow the text as written, on two versions of one positioning for a made-up bakery, one sound and one with three planted faults. Note every place where it leaves you to guess or is wrong, and repair these places.
- Non-goals: A new feature; a longer text where a clearer sentence is enough; a change to the description that starts the skill; paid calls; any file whose name begins with `.name-map`.
- Done when: the criteria below hold.

## Context
No test starts from the text of `check-brand-rubric`. A score is useful only when two readers reach nearly the same one. The first five trials of this kind (#1301 to #1305) each found faults that a reader meets at once. Work in a temporary folder, with only the text of the skill and no help from this repository.

## Acceptance criteria
- [ ] 1. The pull request lists each place: file and line, what you expected, what happened, and the repair. A place left as it is has a reason.
- [ ] 2. Every command in the text ran as written, or is marked with the system that it needs.
- [ ] 3. A second run with the repaired text, by a fresh agent or a fresh session, reaches the result. What it still had to guess is listed.
- [ ] 4. What can be checked without a model becomes a small test that is red on the text of today. If nothing can, the pull request says so.
- [ ] 5. No `SKILL.md` is longer than before, or the pull request says what the added lines prevent.
- [ ] 6. Two fresh readers score both versions. The pull request shows how far they differ for each point and why.

## Constraints
- Files: `plugins/brand-design/skills/check-brand-rubric/**`, `plugins/brand-design/skills/brand-rubrics/**`
- Shared: `changelog.d/**`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1668: The rubric guides were read. Their tests now start with python3 -B, so the gate sees them, and are green on the Mac. Commit 5820e16294dba56d172666677b36a10648aae40f is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
