---
id: T-1480
issue: 957
title: "repository: attaching the worksheet builder to an older release uses the code of that release"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
The step that attaches the worksheet builder can be repeated for any release that already has it.

## Intent
- Do: build the file from the tag with the code of the tag.
- Non-goals: attaching the file to releases before 1.0.96; a change to the file itself.
- Done when: the criteria below hold.

## Context
Note of the check of T-1380 in `docs/work/NOTES.md`: `attach` in `scripts/worksheet-bundle.mjs` takes the sources from the tag and the bundling code from the checkout. After a change to the script a repeat for an older tag builds another file, and the comparison with the attached one fails.

## Acceptance criteria
- [ ] 1. After a change to the bundling code, `attach` for an older tag with both files attached says that the copy matches. A case with a stand-in for `gh` holds it and is red with the code of today.
- [ ] 2. For a tag without the script the command stops with one line that says so, and changes nothing on GitHub.
- [ ] 3. A copy that was really changed on GitHub is still found and named.
- [ ] 4. Step 17 of `docs/references/release.md` needs no other command. No real release is touched in this ticket.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/worksheet-bundle.mjs`, `docs/references/release.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #963, checked by nonoun-author at e36225e69, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
