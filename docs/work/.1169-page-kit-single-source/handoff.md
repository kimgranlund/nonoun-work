---
id: T-1169
issue: 369
title: "design: one home for the shared page kit"
type: chore           # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1169-t1169
worktree: ../nonoun-work.worktrees/T-1169-t1169
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The design feedback code shared by `explore-variants` and `fill-worksheet` has one home, with generated copies in each skill and a drift check.

## Context
Wave 1 of the ship digest plan (`docs/planning/ship-digest.md`, "The shared page kit"). `fill-worksheet/assets/feedback.js` (97 lines) is adapted from `explore-variants/assets/feedback.js` (462 lines), and `fill-worksheet/SKILL.md` says fixes are ported by hand. The digest's per-learning form will be a third user. First measure what is truly common (the draft store keyed by page id and round, revision hold and apply, the overall block, copy with the clipboard fallback, clear, preview, the `--fb-*` tokens); if the common part is small, the ticket narrows to a drift check over the common functions.

Files: `plugins/design/shared/page-kit/` (new home), each skill's `assets/`, a sync script, `scripts/check-design.sh` or the design gate for the check.

## Acceptance criteria
- [ ] The common part is measured and stated (lines and functions) before anything moves.
- [ ] One home holds it; each skill's copy is generated with a generated-file header, and each skill still ships alone.
- [ ] A check fails when a copy differs from the home, shown with a negative control.
- [ ] `node scripts/check.mjs` for both skills and the design browser suite pass; `fill-worksheet/SKILL.md` no longer says fixes are ported by hand.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: b524f584423a
- Changed: see commits
- Commits: 17ac882 T-1169: one home for the shared page kit; a7f1ea5 T-1169: record lane T-1169-t1169
- Check: 1 The common part is measured and stated (lines and functions) before anything moves: pass
- Check: 2 One home holds it; each skill's copy is generated with a generated-file header, and each skill st...: pass
- Check: 3 A check fails when a copy differs from the home, shown with a negative control: pass
- Check: 4 `node scripts/check.mjs` for both skills and the design browser suite pass; `fill-worksheet/SKILL...: pass
- Follow-up: note: criterion #4's bare node scripts/check.mjs exits 2 with a usage... -> notes.md
- Follow-up: note: plugins/design/skills/explore-variants/assets/feedback.css keeps... -> notes.md
- Follow-up: note: the release-check workflow comment citing "25 node checks" was... -> notes.md
