---
id: T-1028
issue: 155
title: "Design skill checks run in no gate"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1028-t1028
worktree: ../nonoun-work.worktrees/T-1028-t1028
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
A design change runs the design skills' own checks in a gate: today no gate runs them.

## Context
- Scope: `scripts/` (repo level), `plugins/design/AGENTS.md`, `docs/references/maintainer-guide.md` (validation section), `.github/workflows/` only if CI already runs `scripts/check-packaging.py`.
- Found in wave 9 (T-1016 to T-1027): every design ticket's criterion `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` printed "nothing to check". `check.sh` is the sdlc plugin's own suite; `check_select.py` selftest asserts `plugins/design/x.md` selects nothing, so this is by design for check.sh, and the full release run does not run design checks either.
- The checks that exist: ui-geometry `node --test`, `node scripts/docs.mjs --check`, `node scripts/terms.mjs --check`; ui-materials and ui-colors `node scripts/check.mjs`; ui-frameworks `node scripts/tokens.mjs --check`; ui-kit-inspector `examples/inspector-panel` `node --test examples/geometry.test.mjs`; wireframe-review `generate-geometry.mjs --check`; component-variants `check-build.mjs`. Find the rest with `git ls-files 'plugins/design/skills/*/scripts/check*.mjs' 'plugins/design/skills/*/scripts/*.test.mjs'`.

## Acceptance criteria
- `scripts/check-design.sh` (or a `--design` mode of an existing repo script) runs every design skill check above, prints one line per check and exits non-zero when any fails; `--changed <base>` runs only the skills whose files changed since `<base>`, and the skills that read ui-geometry's `derive.mjs` when it changed.
- (red) A copy of ui-materials `paint.json` with one alpha changed makes `scripts/check-design.sh` exit non-zero.
- The maintainer guide's validation section and the design `AGENTS.md` name it as the gate for a design change, and the release procedure runs it beside `check.sh`.
- `bash scripts/check-design.sh` exits 0 on main and `python3 scripts/check-packaging.py` passes.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: adda234ee2fd
- Changed: see commits
- Commits: 935aeab T-1028: scripts/check-design.sh runs the design skills' own checks as a gate; c79974b T-1028: record lane T-1028-t1028
- Check: 1 `scripts/check-design.sh` runs every design check, one line per check, non-zero on failure; `--ch...: pass
- Check: 2 (red) A copy of ui-materials `paint.json` with one alpha changed makes the gate exit non-zero: pass
- Check: 3 The maintainer guide validation section and the design `AGENTS.md` name it as the gate for a desi...: pass
- Check: 4 `bash scripts/check-design.sh` exits 0 on main and `python3 scripts/check-packaging.py` passes: pass
- Follow-up: note: plugins/design/skills/ui-materials/scripts/check.mjs: a single... -> notes.md
- Follow-up: note: scripts/check-design.sh SKIPS lists two wireframe-review checks... -> notes.md
