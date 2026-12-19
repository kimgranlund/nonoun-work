---
id: T-1150
issue: 350
title: "browser-extension-verify: resize and focus waits name their step"
type: bug             # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1150-t1150
worktree: ../nonoun-work.worktrees/T-1150-t1150
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Every wait in `browser-extension-verify/scripts/verify-frames.mjs` that times out names its own step, including the resize and focus-return waits.

## Context
- From the T-1143 verifier: lines 155 and 168 still end in `.catch(() => {})`, so a timeout there is swallowed and the following check reports it instead of the wait by step name.
- T-1143 gave every wait one named timeout (`VERIFY_FRAMES_TIMEOUT_MS`); keep that.
- Chromium runs go through `gate_lock` with a scratch Playwright project outside the repo.
- outcome metric: with the clamp or focus-return broken in a scratch copy, the output names the resize or focus step; before: a later check reports it.

## Acceptance criteria
- No `waitForFunction` or `wait(...)` in `verify-frames.mjs` swallows its timeout; the `.catch(() => {})` left are only on `page.close()` and `browser.close()`.
- A negative control per wait: a scratch copy that breaks the height clamp, and one that breaks focus return, each fail with output naming that step.
- The default run passes 34 of 34 through gate_lock; `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 623d4ad2fc1d
- Changed: see commits
- Commits: 5b7028c T-1150: verify-frames resize and focus waits name their step; 5077fda T-1150: record lane T-1150-t1150
- Check: 1 No `waitForFunction` or `wait(...)` in `verify-frames.mjs` swallows its timeout; the `.catch(() =...: pass
- Check: 2 A negative control per wait (clamp broken, focus return broken) each fail naming that step: pass
- Check: 3 Default run 34 of 34 through gate_lock; check-packaging and git diff --check pass: pass
