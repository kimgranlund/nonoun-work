---
id: T-1153
issue: 353
title: "bug: gates: check both paths of renamed files"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1153-t1153
worktree: ../nonoun-work.worktrees/T-1153-t1153
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Keep the original and destination paths visible to changed-file checks when Git detects a rename.

## Context
Follow-up to #346 and #351. The [SDLC selector](https://github.com/kimgranlund/nonoun-work/blob/d2276f39f104fb56c858837387c9371fda06eaa2/plugins/sdlc/scripts/check_select.py#L186-L191), [saved-run comparison](https://github.com/kimgranlund/nonoun-work/blob/d2276f39f104fb56c858837387c9371fda06eaa2/plugins/sdlc/scripts/check_select.py#L305) and [design gate](https://github.com/kimgranlund/nonoun-work/blob/d2276f39f104fb56c858837387c9371fda06eaa2/scripts/check-design.sh#L107-L124) use name-only diffs. For a detected rename, Git reports only the destination. The original required job can disappear from the selection. The review reproduced the issue for changed paths. Verify saved-run behavior separately.

## Reproduction
1. Start in a disposable clean clone at `d2276f39`.
2. Run `git config --local diff.renames true`.
3. Run `git mv plugins/dev-tools/skills/app-as-cli/scripts/{recording_proof.py,recording_proof_moved.py}` in Bash.
4. Run `git mv scripts/{test-design-browser.sh,test-design-browser-moved.sh}`.
5. Confirm two R100 records with `git diff --name-status HEAD`.
6. Run `bash plugins/sdlc/scripts/check.sh --changed HEAD`.
7. Run `bash scripts/check-design.sh --changed HEAD`.
8. Commit only these moves in the disposable clone and repeat each check against `HEAD^`.

## Expected and observed
Each gate should fail and name its missing source. Both exited 0 with no jobs selected. Disabling rename detection made both fail for the expected missing paths. Staged moves of the other proof and browser script also bypassed selection.

## Acceptance criteria
- Staged and committed renames select the original and destination owners with rename detection on or off. A missing proof fails by name. A browser script move selects `@repo` once.
- Add a saved-record regression test for `--rerun`. Preserve prior failures and tier selection.
- Verify restoration, standalone SDLC, unrelated edits, untracked files and scratch-copy behavior. Keep packaging checks intact.
