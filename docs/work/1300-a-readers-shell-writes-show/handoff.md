---
id: T-1300
issue: 673
title: "sdlc: files that change while a reader runs are named in its record"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1298]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-23
claimed_by: nonoun-author 2026-12-23
branch: lane/T-1300-t1300
worktree: ../nonoun-work.wt/T-1300-t1300
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
When files change in the tree a read-only role worked in, its record says which.

## Context
A hook stops a read-only role from using Edit, and from using Write outside its report and scratch files. A shell command can still change a file. Recognising every command that writes is not reliable, so this compares the tree before and after. With write areas on, a verdict already stops counting when the lane moves (T-1287); other readers have no such check.

Another writer may work in the same tree, so a change does not prove the reader made it.

## Acceptance criteria
- [ ] 1. `dispatch.py prepare` for a role in `SDLC_READONLY_ROLES` stores the state of its Tree: the head commit and the content of tracked and untracked files. Ignored files are left out.
- [ ] 2. `dispatch.py record` for that dispatch compares, and when the state differs prints one line naming the changed files (the first 10 and a count) and saying that they changed during the run, not that the role changed them. The attempt record keeps the full list.
- [ ] 3. The role's own report and scratch files never count. A commit someone else made in the tree during the run counts and is named as a moved head.
- [ ] 4. The line changes no verdict, exit code or later step. An unchanged tree prints nothing. Recording again gives the same answer, not a comparison with a later tree.
- [ ] 5. Neither step changes the index, the files or the refs of the tree. The time it adds to `prepare` and `record` in this repository is measured and reported; more than 2 s each is a defect.
- [ ] 6. Selftest cases: a tracked edit, a new file, a deleted file, a moved head, the role's own report, a clean run. Each fails when its rule is removed.
- [ ] 7. `docs/references/sdlc-internals.md` says what is recorded and what it does not prove.

## Constraints
- Starts after T-1298 has landed.
- Out of scope: blocking or undoing a change, roles run on Codex (their sandbox is read-only), and agents of other plugins, which have no dispatch.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/dispatch.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`
