---
id: T-1116
issue: 314
title: "explore-variants: isolate feedback drafts by exploration"
type: bug             # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1116-t1116
worktree: ../nonoun-work.worktrees/T-1116-t1116
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`explore-variants` keeps each exploration's feedback draft apart and detects a revised variant, so one review's verdict never appears in another (#307).

## Context
- Source: issue #307 (P0, a reproduced bug). The storage key in `plugins/design/skills/explore-variants/assets/feedback.js` uses document title and round, and choices are matched by variant id, so two same-titled pages on one origin share a draft.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Examples and fixtures are synthetic. Name no real product, person or private project. A skill in another plugin is named, never linked.
- Read `plugins/design/AGENTS.md` (Checks). A local change to a synced skill is named in its row there ("keep it on the next sync").
- The browser checks need Playwright in a scratch project (`plugins/design/AGENTS.md`, Checks); `node scripts/check.mjs <scratch>` runs them.

## Do
- Give each exploration a stable identity; include round and a variant revision in saved drafts and exported feedback; restore an unchanged exploration; keep rounds independent; detect a materially revised variant under a reused id and say how to recover or discard older drafts without silently applying them.
- Add the two-page regression (Panel and Toolbar, same title and origin) to the browser check: visible controls and exported JSON, and clearing one draft keeps the other.
- Audit fill-worksheet's storage with an equivalent fixture and record the result in the report; fix it only if it shares the defect and the fix is the same.

## Acceptance criteria
- With the fix reverted, the new two-page case fails; with it, `(cd plugins/design/skills/explore-variants && node scripts/check.mjs <scratch>)` passes (commands and output in the result).
- The exported JSON carries the exploration identity and variant revision, and SKILL.md's feedback section documents them and the stale-draft rule.
- The fill-worksheet audit result is in the report.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: e51d9ef47276
- Changed: see commits
- Commits: deda2a5 T-1116: explore-variants drafts keyed by exploration id and variant revision; 522f313 T-1116: record lane T-1116-t1116
- Check: 1 With the fix reverted the new two-page case fails; with it `node scripts/check.mjs <scratch>` passes: pass
- Check: 2 Exported JSON carries exploration identity and variant revision, SKILL.md documents them and the ...: pass
- Check: 3 The fill-worksheet audit result is in the report: pass
- Check: 4 `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` passes: pass
- Check: 5 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: the builder left the work as commit deda2a529 although the brief... -> notes.md
- Follow-up: note: fill-worksheet restores an old answer into a revised field label... -> notes.md
