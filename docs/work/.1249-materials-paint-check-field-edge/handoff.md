---
id: T-1249
issue: 589
title: "ui-materials: the paint check passes when the high-contrast rule of a field edge is removed"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1249-t1249
worktree: ../nonoun-work.worktrees/T-1249-t1249
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The paint check fails when any line of the forced-colours recipe is missing, or the recipe drops a line that does nothing.

## Context
`plugins/design/skills/ui-materials/references/line-and-mono.md` tells readers to add `.edge-field { border-color: CanvasText; }` under `forced-colors: active`. With only that line removed in a copy, `node scripts/check-paint.mjs <project-with-playwright> edges` still exits 0 (run 2026-12-21). The existing broken variant removes the whole block and is caught only through the overlay. The likely reason is that the browser already gives a real border a system colour in this mode, so the line may be redundant.

## Acceptance criteria
- [ ] Either a broken variant without that one line fails the check, or the line is removed from the recipe with the reason stated beside it.
- [ ] The focus outline line in the same block gets the same test: removed alone, it is caught, or it is dropped with a reason.
- [ ] `node scripts/check-paint.mjs <project-with-playwright>` passes, and `bash scripts/check-design.sh --changed main` and `git diff --check` pass.

## Constraints
Local checks only.

## Outcome

2026-12-21 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 9ed0c1071e80
- Changed: see commits
- Commits: 97d58ff T-1249: record lane T-1249-t1249
- Check: 1 A broken variant without the field border line fails the check, or the line is removed with a reason: pass
- Check: 2 The focus outline line gets the same test: pass
- Check: 3 `check-paint.mjs` with every case, `check-design.sh --changed main` and `git diff --check` pass: pass
- Follow-up: note: scripts/check-design-browser.sh:40 its comment says the other... -> notes.md
