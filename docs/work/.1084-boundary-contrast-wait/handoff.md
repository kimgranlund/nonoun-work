---
id: T-1084
issue: 235
title: "wireframe-review boundary check waits for the transition"
type: bug             # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1084-t1084
worktree: ../nonoun-work.worktrees/T-1084-t1084
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The `wireframe-review` browser check `check-control-boundary-contrast.mjs` passes on Playwright 1.66.1, so release 1.0.55's CI design-browser job is green.

## Context
- Release CI run 50248316540 failed twice on this check only (28 checks, 1 failed); the check's inputs did not change since v1.0.54. CI installs an unpinned `playwright`, and 1.66.1 (published 2026-12-18 05:19 UTC) brought WebKit build v2413.
- Reproduced locally: Playwright 1.66.0 exits 0, 1.66.1 exits 1 at line 25. An instrumented copy shows only WebKit, dark scheme, sizes sm, md and lg: 500 ms after the mutation style is removed, `review-route-one` and `review-route-two` still read a mid-transition border (ratio 2.9 against 3.0). After 3 s every row passes.
- So the check's fixed `waitForTimeout(500)` assumes a transition finishes in 500 ms; the kit's rendering is not at fault.

## Do
- In `plugins/design/skills/wireframe-review/scripts/check-control-boundary-contrast.mjs`, replace the fixed 500 ms waits around the mutation with polling the audit until it holds, with a deadline of at most 5 s, and keep the assertion and its message when the deadline passes.
- Keep both negative controls (missing replacement focus outline, surface-matched boundary) failing as they do today.

## Acceptance criteria
- With a scratch Playwright 1.66.1 project, `node scripts/check-control-boundary-contrast.mjs <scratch>/node_modules/playwright "$(mktemp -d)"` run from the skill folder exits 0.
- The same command with Playwright 1.66.0 exits 0.
- `bash scripts/check-design.sh` exits 0 and `python3 scripts/check-packaging.py` prints `PASS`.

## Outcome

2026-12-18 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 9df755bdf8d9
- Changed: see commits
- Commits: f990e9f T-1084: boundary contrast check waits for the transition; 7a07965 T-1084: record lane T-1084-t1084
- Check: 1 Playwright 1.66.1 run exits 0: pass
- Check: 2 Playwright 1.66.0 run exits 0: pass
- Check: 3 `bash scripts/check-design.sh` exits 0 and check-packaging prints PASS: pass
- Follow-up: note: plugins/design/skills/wireframe-review/scripts/check-control-bounda... -> notes.md
