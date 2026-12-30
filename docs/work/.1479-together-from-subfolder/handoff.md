---
id: T-1479
issue: 956
title: "sdlc: the answer which tickets can run together is right from any folder"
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
The command that says which tickets can run together gives the same answer everywhere in the repository, with the true reason.

## Intent
- Do: repair the two gaps below in `plugins/sdlc/scripts/lane_view.py` and give one of its rules a real case.
- Non-goals: a change to the rules by which tickets are held apart.
- Done when: the criteria below hold.

## Context
Notes of the check of T-1390 in `docs/work/NOTES.md`. `together` started in `plugins/sdlc` calls every ticket `not known`, because it reads `Path(cwd, ".sdlc")`; `lanes.py open --dry-run` says the same from there. A ticket that waits only because `max_writers` is reached stands under "after the open lanes", though one landing is enough. Without `into=` the function `beside` fails its case only by a crash.

## Acceptance criteria
- [ ] 1. From the root, from a subfolder and from a lane worktree the answer names the same tickets with the same reasons. The same holds for `open --dry-run`.
- [ ] 2. A ticket held only by the number of writers says so, and says that one landing frees a place.
- [ ] 3. Each rule has a case that is red without it, by a wrong line and not by a crash.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/lane_view.py`, `plugins/sdlc/scripts/lane_opening.py`, `plugins/sdlc/scripts/lanes_tests/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #961, checked by nonoun-author at 990ba35a4, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
