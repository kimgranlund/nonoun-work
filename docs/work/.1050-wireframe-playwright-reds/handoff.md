---
id: T-1050
issue: 177
title: "Five wireframe-review Playwright checks pass and the browser gate runs them"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: [T-1047]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-15
claimed_by: nonoun-author 2026-12-15
branch: lane/T-1050-t1050
worktree: ../nonoun-work.worktrees/T-1050-t1050
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
The five `wireframe-review` Playwright checks that take only `PLAYWRIGHT [OUTPUT]` and fail on the current tree pass, and `scripts/check-design-browser.sh` runs them instead of listing them as left out.

## Context
- Found by T-1047 (2026-12-15), each failing in two separate macOS runs with a scratch Playwright project:
  - `check-declarations.mjs` and `check-product-foundation.mjs`: `build.mjs` refuses with "Removed legacy menu markup; use native-patterns recipe".
  - `check-shell.mjs`: a padding `deepEqual` fails after the colour-scheme toggle.
  - `check-focus-replacement.mjs`: `assert ring(track) && transparent(track)` fails.
  - `check-workflow-controller.mjs`: `fill [name=contact]` times out after 30 s.
- Each may be a stale check (fixture or assertion behind a deliberate change) or a real regression; decide per check from `git log` on the code it exercises, and fix the side that is wrong. Do not delete a check to make it pass.
- Scope: those five scripts and whatever fixtures, recipes or skill code they exercise under `plugins/design/skills/wireframe-review/`; the `WR_RUN` and `WR_LEFT_OUT` lists in `scripts/check-design-browser.sh`; `plugins/design/AGENTS.md` if a row changes.
- outcome metric: wireframe-review Playwright checks left out as failing, before: 5.

## Acceptance criteria
- (red) Each of the five, run as `node scripts/<check> <scratch>/node_modules/playwright <out>` in the skill, exits 0; on `$SDLC_BASE_SHA` each exits non-zero.
- `bash scripts/check-design-browser.sh <scratch>` lists all five as `ok`, none as `left out`, and exits 0.
- `node scripts/selftest.mjs` in the skill and `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exit 0.

## Outcome

2026-12-15 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 36583e56dd43
- Changed: see commits
- Commits: e87b095 T-1050: five wireframe-review Playwright checks pass and the browser gate runs them; c42ef19 T-1050: record lane T-1050-t1050
- Check: 1 (red) Each of the five exits 0 on the build and non-zero on the base: pass
- Check: 2 `bash scripts/check-design-browser.sh <scratch>` lists all five as ok, none left out, exits 0: pass
- Check: 3 `node scripts/selftest.mjs` and `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exit 0: pass
- Follow-up: note: the solo's open items stand as follow-up candidates: data-radius is... -> notes.md
- Follow-up: note: the full gate run takes about 14 minutes, so it cannot be run as... -> notes.md
