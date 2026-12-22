---
id: T-1284
issue: 653
title: "design: hide the Compare copy of every hidden control, not only a dropdown"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1284-t1284
worktree: ../nonoun-work.wt/T-1284-t1284
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
In Compare, every copied control hides and shows with the page's own control, whatever its type and however the page hides it.

## Context
Follow-up to #649 (T-1280), found by its builder and its verifier. `sync` in `plugins/design/skills/explore-variants/assets/feedback.js` follows the page's control only for a `select`, and only when the select itself is hidden. A hidden range, number or checkbox still shows its label and control in Compare, and so does any control inside a hidden wrapper. A copied button group (`data-fb-control-group`) has the same gap.

## Repro
1. In a copy of `scripts/check.page.html` add a range with `data-fb-control` and `hidden`, a select inside `<div hidden>`, and a `data-fb-control-group` with `hidden`.
2. Inline the page, open Compare, and look at the toolbar.

## Expected
None of the three leaves a label, control, gap or tab stop. Showing one again brings back one working copy.

## Acceptance criteria
- [ ] 1. A range, number and checkbox with `hidden` or `display: none`, a control inside a hidden wrapper, and a hidden button group leave no box, spacing or tab stop in Compare, in Chromium and WebKit. The old module fails the new checks in both engines.
- [ ] 2. Hiding or showing the control, its wrapper or its group while Compare is open, and reopening Compare, leaves exactly one working copy, and a change updates the source once.
- [ ] 3. A class that hides the control has its own check, and every existing check stays green: `node scripts/check.mjs "$PW" chromium,webkit` from the skill folder.

## Constraints
- A page control hidden only because its own card or Compare moved it must not count as hidden; say in the report how that is told apart.
- Keep one rule for all types; no second observer per type. Local fixtures only.
- Files: `plugins/design/skills/explore-variants/**`, `plugins/design/changelog.d/**`

## Outcome

2026-12-22 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: ef8fa008ea70
- Changed: see commits
- Commits: 64f27d5 T-1284: a fresh browser every 40 runs, so WebKit never stalls; 71c7595 T-1284: hide the Compare copy of every hidden control; d4bc455 T-1284: record lane T-1284-t1284
- Check: 1 A range, number and checkbox with `hidden` or `display: none`, a control in a hidden wrapper and ...: pass
- Check: 2 Hiding or showing the control, its wrapper or its group while Compare is open, and reopening, lea...: pass
- Check: 3 A class that hides the control has its own check, and every existing check stays green: pass
- Follow-up: note: plugins/design/skills/explore-variants/assets/feedback.js:369: a... -> notes.md
- Follow-up: note: plugins/design/skills/explore-variants/assets/feedback.js:493: a... -> notes.md
- Follow-up: note: the worktree hook refused the throwaway prefix the brief names it... -> notes.md
