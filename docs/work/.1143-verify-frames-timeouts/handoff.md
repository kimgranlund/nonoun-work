---
id: T-1143
issue: 343
title: "browser-extension-verify: frame check waits too short under load"
type: bug             # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1143-t1143
worktree: ../nonoun-work.worktrees/T-1143-t1143
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`browser-extension-verify/scripts/verify-frames.mjs` does not fail a correct receiver on a loaded host.

## Context
- From the T-1115 verifier: its first Chromium run under heavy host load ran 13 checks, then failed at the focus step; the rerun passed 34 of 34. The script uses fixed 3000 ms `waitForFunction` timeouts (lines 88 to 178).
- Use one timeout constant with a larger default and an environment override, so a slow host waits longer while a missing reply still fails.
- Chromium runs go through `gate_lock` with a scratch Playwright project outside the repo.
- outcome metric: a run under `--nice` load with a short override still names the step that timed out; before: a fixed 3000 ms wait failed once under load.

## Acceptance criteria
- All waits in `verify-frames.mjs` use one named timeout with a larger default and an environment override, documented in `references/embedded-frames.md`.
- A negative control: setting the override to a tiny value makes a wait fail and the output names the step; the default run passes 34 of 34 through gate_lock.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: c330013b9157
- Changed: see commits
- Commits: c54153a T-1143: verify-frames waits use one overridable timeout; 024625b T-1143: record lane T-1143-t1143
- Check: 1 All waits in `verify-frames.mjs` use one named timeout with a larger default and an environment o...: pass
- Check: 2 Negative control names the step; default run passes 34 of 34 through gate_lock: pass
- Check: 3 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: plugins/dev-tools/skills/browser-extension-verify/scripts/verify-fr... -> notes.md
