---
id: T-1253
issue: 593
title: "fill-worksheet: Safari label position, CRLF autocomplete, titles after a resize, and two untested cases"
type: bug             # feature | bug | chore | spike | idea
status: proposed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
The small worksheet defects left over from T-1243 to T-1247 are fixed or shown not to exist.

## Context
Found by the verifiers of T-1245 and T-1246 and by the factory while checking 1.0.82.

1. In WebKit a field label (`.fw-legend`, a floated `legend`) sits across the top edge of its panel. Seen in a WebKit render.
2. Autocomplete matches a candidate name with its raw line endings, so a name with CRLF may never match typed text. Reported from reading the code, not reproduced: reproduce it first.
3. An index title that is open while the window is resized keeps its old position until the next scroll or hover (`placeTips`). Reported from reading, not reproduced.
4. No case in `scripts/check.mjs` uses a value with a lone CR. A T-1245 verifier breakage of that path was not caught.
5. No case covers the sideways clamp of an index title at the window edge.

## Acceptance criteria
- [ ] In WebKit, Chromium and Firefox a field label lies wholly inside its panel at 1440 and 390 px wide; the case fails on the present page in WebKit.
- [ ] Items 2 and 3 are each reproduced by a failing case and fixed, or the outcome says what was run and that the defect does not occur.
- [ ] A case with a lone CR, and a case with an index title that would cross the window edge, exist; each fails on a copy with its rule removed.
- [ ] `node plugins/design/skills/fill-worksheet/scripts/check.mjs <project-with-playwright> <browser>` passes in all three browsers, `reconcile` checks and `git diff --check` pass, and the design CHANGELOG Unreleased names the changes.

## Constraints
Local checks only. The worksheet JSON contract stays as it is.
