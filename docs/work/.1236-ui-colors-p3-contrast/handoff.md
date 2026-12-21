---
id: T-1236
issue: 571
title: "design: a P3 screen with increased contrast falls back to plain dark colors"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1236-t1236
worktree: ../nonoun-work.worktrees/T-1236-t1236
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
With `prefers-contrast: more`, every color variable keeps its contrast value on a Display P3 screen.

## Context
Found by T-1209's builder and confirmed 2026-12-20 on 1.0.76. With an empty request, `system.mjs` writes 149 variables in the plain dark P3 block and 107 in the dark contrast P3 block, both on the same root selector. The plain block is inside `@media (color-gamut: p3)`, after the sRGB contrast rules, so it wins for every variable the contrast block leaves out because it fits sRGB. For 53 of those the two modes differ: `--colors-indigo-3` paints L 0.3024 instead of 0.3162. The light pair leaves out variables the same way (13; how many differ was not counted). The contrast report in `system.json` reads the intended values, so it does not show this.

## Acceptance criteria
- [ ] A browser case emulating dark, `prefers-contrast: more` and `color-gamut: p3` reads the contrast value for every ramp variable, in the default CSS and with a scope list. The base fails for 53 variables.
- [ ] The same case holds for the light pair, and for the `.contrast-more` class rules.
- [ ] A control that leaves one variable out of the contrast P3 block is reported by name.
- [ ] `node plugins/design/skills/ui-colors/scripts/check.mjs` passes, and `plugins/design/CHANGELOG.md` names the change.

## Constraints
Local checks only.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 0025869f8921
- Changed: see commits
- Commits: 4b489c4 T-1236: a contrast mode keeps its values on a P3 screen (#571); 9b2cb9f T-1236: record lane T-1236-t1236
- Check: 1 Browser case (dark, contrast more, p3) reads the contrast value of every ramp variable, default C...: pass
- Check: 2 Same case for the light pair and the `.contrast-more` class rules: pass
- Check: 3 A control leaving one variable out of the contrast P3 block is reported by name: pass
- Check: 4 `node plugins/design/skills/ui-colors/scripts/check.mjs` passes and `plugins/design/CHANGELOG.md`...: pass
- Follow-up: note: dependents checked: python3 scripts/check-packaging.py PASS; node... -> notes.md
- Follow-up: note: redck.py deviations printed no process deviation: line. -> notes.md
