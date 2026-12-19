---
id: T-1100
issue: 275
title: "context-system: guidance reachability from the canonical entry"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1100-t1100
worktree: ../nonoun-work.worktrees/T-1100-t1100
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`context-system` can check that every declared guidance file is reachable from the canonical entry by its full repository path, so a detached contract or a broken guidance link fails (#264).

## Context
- Source: issue #264 (P0). Today `check_links.py --strict` passes all four mutations in the issue's table.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/context/AGENTS.md` before editing. `context-system` is synced from a MacBook source: name each local change in its row there ("keep on the next sync"), as T-0954 and T-0996 did.
- Examples and fixtures are synthetic. Name no real product, person or private project.
- Target: `plugins/context/skills/context-system/scripts/check_links.py` (an opt-in mode or flag), its tests under `tests/`, and the Tools table in SKILL.md.

## Do
- Add an opt-in reachability check: start at the canonical entry, resolve each route relative to its source, traverse only guidance links, use repository-relative paths as identities, end on cycles and report detached ones, check declared guidance under `tests/` while invalid fixture content stays excluded, accept an explicit route to a source file as an endpoint.
- Keep the default link check unchanged for arbitrary file sets. Say in the docs that static reachability is not evidence a fresh agent followed the route.

## Acceptance criteria
- A new test builds the connected fixture (passes) and the four mutations from the issue (each fails with the affected path and a repair hint), plus a detached cycle.
- `(cd plugins/context/skills/context-system && python3 -B -m unittest discover -s tests)` passes.
- SKILL.md's Tools table names the new mode.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 9080c9c58c87
- Changed: see commits
- Commits: d7b8832 T-1100: context-system route reachability from the canonical entry; 844ea21 T-1100: record lane T-1100-t1100
- Check: 1 New test builds the connected fixture (passes), the four issue mutations (each fails with affecte...: pass
- Check: 2 `(cd plugins/context/skills/context-system && python3 -B -m unittest discover -s tests)` passes: pass
- Check: 3 SKILL.md's Tools table names the new mode: pass
- Check: 4 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: plugins/context/skills/context-system/scripts/check_links.py... -> notes.md
