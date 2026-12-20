---
id: T-1173
issue: 373
title: "sdlc: generate the 2026-12-19 digest and compare"
type: chore           # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1171, T-1172]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1173-t1173
worktree: ../nonoun-work.worktrees/T-1173-t1173
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The collected and rendered digest of 2026-12-19 matches the hand-made release-day page on its figures, and every difference is explained or filed.

## Context
Wave 3 of the ship digest plan (`docs/planning/ship-digest.md`). The hand-made page carries 6 releases, 71 tickets, 6 green CI runs, an estimated $166.67 and 11 learnings; three learnings came from the factory log only. Compare release, ticket, CI and cost figures, and the learnings set. The hand-made page's data is in the maintainer's published artifact, not the repo: its figures are the ones above, plus learnings 1 to 16 as listed in the 1.0.66 release-day page (the solo brief carries the list).

Verifier: before writing a verdict, rebuild the page from the real fixture yourself and open it at 390 px and 1280 px in light and dark; run your own negative control on the schema selftest (one field of the wrong type) and on the overflow check (a long unbroken token in a scratch copy); no paid model calls and no CI runs.

## Acceptance criteria
- [ ] The digest of 2026-12-19 is generated end to end by `digest.py collect` and the `ship-digest` skill.
- [ ] A comparison table lists each figure in both pages; every difference is explained (hand data wrong, collector wrong, or by design) or filed as a ticket.
- [ ] `digest.py selftest` checks its output against `plugins/sdlc/scripts/fixtures/digest.schema.json`, the generated copy of the `ship-digest` schema (moved here from T-1172, which could not edit `digest.py` while T-1171 did); a field of the wrong type fails it, shown by a negative control.
- [ ] The learnings section stays readable on the real day: T-1171 proposes 117 candidates where the hand-made page has 11, so the page ranks, groups or caps them and says how many it left out; a learning whose evidence is a git-ignored path (`.sdlc/runtime/...`) is marked as not public or carries a public pointer.
- [ ] The page built from the real fixture has no sideways overflow at 390 px in light and dark (on 2026-12-19 a learning title with a long unbroken token overflowed 611 px), and the skill's check runs on the real fixture as well as the samples.
- [ ] The plan doc's status moves to built, its content moves to `docs/specs/`, and the plan goes to `docs/archive/`.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 276b3f48ac7a
- Changed: see commits
- Commits: c39eeb5 T-1173: generate the 2026-12-19 digest and compare; 4a9d5cf T-1173: record lane T-1173-t1173
- Check: 1 Digest of 2026-12-19 generated end to end by `digest.py collect` and the `ship-digest` skill: pass
- Check: 2 Comparison table lists each figure in both pages, every difference explained or filed: pass
- Check: 3 `digest.py selftest` checks output against `fixtures/digest.schema.json`; a wrong-typed field fails: pass
- Check: 4 Learnings readable on the real day; cap stated; git-ignored evidence marked: pass
- Check: 5 No sideways overflow at 390 px in light and dark on the real fixture; skill check runs on the rea...: pass
- Check: 6 Plan status built, content in `docs/specs/`, plan in `docs/archive/`: pass
- Follow-up: note: docs/work/1173-digest-real-run/handoff.md:21 still says 6 releases... -> notes.md
- Follow-up: note: the builder report says tickets.py --root .sdlc new opened GitHub... -> notes.md
- Follow-up: note: the collector, rerun now, differs from the committed fixture only... -> notes.md
