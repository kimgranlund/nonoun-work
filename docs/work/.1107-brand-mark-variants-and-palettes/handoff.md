---
id: T-1107
issue: 298
title: "brand-guidelines: mark variants, true knockouts and palette proofing"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1106]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1107-t1107
worktree: ../nonoun-work.worktrees/T-1107-t1107
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The guided choice loop specifies production mark variants with a true knockout check, and a palette proofing protocol on identical artwork (#283, #285).

## Context
- Sources: issues #283 (P1) and #285 (P1). Both extend `skills/brand-guidelines/references/the-loop.md`; runs after T-1106, which edits the same file.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/brand-design/AGENTS.md` before editing. A local change from the source is recorded there as earlier tickets did. A skill in another plugin is named, never linked. Never open a `.name-map*` file.
- Examples and fixtures are synthetic. Name no real brand, client or person.

## Do
- #283: permitted uses, minimum sizes, background suitability and filenames for a solid mark, knockout, reverse knockout and standalone symbol; proofs on light, dark, saturated and checkerboard backgrounds kept out of exports; an alpha sample check at interior points of tile, symbol and outside; a painted-white substitute that the check fails; an editable master per drawing.
- #285: one reference palette with mapped roles, alternatives swapped on the same compositions, a check that catches a geometry change disguised as a palette change, grayscale and contrast proofs, exploration scoped away from production tokens, exported swatches matched to the values shown, and an example of a functional action color that differs from the signature ink for label contrast, with role, measure and approval.
- If the alpha check is a script, add it with a selftest and the painted-white negative control.

## Acceptance criteria
- the-loop.md holds both sections, each naming its negative case (painted white; geometry change).
- Any new script passes its selftest with its negative control.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 88e6e24667ba
- Changed: see commits
- Commits: 330b93f T-1107: brand-guidelines mark variants, true knockouts and palette alternatives; b4a5501 T-1107: record lane T-1107-t1107
- Check: 1 the-loop.md holds both sections, each naming its negative case (painted white; geometry change): pass
- Check: 2 Any new script passes its selftest with its negative control: pass
- Check: 3 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: plan gate 1 production table: master, optical size, inks... -> notes.md
- Follow-up: note: plan gate 2 SVG and PNG alpha at tile, symbol, outside; knockout... -> notes.md
- Follow-up: note: plan gate 3 two alternatives on mapped roles, displaced shape... -> notes.md
- Follow-up: note: plan gate 4 swatch match, functional action color with label... -> notes.md
- Follow-up: note: plan Verify gate selftest with failing control; ledger selftest... -> notes.md
- Follow-up: note: source #283 and #285 checkboxes: all met by the sections above... -> notes.md
- Follow-up: note: confirmation 1: plugins/brand-design/scripts/mark_alpha.py imports... -> notes.md
- Follow-up: note: confirmation 2: "Fernwork" is labelled synthetic in the base-sha... -> notes.md
