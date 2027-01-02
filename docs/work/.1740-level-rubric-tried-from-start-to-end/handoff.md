---
id: T-1740
issue: 1482
title: "sdlc: level-rubric, anchors and bench are tried from start to end on a small sample"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A reader who follows `level-rubric` for the first time reaches the result without guessing.

## Intent
- Do: Follow the text as written, on six made-up tasks from one typing error to a change across three programs. Note every place where it leaves you to guess or is wrong, and repair these places.
- Non-goals: A new feature; a longer text where a clearer sentence is enough; a change to the description that starts the skill; paid calls.
- Done when: the criteria below hold.

## Context
No test starts from the text of `level-rubric`. Two readers must give the same task the same level. Bench costs money, so go only as far as its text goes without a run. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining. Files that a generator of this repository writes are in scope when your change makes them stale. The first five trials of this kind (#1301 to #1305) each found faults that a reader meets at once. Work in a temporary folder, with only the text of the skill and no help from this repository.

## Acceptance criteria
- [ ] 1. The pull request lists each place: file and line, what you expected, what happened, and the repair. A place left as it is has a reason.
- [ ] 2. Every command in the text ran as written, or is marked with the system that it needs.
- [ ] 3. A second run with the repaired text, by a fresh agent or a fresh session, reaches the result. What it still had to guess is listed.
- [ ] 4. What can be checked without a model becomes a small test that is red on the text of today. If nothing can, the pull request says so.
- [ ] 5. No `SKILL.md` is longer than before, or the pull request says what the added lines prevent.
- [ ] 6. Two fresh readers give the six tasks the same levels, or the pull request names the sentence that let them differ. No level, model or effort changes.

## Constraints
- Files: `plugins/sdlc/skills/level-rubric/**`, `plugins/sdlc/skills/anchors/**`, `plugins/sdlc/skills/bench/**`
- Shared: `changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1740: The change was read, and the long check of the joined batch is green on the Mac. Commit 1828e7c0f5750298d39cc7a816467e6a7e1dfee3 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
