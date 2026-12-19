---
id: T-1151
issue: 351
title: "check-design.sh: --skills leaves the @repo check out with a reason"
type: bug             # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1151-t1151
worktree: ../nonoun-work.worktrees/T-1151-t1151
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`scripts/check-design.sh --skills <dir>` either runs every selected check against that folder or says which ones it ran elsewhere, so a negative control on a scratch copy is not misread.

## Context
- From the T-1140 verifier and builder: the `@repo` check (`bash scripts/test-design-browser.sh`, about 70 s) always runs from the repository root (line 138: `if [ "$skill" = @repo ]; then here=$repo`), so `--skills <scratch>` still spends that time on the real repo and reports it with the scratch results.
- `--skills` exists for negative controls on a copy of `plugins/design/skills` (usage line 14).
- Smallest fix: under `--skills`, leave `@repo` out with a printed reason (it is not a skill and does not live in the copy), unless `--changed` or an explicit selection names it; document this in the usage block.
- outcome metric: `check-design.sh --skills <copy>` total time and check count, before: includes the 70 s `@repo` run.

## Acceptance criteria
- `bash scripts/check-design.sh --skills <scratch copy of plugins/design/skills>` does not run `@repo` and prints one line saying it was left out and why.
- `bash scripts/check-design.sh` (no `--skills`) still runs `@repo`, and `--changed <base>` still selects it for `scripts/test-design-browser.sh` and `scripts/check-design-browser.sh`.
- The usage block states the rule; `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: b04f290b974f
- Changed: see commits
- Commits: a599615 T-1151: check-design.sh --skills leaves @repo out with a reason; 6d84f99 T-1151: record lane T-1151-t1151
- Check: 1 `check-design.sh --skills <scratch copy>` does not run @repo and prints one line why: pass
- Check: 2 the no-flag run still runs @repo, and --changed still selects it: pass
- Check: 3 the usage states the rule, and check-packaging and git diff --check pass: pass
- Follow-up: note: scripts/check-design.sh:132 says --changed selects @repo under... -> notes.md
