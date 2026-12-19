---
id: T-1097
issue: 272
title: "architect: contract versions and permission lifecycle"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1097-t1097
worktree: ../nonoun-work.worktrees/T-1097-t1097
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`architect` guides two lifecycle designs: compatibility across versions of persisted or transported contracts (#258), and permission scope, ownership and cleanup across an operation (#262).

## Context
- Sources: issues #258 (P0) and #262 (P1).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Put each worked example in a `references/` file of the skill and add one pointer line to SKILL.md, so the skill body and the sdlc skill listing stay inside their caps (`scripts/check-packaging.py`). These skills are preloaded into roles: keep the pointer short.
- Examples are synthetic and project-neutral. Name no real product, person or private project.
- Read `plugins/sdlc/AGENTS.md` (Checks) before editing.
- Targets: `plugins/sdlc/skills/architect/` (new `references/`), the technical architecture example in `plugins/sdlc/skills/decompose/references/technical-architecture.md` for #258, and `plugins/sdlc/skills/build/SKILL.md` for the #262 acceptance cases.

## Do
- #258: the version matrix (legacy writer to current reader, current to current, current to legacy, malformed to current) with preserve, degrade, migrate or reject per case; a frozen legacy fixture and a separate current one; the field traced through validators, previews, importers and alternate encoders; a current-only reader that passes its round trip and fails the legacy fixture; prediction versus a run against a real older reader.
- #262: target identity, requested scope, grant owner, lifetime, revalidation point and cleanup; denial, cancellation, revocation, navigation and changed selection (two documents with one URL); a pre-existing grant survives cleanup; cleanup failure reported with a recovery action; mocked policy tests apart from a native prompt check; a stale target as the negative control.

## Acceptance criteria
- `plugins/sdlc/skills/architect/SKILL.md` links both references, and each states its negative control.
- `decompose/references/technical-architecture.md` links the compatibility reference, and `build/SKILL.md` names the permission acceptance cases or links them.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` passes.
- `python3 plugins/sdlc/scripts/prompt_lint.py` and `python3 scripts/check-packaging.py` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: ffe8e28e953d
- Changed: see commits
- Commits: 7d7e3f9 T-1097: architect references for contract compatibility and permission lifecycle; d8f8fa0 T-1097: record lane T-1097-t1097
- Check: 1 architect/SKILL.md links both references and each states its negative control: pass
- Check: 2 technical-architecture.md links the compatibility reference, and build/SKILL.md names or links th...: pass
- Check: 3 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` passes: pass
- Check: 4 `python3 plugins/sdlc/scripts/prompt_lint.py` and `python3 scripts/check-packaging.py` pass: pass
- Follow-up: note: the technical-architecture.md and build/SKILL.md pointers are... -> notes.md
