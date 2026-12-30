---
id: T-1474
issue: 945
title: "sdlc: a verdict from Codex names the commit it judged"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A lane whose check ran in Codex lands like a lane whose check ran in Claude Code.

## Intent
- Do: record the judged commit in the result of a verifier that `run.sh` starts.
- Non-goals: landing without a judged commit; a change to what a verdict is worth.
- Done when: the criteria below hold.

## Context
With `write_areas: on`, `lanes.py finish` compares the lane with the commit that the verifier judged. `dispatch.py prepare` writes that commit for Claude Code. `plugins/sdlc/scripts/run.sh` writes none, so `finish` always stops on a verdict from Codex. Row 2011 of `docs/reports/2026-12-30-open-notes-sdlc.md`; `plugins/sdlc/references/worktrees.md` says it as a known limit. #925 changes `run.sh`: build on its branch.

## Acceptance criteria
- [ ] 1. A verifier run by `run.sh` in a lane records the commit of the lane as it stood at the start of the run, with uncommitted work handled as `dispatch.py prepare` handles it. Both use the same code.
- [ ] 2. `finish` accepts such a verdict when the lane is unchanged, and stops when a file changed after the check. A case holds each, with a stand-in for the Codex program, and the first is red with the code of today.
- [ ] 3. A verdict without a commit, such as an old one, still stops with the present message.
- [ ] 4. The known limit is taken out of the guides, in every file that names it.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/run.sh`, `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/scripts/run_lifecycle.py`, `plugins/sdlc/scripts/lanes_tests/**`, `plugins/sdlc/references/worktrees.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #953, checked by nonoun-author at 5540c1581, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
