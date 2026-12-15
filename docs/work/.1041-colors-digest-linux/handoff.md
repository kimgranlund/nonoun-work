---
id: T-1041
issue: 168
title: "ui-colors default output identical on Linux"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1041-t1041
worktree: ../nonoun-work.worktrees/T-1041-t1041
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`ui-colors` default output is byte-identical on macOS and Linux: `node scripts/check.mjs` passes its `neutrals: default run byte-identical to the recorded digest` case on ubuntu-24.04 with Node 22, as it does on macOS.

## Context
- Scope: `plugins/design/skills/ui-colors/` (the code that writes `system.css` and `system.json`, `system/fixtures/default-digest.json`), the skill's AGENTS.md row.
- Release CI run 49453859352 (ubuntu-24.04, Node 22, 2026-12-15): `FAIL  neutrals: default run byte-identical to the recorded digest (system.css, system.json)`; every other ui-colors case passed. On macOS the same commit passes.
- Find the platform-dependent step, do not just refresh the digest. Candidates: a Math function whose last bit differs by platform (`Math.pow`, `Math.cbrt`, `Math.exp`, `Math.atan2`), locale-dependent sorting or formatting (`localeCompare`, `Intl`, `toLocaleString`), or file-order dependence (`readdirSync` order). Make the output stable, for example by rounding values before they are formatted, and refresh the digest only if the macOS output changes because of that fix.
- No Linux machine or container is on this host. Show the cause with a test that fails without the fix: for example, perturb the suspected function's result in the last bit (a wrapped `Math.cbrt`) and show the output changes before the fix and does not change after it.
- The factory proves it on Linux by dispatching `release-check.yml` on main after landing.
- outcome metric: the CI design gate's ui-colors line, before: FAIL.

## Acceptance criteria
- (red) A test in the skill perturbs the platform-dependent input the report names and asserts `system.css` and `system.json` stay byte-identical; it fails on the base code and passes after the fix.
- `node scripts/check.mjs` in the skill exits 0 on macOS.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: ba2f04ef1972
- Changed: see commits
- Commits: 4adb0f3 T-1041: ui-colors system.json rounds to 6 decimals so output is identical across Node and libm pow; 07a2188 T-1041: record lane T-1041-t1041
- Check: 1 (red) A test perturbs the platform-dependent input and asserts system.css and system.json stay by...: pass
- Check: 2 `node scripts/check.mjs` in the skill exits 0 on macOS: pass
- Check: 3 `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: the digest was verified on Node 22 and Node 24 on macOS only -> notes.md
