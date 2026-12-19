---
id: T-1157
issue: 357
title: "code-projects: the pickup prompt shows the SHA-guarded checkout"
type: bug             # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1157-t1157
worktree: ../nonoun-work.worktrees/T-1157-t1157
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The `transfer` pickup prompt shows the receiver how to stop before checking out a commit other than the advertised SHA, not only a `[fetch and checkout steps in a clean copy]` placeholder.

## Context
- From the T-1152 verifier: `plugins/code-projects/skills/transfer/references/pickup-prompt.md:20` still holds only the placeholder; the guarded chain (`git clone --no-checkout`, `git fetch origin <branch>`, `test "$(git rev-parse FETCH_HEAD)" = <sha> && git checkout --detach FETCH_HEAD`) exists only in `tests/test_transfer_proof.py`'s generator.
- A reader who copies the reference gets no SHA guard; the proof tests a fixture the skill never shows.
- Keep it credential-free and host-neutral; the proof's `checkout_steps()` is the tested form.
- outcome metric: `grep -c 'rev-parse FETCH_HEAD' plugins/code-projects/skills/transfer/references/pickup-prompt.md`, before: 0.

## Acceptance criteria
- `pickup-prompt.md` shows the guarded fetch, SHA comparison and detached checkout as one `&&` chain with placeholders for remote, branch and SHA, and says the receiver stops on a mismatch.
- `test_transfer_proof.py` reads that chain from the reference (or asserts the generator matches it), so removing the comparison from the reference fails the suite; the full suite `python3 -B -m unittest discover -s plugins/code-projects/tests -v` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
