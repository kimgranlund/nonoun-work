---
id: T-1138
issue: 338
title: "tickets: treat skips.md-only commits as lane bookkeeping"
type: bug             # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1138-t1138
worktree: ../nonoun-work.worktrees/T-1138-t1138
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`tickets.py check` treats a commit that only writes a ticket's `skips.md` as lane bookkeeping, so an open ticket is not offered an administrative close because the factory recorded its lane choice.

## Context
- Observed on 2026-12-19 after T-1137 landed: `tickets.py --root .sdlc check` warns `T-1136 is open but commit 4e5f124d8 on origin/main starts with "T-1136:"` and suggests `close ... --reason "delivered in 4e5f124d8"`. That commit only writes `docs/work/1136-design-browser-foreground-checks/skips.md` (the factory's `- lane: solo` and `## Skipped` record), and T-1136 was still in verification.
- T-1137 (#337) added `LANE_RECORD_RE` and `lane_record_paths()` in `plugins/sdlc/scripts/tickets.py` for `record lane` and `lane ... closed` subjects. A `skips.md` write is another bookkeeping write the factory makes, and `solo_run.py` also writes that file inside the lane.
- Prefer path-based exclusion (a commit whose files are only the ticket's `skips.md`, handoff and roadmap) over another subject pattern, so a real fix that happens to touch `skips.md` stays eligible.
- outcome metric: `python3 plugins/sdlc/scripts/tickets.py --root .sdlc check 2>&1 | grep -c 'is open but commit'` on a tree with a skips-only commit for an open ticket, before: 1.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/tickets.py selftest` gains a case where a commit touching only the ticket's `skips.md` gives no delivery warning, which fails on the base code and passes after, and a guard case where a commit touching `skips.md` plus a real source file still warns with its own SHA, which passes before and after.
- `python3 plugins/sdlc/scripts/lanes.py selftest` passes.
- `bash plugins/sdlc/scripts/check.sh --changed "$SDLC_BASE_SHA"`, `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 790922e87661
- Changed: see commits
- Commits: 280e065 T-1138: tickets treats skips.md-only commits as lane bookkeeping; fd1b725 T-1138: record lane T-1138-t1138
- Check: 1 tickets.py selftest gains a skips-only case (fails on base, passes after) and a guard skips-plus-...: pass
- Check: 2 `python3 plugins/sdlc/scripts/lanes.py selftest` passes: pass
- Check: 3 `bash plugins/sdlc/scripts/check.sh --changed "$SDLC_BASE_SHA"`, `python3 scripts/check-packaging...: pass
- Follow-up: note: plugins/sdlc/scripts/tickets.py:1983 delivered_warnings now runs... -> notes.md
