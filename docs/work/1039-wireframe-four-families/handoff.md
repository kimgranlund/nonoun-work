---
id: T-1039
issue: 166
title: "wireframe-review restores four component families"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1039-t1039
worktree: ../nonoun-work.worktrees/T-1039-t1039
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`wireframe-review`'s `contract.json` lists the `evidence-comparison`, `interval-timeline`, `allocation` and `kbd` families again, each with a full implementation (anatomy, native, javascript, fallback), and both of its checks still pass.

## Context
- Scope: `plugins/design/skills/wireframe-review/` (`references/style/components/contract.json`, `references/migration/ownership.json`, recipes or references the families need), `plugins/design/AGENTS.md` wireframe-review row.
- T-1033 (#160) took the four families out because neither source copy has an implementation for them: `~/.claude/skills/wireframe-review` and the MacBook copy both list them in `contract.json` without the files. Nothing exists to restore; this ticket writes them.
- `scripts/check-implementation-ownership.mjs:6` requires non-empty `anatomy`, `native`, `javascript` and `fallback` strings. `check-corpus-graph.mjs` requires every local link to resolve. Their classes still sit in the `review-display` class group; reuse them.
- Put back the `allocationPattern` and `reviewPatterns` pointers T-1033 removed when they point at files that now exist. Update the AGENTS.md differs-from-source text.
- outcome metric: families in contract.json missing versus the source, before: 4.

## Acceptance criteria
- (red) `contract.json` holds all four families with the four implementation fields; a copy with one field emptied fails `check-implementation-ownership.mjs`.
- `node scripts/check-corpus-graph.mjs` and `node scripts/check-implementation-ownership.mjs` exit 0 in the skill.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0.
