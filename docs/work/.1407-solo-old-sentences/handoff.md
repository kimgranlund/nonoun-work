---
id: T-1407
issue: 798
title: "sdlc: four guides still say that a solo starts as a headless session"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
The guides say how a solo starts today.

## Intent
- Do: read the four places below and correct what is no longer true on Claude Code. Keep what is still true for Codex.
- Non-goals: other guides; changing how a solo starts.
- Done when: the criteria below hold.

## Context
Found by the trial of T-1386 on this repository. On Claude Code a solo starts as a sub-agent through the Agent tool; these places still describe a headless session: `docs/references/sdlc-internals.md:337` and `:424`, `plugins/sdlc/agents/solo.md:46` (with three generated copies). The description of `plugins/sdlc/agents/filer.md` says "use after a task finishes", and the filer runs only when asked.

## Acceptance criteria
- [ ] 1. Each place says what the code does, with the line of the code named in the report. Claude Code and Codex are kept apart.
- [ ] 2. The generated copies are generated again, and `codex_roles.py generate --check` passes.
- [ ] 3. The description of the filer says that it runs only when asked, and the routing check still passes.

## Constraints
- Files: `plugins/sdlc/agents/solo.md`, `plugins/sdlc/agents/filer.md`, `plugins/sdlc/agents/**`, `plugins/sdlc/adapters/codex/**`
- Shared: `docs/references/sdlc-internals.md`, `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Pull request #834, commit 73cff5c0b, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
