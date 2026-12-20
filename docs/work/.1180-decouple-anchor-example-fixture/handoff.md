---
id: T-1180
issue: 380
title: "bug: sdlc: allow valid edits to anchor example wording"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1180-t1180
worktree: ../nonoun-work.worktrees/T-1180-t1180
from: T-1168
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Keep the empty-example regression sensitive to missing content while allowing valid changes to example wording.

## Context
Follow-up to #368. The [negative control](https://github.com/kimgranlund/nonoun-work/blob/c442aa24a7347f1f20357c8206287041e79e9d29/plugins/sdlc/scripts/check.py#L1790-L1802) builds an invalid row by replacing the exact first example sentence. Editing that sentence makes the replacement a no-op. The test then treats the valid table as a failed negative control. This is distinct from the output-style routing checks.

## Repro
1. Use a clean disposable checkout of `v1.0.65` or `c442aa24a`.
2. Run `python3 plugins/sdlc/scripts/check.py` at the repository root and confirm exit 0.
3. In `plugins/sdlc/references/visual-anchors.md`, change only the first example from `🟢 T-0452 merged and closed` to `🟢 T-0452 is complete`. Keep the anchor cell and all delimiters unchanged.
4. Rerun `python3 plugins/sdlc/scripts/check.py`.

## Expected
A valid wording change passes. A truly empty or whitespace-only example still fails with the corresponding file line and anchor.

## Actual
The checker exits 1 with `FAIL check.py: anchor examples negative control not flagged for an empty first example`. The edited example is valid and nonempty.

## Acceptance criteria
- [ ] Both valid wordings pass without changing the test source.
- [ ] Empty and whitespace-only cases fail for the right reason, and the extra-row control stays effective.

## Implementation plan

### Step 1: Build the empty-cell control from the parsed row
level: L1

#### Do
1. In `plugins/sdlc/scripts/check.py`, add a positive case with different nonempty wording. Confirm the existing empty-example fixture fails after the wording changes.
2. Use the row index and parsed cells from `anchor_rows()` to construct an isolated copy with only the example cell blank. Verify the intended cell changed and that the specific empty-example diagnostic fired. Preserve the other cells, the anchor order and the original input. Avoid a global replacement of a literal sentence.
3. Exercise empty and whitespace-only values against both the original and reworded examples. Keep the extra-row case without outer pipes and existing normalization checks intact.

#### Verification
- Run `python3 plugins/sdlc/scripts/check.py` against the original and reworded table. Both must exit 0. Each empty variant must exit 1 with the row and glyph. Retain the #368 extra-row rejection.
- Restore the old fixture in a disposable copy and show the reworded example reproduces the failure. Run `git diff --check` and record the source SHA and before/after exit codes on the ticket.

## Constraints
Limit the change to fixture construction and regression coverage. Keep the published examples and production parsing behavior unchanged. Coordinate with the parallel route-check work in the same file and rerun the checker after integration.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 6b6e3c1ec620
- Changed: see commits
- Commits: 7946b5a T-1180: check.py's empty-example control blanks only the parsed example cell; b868cfd T-1180: record lane T-1180-t1180
- Check: 1 Both valid wordings pass without changing the test source: pass
- Check: 2 Empty and whitespace-only cases fail for the right reason, and the extra-row control stays effective: pass
- Follow-up: note: process deviation: redck.py deviations was not run, so the time... -> notes.md
