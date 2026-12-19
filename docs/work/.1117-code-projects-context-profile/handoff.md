---
id: T-1117
issue: 315
title: "code-projects: follow the repository's context profile"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1102]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1117-t1117
worktree: ../nonoun-work.worktrees/T-1117-t1117
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`code-projects` follows the repository's chosen context profile through setup, memory and routing checks, so a lean repository keeps its layout (#308).

## Context
- Source: issue #308 (P0). `skills/context` asks for an index in every top-level folder and root `INDEX.md` and `CONTEXT.md`, and `skills/memory` sends facts to root `CONTEXT.md` with memory off. The lean profile comes from T-1102 (#277).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Examples and fixtures are synthetic. Name no real product, person or private project. A skill in another plugin is named, never linked.
- Read `plugins/code-projects/AGENTS.md`. `context-system` (context plugin) is the authority on folder conventions; code-projects must still work when that plugin is absent.

## Do
- Make setup and the routing check follow the declared profile and explicit local conventions, and memory route a fact to an existing project-designated location when memory is off. Document how conflicting conventions are resolved, with no automatic migration.
- Add a lean fixture (root `AGENTS.md`, a direct route to a demo, a local authored index) and keep one for the full layout: setup and routing pass on both without creating extra files; a broken route still fails; an authored index survives refresh.

## Acceptance criteria
- `skills/context` and `skills/memory` state the profile rule, and neither requires root `INDEX.md` or `CONTEXT.md` for a lean repository.
- Both fixtures and the broken-route case run from a command in the result.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 04c403dbecd4
- Changed: see commits
- Commits: 10fbeb9 T-1117: code-projects follows the repo's declared context profile; memory-off facts go to the designated home; 8010b75 T-1117: record lane T-1117-t1117
- Check: 1 `skills/context` and `skills/memory` state the profile rule, and neither requires root `INDEX.md`...: pass
- Check: 2 Both fixtures and the broken-route case run from a command in the result: pass
- Check: 3 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: plugins/code-projects/tests/test_context_profile.py:83 models... -> notes.md
- Follow-up: note: plan gate, memory-off fact plus fresh session issue 315 check 1... -> notes.md
- Follow-up: note: plan gate, setup and refresh twice with one authoritative copy and... -> notes.md
- Follow-up: note: plan gate, full-profile control: partly met -> notes.md
- Follow-up: note: plan gate, rename the demo target and show the failure with the... -> notes.md
- Follow-up: note: plan gate, ambiguous home surfaced before anything is created: met -> notes.md
- Follow-up: note: plan gate, no dependency on the Context plugin or the T-1123... -> notes.md
- Follow-up: note: plan gate, lean fixture modeled on... -> notes.md
- Follow-up: note: plan gate, check-packaging.py and git diff --check: met criterion 3 -> notes.md
