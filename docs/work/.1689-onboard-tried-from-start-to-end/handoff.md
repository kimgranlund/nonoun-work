---
id: T-1689
issue: 1377
title: "sdlc: onboard is tried from start to end on a small sample"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
A reader who follows `onboard` for the first time reaches the result without guessing.

## Intent
- Do: Follow the text as written, on three made-up projects: an empty one, one with its own rule files, and one that was set up with an older version. Note every place where it leaves you to guess or is wrong, and repair these places.
- Non-goals: A new feature; a longer text where a clearer sentence is enough; a change to the description that starts the skill; paid calls; a change to the frozen first version of the block for the root file.
- Done when: the criteria below hold.

## Context
No test starts from the text of `onboard`. It writes into the project of a person, so a second run must change nothing. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. The first five trials of this kind (#1301 to #1305) each found faults that a reader meets at once. Work in a temporary folder, with only the text of the skill and no help from this repository.

## Acceptance criteria
- [ ] 1. The pull request lists each place: file and line, what you expected, what happened, and the repair. A place left as it is has a reason.
- [ ] 2. Every command in the text ran as written, or is marked with the system that it needs.
- [ ] 3. A second run with the repaired text, by a fresh agent or a fresh session, reaches the result. What it still had to guess is listed.
- [ ] 4. What can be checked without a model becomes a small test that is red on the text of today. If nothing can, the pull request says so.
- [ ] 5. No `SKILL.md` is longer than before, or the pull request says what the added lines prevent.
- [ ] 6. The rules that the second project had before are still there word for word, and a second run changes no file.

## Constraints
- Files: `plugins/sdlc/skills/onboard/**`
- Shared: `changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1689: The change was read, and the long check of the joined batch is green on the Mac. Commit c1e4725fa22e23e3d58213c14888518fb9458e9d is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
