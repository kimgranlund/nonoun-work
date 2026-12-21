---
id: T-1240
issue: 575
title: "design: run the new hand-run browser checks in the design browser suite"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1240-t1240
worktree: ../nonoun-work.worktrees/T-1240-t1240
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A release runs every design browser check with one command.

## Context
Release 1.0.76 added eight browser checks that no gate runs: `ui-interaction-dev/scripts/check-inputs.mjs`, `ui-content/scripts/check-examples-browser.mjs`, `ui-geometry/scripts/check-fit-browser.mjs`, `ui-frameworks/scripts/verify-kit.py`, `ui-materials/scripts/check-paint.mjs`, `component-variants/scripts/check-build.mjs` with a project, `ui-kit-inspector/scripts/check-jig.mjs --fixtures` and `ui-colors/scripts/check.mjs --browser-modes`. They take Playwright in three ways: an argument, `NODE_PATH` or `PW`. The all-pages line of `wireframe-review/assets/app.mjs` (line 193) also still says `Compare A, B and C` whatever the counts are; fix it with its check.

## Acceptance criteria
- [ ] `scripts/check-design-browser.sh <scratch>` runs all eight and prints one `ok` or `FAIL` line each; `--list` names them.
- [ ] A broken copy given with `--skills` fails the matching line.
- [ ] `check-design.sh` stays free of Playwright, and `plugins/design/AGENTS.md` no longer says these run by hand.
- [ ] The wireframe line names the letters its units have, and `check-proposal-count.mjs` asserts it.

## Constraints
Local checks only.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 81f7214f7298
- Changed: see commits
- Commits: 08329a3 T-1240: the design browser suite runs the new checks that were run by hand (#575); 441f9f6 T-1240: record lane T-1240-t1240
- Check: 1 `scripts/check-design-browser.sh <scratch>` runs all eight, one `ok` or `FAIL` line each, `--list...: pass
- Check: 2 A broken copy given with `--skills` fails the matching line: pass
- Check: 3 `check-design.sh` stays free of Playwright, `plugins/design/AGENTS.md` no longer says these run b...: pass
- Check: 4 The wireframe line names the letters its units have, and `check-proposal-count.mjs` asserts it: pass
- Follow-up: note: plugins/design/AGENTS.md and docs/references/release.md say the... -> notes.md
- Follow-up: note: the builder reports that removing the forced-colours .edge-field... -> notes.md
