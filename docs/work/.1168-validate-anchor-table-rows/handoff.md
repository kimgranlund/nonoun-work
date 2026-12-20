---
id: T-1168
issue: 368
title: "bug: sdlc: catch extra anchor rows and empty examples"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1168-t1168
worktree: ../nonoun-work.worktrees/T-1168-t1168
from: T-1164
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Reject extra rendered anchor rows and blank examples while keeping all 20 shipped examples valid.

## Context
Follow-up to #364. [Item 63](https://github.com/kimgranlund/nonoun-work/blob/v1.0.64/plugins/sdlc/scripts/check.py#L1738-L1770) uses two patterns that require a leading pipe. [GitHub Flavored Markdown §4.10](https://github.github.com/gfm/#tables-extension-) permits mixed outer-pipe styles. Both patterns miss the same row. The anchor comparison also ignores the example cell. This weakens the check for future edits. The current shipped table is correct.

## Repro
1. In a clean disposable checkout of `v1.0.64`, run `python3 plugins/sdlc/scripts/check.py` with PyYAML installed. Confirm exit 0.
2. In `plugins/sdlc/references/visual-anchors.md`, insert this line immediately after the last table row and before the blank line. Leave off both outer pipes.

```text
Event | 🎉 | party | 🎉 celebration
```

3. Preview the table with GitHub Flavored Markdown and rerun the checker.
4. Restore the original file in the disposable checkout. Empty only the first example cell by deleting `🟢 T-0452 merged and closed` while retaining the delimiters. Rerun the checker.

## Expected
Each mutation exits nonzero and identifies the offending row or example.

## Actual
At `bdfde86`, markdown-it-py 4.0.0 with the table rule rendered 21 rows. The checker exited 0 on both independent mutations. The relevant table and checker are unchanged in `v1.0.64`.

## Acceptance criteria
- [ ] Both mutations fail independently. The original 20-row table passes.
- [ ] The new regression fixtures detect the old behavior and preserve existing controls.
- [ ] The changed-file suite and whitespace check pass.

## Implementation plan

### Step 1: Validate every row in the example table
level: L1

#### Do
1. Add two independent regression fixtures beside item 63. Derive each from the clean table. Reproduce the extra row and the whitespace-only example before changing the validator.
2. Read the table body once. Account for every nonblank row until the table ends. Support optional outer pipes or explicitly flag noncanonical syntax. Reject empty example cells after trimming. Report the file and offending row or glyph.
3. Preserve the ordered set of 20 distinct anchors, variation-selector normalization, existing pointer checks and item 62. Use the same parsed rows for validation and controls so two independent regex filters cannot silently omit a row.

#### Verification
- Run `python3 plugins/sdlc/scripts/check.py` on the original table and on each mutation separately. Record the revision and before/after exit codes. Both broken cases must fail for the intended reason and the clean table must pass.
- Retain controls for missing, duplicate, reordered and substituted anchors, a missing closed set, and equivalent warning glyphs with and without U+FE0F. Confirm restoring the old behavior makes the two new regression cases fail.
- Run `bash plugins/sdlc/scripts/check.sh --changed` with the edits present and `git diff --check`. Report the selected checks and outcomes.

## Constraints
Keep the change in the SDLC checker and its tests. No runtime Markdown dependency, change to the canonical set, or redesign of the examples. The live host verification is separate.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 7b508c7d89e9
- Changed: see commits
- Commits: b08ad40 T-1168: item 63 counts every table row and rejects empty examples; b92c948 T-1168: record lane T-1168-t1168
- Check: 1 Both mutations fail independently. The original 20-row table passes.: pass
- Check: 2 The new regression fixtures detect the old behavior and preserve existing controls.: pass
- Check: 3 The changed-file suite and whitespace check pass.: pass
