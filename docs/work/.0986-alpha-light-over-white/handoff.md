---
id: T-0986
title: "ui-colors solves light alpha steps over white, so light a1 to a8 stay translucent"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0986-t0986
worktree: ../nonoun-work.worktrees/T-0986-t0986
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
ui-colors solves light alpha steps over white, so light a1 to a8 stay translucent and alpha rises step by step (GitHub issue #117).

## Intent
- Do:
  - First confirm the issue still holds on current main: `plugins/design/skills/ui-colors/scripts/system/alpha.js:24-28` (`alphaRamps`) solves every mode over the scheme's neutral step 1, and light blue `a1` to `a4` come out at alpha 1.
  - Solve light modes (`light`, `light-contrast`, and any light dim mode) over white; keep dark modes over their own page, as Radix's `getAlphaColor` does. A backdrop parameter that defaults to white for light modes is fine.
  - Update the comment at `alpha.js:1-3` and any SKILL.md or reference line that says alpha steps are solved over the page.
  - Add a `check.mjs` case: for blue, crimson and red in light mode, `a1` to `a4` are below 1 and rise step by step, and each composited over white reproduces its solid step. It must fail on the current code.
- Non-goals: no change to the dark backdrop or to the scales; dark low steps keeping high alpha is out of scope (the issue says it comes from the scales).
- Done when: the criteria pass.

## Context
- GitHub issue #117 (filed 2026-12-10 by the maintainer), quoted in part: "Light `a1`-`a4` are opaque for blue, violet, crimson and indigo; red is opaque up to `a5`." Expected over white: blue `a1`-`a4` alpha 0.13, 0.20, 0.28, 0.36.
- Trade-off the issue accepts: on a light page darker than white, a white-solved tint lands slightly darker than its solid step; on a white card it matches exactly.
- A downstream workaround exists in `kimgranlund/nowind` `scripts/alpha.mjs` (branch `lane/live-alpha-backdrop`, not pushed); do not read or depend on it.
- Plugin rules and the MacBook-sync note: `plugins/design/AGENTS.md`. Record this change in the ui-colors row's differs-from-source list.

## Acceptance criteria
- `node scripts/check.mjs` exits 0 inside `plugins/design/skills/ui-colors`, and the new alpha case fails with the fix reverted (show the red run).
- `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean.

## Constraints
- The failing check lands with the fix. No em dashes. No changelog, no version bump.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 31e7ef533370
- Changed: see commits
- Commits: 489bcae T-0986: ui-colors light alpha over white (issue #117); d48969f T-0986: record lane T-0986-t0986
- Check: 1 `node scripts/check.mjs` exits 0 inside ui-colors, and the new alpha case fails with the fix reve...: pass
- Check: 2 `python3 scripts/check-packaging.py` exits 0; `git diff --check` clean: pass
- Follow-up: note: plugins/design/skills/ui-colors/scripts/check.mjs:1209 the case... -> notes.md
