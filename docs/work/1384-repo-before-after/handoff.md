---
id: T-1384
issue: 764
title: "dev-tools: repo-organization compares the product before and after a move"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1383]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1384-t1384
worktree: .worktrees/T-1384-t1384
---

## Goal
Repo-organization compares the product before and after a move.

## Intent
- Do: a script for the comparison that phase 1 describes, together with #746.
- Non-goals: building anything by itself; repairing.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #748. Wanted first by 4 of 9. Phase 1 already asks for three fresh builds, a comparison of paths and hashes, and a planted fault. #746 (T-1367) adds: try moved files in the program that really shows them, and keep the old list, the accepted differences and the new list together. That issue closes with this ticket, because the maintainer approved the merge. In one project a picture was missing after a trial move and every check but the website build passed.

## Acceptance criteria
- [ ] 1. Two commands: one stores the list of paths and hashes of a build outside the folders that get cleaned, one compares. Builds of the same state that differ are named first, and the comparison then says for which files it proves nothing.
- [ ] 2. The result separates missing, added, changed, accepted with a reason, and the same number with other members. A missing file fails although the count is right.
- [ ] 3. Uses that no build covers are listed by hand or from the map of mentions, each with tried, not tried or cannot try. The end result names those not tried.
- [ ] 4. Moved files that people open are tried in the program that shows them. The steps say how, with a page, a document and an extension as examples.
- [ ] 5. Old list, accepted differences and new list stay in one folder and name both commits.
- [ ] 6. Without a build it compares lists of files, links and collected tests.
- [ ] 7. Tests with a missing file at an equal count, a file that changes with each build, and an exception that no longer applies, each red alone.
- [ ] 8. Tried on Element Capture in a disposable copy: replay the 79 outputs from the revision before its move, expect the two known differences in the offline guide, and stop on a third. Then tried on a second project with other build tools, where a broken runtime reference is found although the file count is the same. What needed a login is listed as unverified with the step that would check it, and the maintainer accepts that list.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- Element Capture is private: nothing of its content goes into this repository.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/repo-organization/**`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`
