---
id: T-1148
issue: 348
title: "bug: code-projects: catch missing SHA fields in pickup tests"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1148-t1148
worktree: ../nonoun-work.worktrees/T-1148-t1148
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
Make the transfer proof fail when the published pickup template loses the commit SHA field, even if the test fixture knows the correct SHA.

## Context
Follow-up to #334 and #330. In v1.0.59, [fill_pickup](https://github.com/kimgranlund/nonoun-work/blob/fde9f61d2/plugins/code-projects/tests/test_transfer_proof.py#L51-L88) replaces the entire unmerged-work row, supplying its own SHA and checkout example. The target simulation checks the SHA separately.

## Reproduction
1. Start in a clean scratch checkout.
2. Delete only `[commit SHA]` from the unmerged-work row of `plugins/code-projects/skills/transfer/references/pickup-prompt.md`.
3. Run `python3 -B -m unittest discover -s plugins/code-projects/tests -p 'test_transfer_proof.py' -v`.

## Expected and observed
A missing required field should fail the proof. All five transfer tests passed. The existing missing-SHA control changes the rendered pickup after the helper has already reconstructed the row.

## Acceptance criteria
- The source-template mutation fails for the missing field. The original template passes. Keep the independent rendered-pickup controls.
- Render the actual template placeholders for remote, branch, full SHA and clean checkout instructions. The receiver must stop before checking out or testing an unexpected commit.
- Preserve source state, private marker checks and the local-only synthetic fixture. No live accounts, network calls or real remote changes.
- Record the focused and complete test results. Keep the evidence scoped to simulated transfer.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: afbd00cf3d2e
- Changed: see commits
- Commits: e6bd6ae T-1148: transfer proof catches missing SHA template fields; c2e26e0 T-1148: record lane T-1148-t1148
- Check: 1 Source-template mutation fails for the missing field, original passes, rendered-pickup controls kept: pass
- Check: 2 Actual template placeholders rendered for remote, branch, full SHA and clean checkout instruction...: pass
- Check: 3 Source state, private marker checks and local-only synthetic fixture preserved; no network or rem...: pass
- Check: 4 Focused and complete results recorded, scoped to simulated transfer: pass
- Check: 5 Plan gate step 1 (issue #348 plan comment): new test fails on the old helper; the missing field c...: pass
- Check: 6 Plan gate step 2, rendered handoff: pass
- Check: 7 Plan gate step 2, full suite on restored template plus scratch-copy mutation: pass
- Check: 8 Plan gate step 2, leak and nosha controls, packaging, diff check, live limits: pass
- Follow-up: note: results are not posted to issue #348 the lane makes no remote... -> notes.md
