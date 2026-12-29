---
id: T-1390
issue: 770
title: "sdlc: say before the start which tickets can run together"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: [T-1389]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1390-t1390
worktree: .worktrees/T-1390-t1390
---

## Goal
Say before the start which tickets can run together.

## Intent
- Do: a read-only command that takes tickets and says which can run at the same time, which files they share, and who joins those.
- Non-goals: starting lanes; guessing files that a ticket does not name.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #708. Wanted first by 2 of 9. Today `lanes.py open` refuses when a file is taken, `lanes.py list --overlap` looks at open lanes, and `Files:`, `Shared:` and `area:` lines exist. The question "which of these five can start now" is answered by hand. Nobody who uses write areas answered, so keep it small.

## Acceptance criteria
- [ ] 1. Input: ticket numbers. Output: groups that can run together within `max_writers`, for each excluded pair the file or area that is the reason, and an order from `depends:`.
- [ ] 2. Files on both `Shared:` lists do not separate two tickets. The output names them and says that one agent joins them at the end.
- [ ] 3. Open lanes and areas marked `alone` count. A ticket without a `Files:` line is listed as "not known" and never as free.
- [ ] 4. The output ends with one sentence: two tickets can still meet in behaviour without sharing a file.
- [ ] 5. Tests: a shared file, an own file, an area that runs alone, an open lane, a missing line, a dependency. Each rule is red alone when removed.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/lane_view.py`, `plugins/sdlc/scripts/lane_claims.py`, `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/lanes_tests/**`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `plugins/sdlc/references/worktrees.md`, `docs/references/sdlc-internals.md`
