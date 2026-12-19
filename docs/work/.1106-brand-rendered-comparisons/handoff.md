---
id: T-1106
issue: 297
title: "make-brand-guidelines: rendered comparison rounds with kept proofs"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1105]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1106-t1106
worktree: ../nonoun-work.worktrees/T-1106-t1106
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`make-brand-guidelines` offers a rendered comparison mode: each A to D card pairs with an inspectable proof and a stable id, so the exact version chosen is on record (#281).

## Context
- Source: issue #281 (P0).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/brand-design/AGENTS.md` before editing. A local change from the source is recorded there as earlier tickets did. A skill in another plugin is named, never linked. Never open a `.name-map*` file.
- Examples and fixtures are synthetic. Name no real brand, client or person.
- Targets: `plugins/brand-design/skills/make-brand-guidelines/SKILL.md` and `skills/brand-guidelines/references/the-loop.md`. Keep the A to D choices, foundation, rationale and citations.

## Do
- Add the mode: a mark round with four drawings at the same sizes, scale and backgrounds plus a text equivalent each; guidance for type (identical copy), color (identical artwork) and expression (comparable applications); a revision or blend rendered for confirmation with the earlier proof id kept in history; resume naming the exact proof selected; and a stated fallback to the text workflow when rendering or persistence is unavailable.
- If the ledger records the proof id, use the fields T-1105 adds or a plain `proof` field, documented.

## Acceptance criteria
- the-loop.md and make-brand-guidelines/SKILL.md describe the rendered mode, the stable proof id, revision history and the text fallback.
- If `guidelines_ledger.py` changed, `(cd plugins/brand-design && python3 -I scripts/guidelines_ledger.py selftest)` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 7e686f10ab2c
- Changed: see commits
- Commits: 8e9ae70 T-1106: brand guidelines rendered comparison mode with stable proof ids; b087ea2 T-1106: record lane T-1106-t1106
- Check: 1 the-loop.md and make-brand-guidelines/SKILL.md describe the rendered mode, the stable proof id, r...: pass
- Check: 2 `(cd plugins/brand-design && python3 -I scripts/guidelines_ledger.py selftest)` passes: pass
- Check: 3 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: plugins/brand-design/scripts/guidelines_ledger.py coverage... -> notes.md
