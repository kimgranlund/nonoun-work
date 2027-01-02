---
id: T-1685
issue: 1360
title: "brand-design: check-brand-orientation, make-brand-stack and make-brand-muse are tried from start to end on a small sample"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
A reader who follows `make-brand-stack` for the first time reaches the result without guessing.

## Intent
- Do: Follow the text as written, on the finished material of the made-up bakery from #1324, with one layer missing and one that contradicts another. Note every place where it leaves you to guess or is wrong, and repair these places.
- Non-goals: A new feature; a longer text where a clearer sentence is enough; a change to the description that starts the skill; paid calls; any file whose name begins with `.name-map`.
- Done when: the criteria below hold.

## Context
No test starts from the text of `make-brand-stack`. The first says where a brand stands, and the other two build on it. Start after #1324. The first five trials of this kind (#1301 to #1305) each found faults that a reader meets at once. Work in a temporary folder, with only the text of the skill and no help from this repository.

## Acceptance criteria
- [ ] 1. The pull request lists each place: file and line, what you expected, what happened, and the repair. A place left as it is has a reason.
- [ ] 2. Every command in the text ran as written, or is marked with the system that it needs.
- [ ] 3. A second run with the repaired text, by a fresh agent or a fresh session, reaches the result. What it still had to guess is listed.
- [ ] 4. What can be checked without a model becomes a small test that is red on the text of today. If nothing can, the pull request says so.
- [ ] 5. No `SKILL.md` is longer than before, or the pull request says what the added lines prevent.
- [ ] 6. The missing layer and the contradiction are both named, and nothing is made up to fill the gap.

## Constraints
- Files: `plugins/brand-design/skills/check-brand-orientation/**`, `plugins/brand-design/skills/make-brand-stack/**`, `plugins/brand-design/skills/make-brand-muse/**`
- Shared: `changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1685: The change was read, and the long check of the joined batch is green on the Mac. Commit 60ae834a04c0603f7775ade777d301fc4e680b01 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
