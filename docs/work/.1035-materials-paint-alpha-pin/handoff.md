---
id: T-1035
issue: 162
title: "ui-materials check misses an in-range paint alpha change"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1035-t1035
worktree: ../nonoun-work.worktrees/T-1035-t1035
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-materials' check catches an in-range alpha change in `references/paint.json`.

## Context
- Scope: `plugins/design/skills/ui-materials/`, `plugins/design/AGENTS.md`.
- Found by T-1028: face-top 0.4 to 0.45, and -0.01 on glass-frosted-top-line, rim-clear-top, recess-lip, lamp-glow and etch-ledge, all passed every design check; only an out-of-range alpha (1.5) failed. `request.mjs` regenerates from the file, so no generated copy disagrees.
- Pin the shipped table: a digest of the alpha table (or per-role expected values) that `check.mjs` compares, updated on purpose with a flag, as ui-colors does for its default output digest.

## Acceptance criteria
- `node scripts/check.mjs` compares `paint.json`'s role alphas with a pinned record and names the role that moved.
- (red) A copy with face-top 0.45 fails it; the pinned record is updated only by an explicit command named in `check.mjs --help` or the skill's references.
- `cd plugins/design/skills/ui-materials && node scripts/check.mjs` exits 0, and the skill's `AGENTS.md` row records the change.

## Outcome

2026-12-14 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 40016fd7eed5
- Changed: see commits
- Commits: 74dcf76 T-1035: ui-materials check pins the paint role alphas; 0b76cbd T-1035: record lane T-1035-t1035
- Check: 1 `node scripts/check.mjs` compares paint.json's role alphas with a pinned record and names the rol...: pass
- Check: 2 (red) a copy with face-top 0.45 fails; the pin is updated only by an explicit command named in --...: pass
- Check: 3 `cd plugins/design/skills/ui-materials && node scripts/check.mjs` exits 0, and AGENTS.md row reco...: pass
