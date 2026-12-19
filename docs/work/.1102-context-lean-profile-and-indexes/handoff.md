---
id: T-1102
issue: 277
title: "context-system: lean repo profile and authored task indexes"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1100, T-1101]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1102-t1102
worktree: ../nonoun-work.worktrees/T-1102-t1102
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`context-system` offers a lean, opt-in routing profile for existing software repositories, and lets an `INDEX.md` declare whether it is an authored task index or a generated inventory (#265, #266).

## Context
- Sources: issues #265 (P0) and #266 (P1). Both target the Folder contracts section of `references/routing/entry-files.md`; #265 also asks for a pointer from `icm-architect`.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/context/AGENTS.md` before editing. `context-system` is synced from a MacBook source: name each local change in its row there ("keep on the next sync"), as T-0954 and T-0996 did.
- Examples and fixtures are synthetic. Name no real product, person or private project.
- Runs after T-1100, whose reachability check is the validation both issues reference.

## Do
- #265: the profile with a small example (a routing-only app hub, a package with a runtime contract, a design area needing both, a demo linked straight to source); how to choose it and keep an existing convention with no implicit migration; no mandatory root `INDEX.md` or `CONTEXT.md`; a single-surface edit and a shared contract change walked through. Full ICM stays as is.
- #266: how an index declares its role; an authored route as task, destination and condition; one example each of an authored index, a generated inventory and an area with both, each file with one owner; repos that generate `INDEX.md` keep working.
- Where the T-1100 check applies, show that removing the only path to a required contract fails, and that a moved authoritative file fails a stale route even when another file has the same name.

## Acceptance criteria
- `references/routing/entry-files.md` holds the profile and the index roles, and `plugins/context/skills/icm-architect/SKILL.md` links the profile.
- The example fixtures run through the reachability check from T-1100: the healthy example passes, the removed-route and moved-file cases fail (commands in the result).
- `(cd plugins/context/skills/context-system && python3 -B -m unittest discover -s tests)` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 745e7225fd2a
- Changed: see commits
- Commits: d7fc26e T-1102: context-system lean repository profile with a fixture and route tests; a9ed9cb T-1102: record lane T-1102-t1102
- Check: 1 entry-files.md holds the profile and index roles; icm-architect links the profile: pass
- Check: 2 fixtures through the T-1100 reachability check: pass
- Check: 3 `(cd plugins/context/skills/context-system && python3 -B -m unittest discover -s tests)`: pass
- Check: 4 `python3 scripts/check-packaging.py` and `git diff --check`: pass
- Follow-up: note: fixtures/lean-repo/ has no CLAUDE.md or AGENTS.md under source... -> notes.md
