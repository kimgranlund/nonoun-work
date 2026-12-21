---
id: T-1239
issue: 574
title: "design: a one-target kit fails its own manifest check, and a held Escape may close two layers"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1239-t1239
worktree: ../nonoun-work.worktrees/T-1239-t1239
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The commands `ui-frameworks` gives a project work in that project, and one Escape press closes one layer.

## Context
From T-1206 and T-1199. In a kit made with `create-kit.mjs --target react`, `manifests.mjs --check` is reported to fail with X10, because the copied manifests still call the other targets built, while `SKILL.md` offers that command. Separately, `kit/behaviours/dismiss.js` line 36 dismisses on every Escape keydown and never reads `event.repeat`, while the `ui-interaction-dev` rules clarified in T-1199 allow one dismissal per physical press. That one was read, not run.

## Acceptance criteria
- [ ] For each of the three targets alone, the commands `SKILL.md` names for a copied kit exit 0. Show the base result first.
- [ ] With a dialog that holds an open menu, holding Escape through several repeats closes only the menu; releasing and pressing again closes the dialog. Show the base result first, and close this part as not reproduced if it already holds.
- [ ] A control that ignores `repeat` handling fails the new case.
- [ ] `node scripts/manifests.mjs --check` and the skill's own tests pass.

## Constraints
Local checks only.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: e34b68af668a
- Changed: see commits
- Commits: f8663cd T-1239: a held Escape closes one layer, and a one-target kit passes its own commands (#574); 2bd97bd T-1239: record lane T-1239-t1239
- Check: 1 For each of the three targets alone, the commands SKILL.md names for a copied kit exit 0, base re...: pass
- Check: 2 With a dialog holding an open menu, holding Escape closes only the menu; a new press closes the d...: pass
- Check: 3 A control that ignores `repeat` handling fails the new case: pass
- Check: 4 `node scripts/manifests.mjs --check` and the skill's own tests pass: pass
- Follow-up: note: the held Escape was run only on the Web Components and a bare... -> notes.md
- Follow-up: note: Firefox was not available on this host ENGINE=firefox failed at... -> notes.md
