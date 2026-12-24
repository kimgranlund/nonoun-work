---
id: T-1300
issue: 673
title: "sdlc: files that change while a reader runs are named in its record"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-24 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: e7a9b8ba6af1
- Changed: see commits
- Commits: 64abe6f T-1300: a file outside the records dir never counts as the role's own; ce78096 T-1300: files that change while a reader runs are named in its record; dcb031c T-1300: record lane T-1300-t1300
- Check: 1 `prepare` for a reader role stores head and tracked and untracked content, ignored files left out: pass
- Check: 2 `record` prints one line with the first 10 files and a count and says they changed during the run...: pass
- Check: 3 the role's own report and scratch files never count; a peer commit is named as a moved head: pass
- Check: 4 no change to verdict, exit code or later step; an unchanged tree prints nothing; recording again ...: pass
- Check: 5 neither step changes the index, files or refs; added time measured and at most 2 s each: pass
- Check: 6 selftest cases for tracked edit, new file, deleted file, moved head, own report and clean run, ea...: pass
- Check: 7 `docs/references/sdlc-internals.md` says what is recorded and what it does not prove: pass
- Follow-up: decide: docs/references/maintainer-guide.md:74 still says what a reader... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/dispatch.py:781 an architect's decompose/... -> notes.md
- Follow-up: note: check.sh --changed was not rerun no criterion names it, so the... -> notes.md
