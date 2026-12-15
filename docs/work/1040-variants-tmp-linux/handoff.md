---
id: T-1040
issue: 167
title: "component-variants check-build runs on Linux"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1040-t1040
worktree: ../nonoun-work.worktrees/T-1040-t1040
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`component-variants/scripts/check-build.mjs` runs on Linux: its scratch dir comes from `os.tmpdir()`, not the macOS-only `/private/tmp`.

## Context
- Scope: `plugins/design/skills/component-variants/scripts/` (any `/private/tmp` or other macOS-only path), the skill's AGENTS.md row only if it names the path.
- Release CI run 49453859352 (ubuntu-24.04, 2026-12-15): `FAIL component-variants: node scripts/check-build.mjs (exit 1, 0s)`, `Error: ENOENT: no such file or directory, mkdtemp '/private/tmp/component-variants-build-check-XXXXXX'`. Line 3 hardcodes the path.
- Sweep the whole `plugins/design/` tree for other hardcoded `/private/tmp` or `/Users/` paths in scripts that `scripts/check-design.sh` runs and fix them the same way; list each in the report.
- outcome metric: the CI design gate's component-variants line, before: FAIL.

## Acceptance criteria
- `! grep -rn "/private/tmp" plugins/design/skills/*/scripts` exits 0 (no match; the bare grep exits 1 on a clean tree, so the original `(red)` span could not be red-first).
- `TMPDIR=<a fresh dir> node scripts/check-build.mjs` in the skill exits 0 and its scratch dir is created under that dir.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0.
