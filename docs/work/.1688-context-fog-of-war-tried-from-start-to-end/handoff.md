---
id: T-1688
issue: 1376
title: "context: context-fog-of-war is tried from start to end on a small sample"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
A reader who follows `context-fog-of-war` for the first time reaches the result without guessing.

## Intent
- Do: Follow the text as written, on a made-up record of one session in which the agent missed a rule file, and on a small project whose two rule files contradict each other. Note every place where it leaves you to guess or is wrong, and repair these places.
- Non-goals: A new feature; a longer text where a clearer sentence is enough; a change to the description that starts the skill; paid calls; real records of a person.
- Done when: the criteria below hold.

## Context
No test starts from the text of `context-fog-of-war`. It explains why an agent did not read something. A wrong cause sends the reader to repair the wrong file. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. The first five trials of this kind (#1301 to #1305) each found faults that a reader meets at once. Work in a temporary folder, with only the text of the skill and no help from this repository.

## Acceptance criteria
- [ ] 1. The pull request lists each place: file and line, what you expected, what happened, and the repair. A place left as it is has a reason.
- [ ] 2. Every command in the text ran as written, or is marked with the system that it needs.
- [ ] 3. A second run with the repaired text, by a fresh agent or a fresh session, reaches the result. What it still had to guess is listed.
- [ ] 4. What can be checked without a model becomes a small test that is red on the text of today. If nothing can, the pull request says so.
- [ ] 5. No `SKILL.md` is longer than before, or the pull request says what the added lines prevent.
- [ ] 6. The missed file and the contradiction are both named, and a cause that the record cannot show is marked as unknown.

## Constraints
- Files: `plugins/context/skills/context-fog-of-war/**`
- Shared: `plugins/context/changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1688: The change was read, and the long check of the joined batch is green on the Mac. Commit 1e7a1d1c3f4f57a8b8bb3dd1585e130358ce788a is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
