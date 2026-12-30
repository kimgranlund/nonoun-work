---
id: T-1461
issue: 918
title: "sdlc: the clean-up of a run never removes a checkout of someone else"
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
A run that ends removes its own temporary checkouts and nothing else.

## Intent
- Do: look at owner, lock and uncommitted work before the clean-up of `run.sh` removes a folder, and say the same rule in the factory text.
- Non-goals: a change to the folders a run makes; a change to `lanes.py sweep`.
- Done when: the criteria below hold.

## Context
At its end `plugins/sdlc/scripts/run.sh` (near line 591) goes through the checkouts under its own prefix, removes each with `git worktree remove --force --force` and then the folder with `rm -rf`. It does not look whether another process locked one, or whether it holds work that is not committed. `plugins/sdlc/scripts/wtroot.py` has the looks that other removals use. The factory text `plugins/sdlc/agents/factory.md` (near line 63) orders `lanes.py sweep --apply` without the exception for the lane of another session, which stands in `plugins/sdlc/references/while-work-runs.md`. Rows 1953 and 2124 of `docs/reports/2026-12-30-open-notes-sdlc.md`.

## Acceptance criteria
- [ ] 1. A locked checkout, one of another owner and one with uncommitted work stay after the run, and the run prints the path and the reason of each. Three cases, each red with the code of today.
- [ ] 2. The ordinary checkouts of the run are removed as before, also after a run that failed or was stopped.
- [ ] 3. The clean-up uses the looks of `wtroot.py` and has no second copy of them.
- [ ] 4. The factory text names the exception. The role files made from it are generated again and their check passes.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/run.sh`, `plugins/sdlc/scripts/wtroot.py`, `plugins/sdlc/agents/**`, `plugins/sdlc/adapters/**`, `.codex/agents/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #925, checked by nonoun-author at 56dd03b6c, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
