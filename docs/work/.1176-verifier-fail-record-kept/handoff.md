---
id: T-1176
issue: 376
title: "sdlc: a verifier resumed after a fail keeps no record of the fail"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1176-t1176
worktree: ../nonoun-work.worktrees/T-1176-t1176
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A verifier that returns fail and is then resumed to a pass leaves a record of the fail, so `digest.py`'s "verifier fail then pass" learning source sees it.

## Repro
1. `cat .sdlc/runtime/tasks/1161-quoted-pickup-sha/runs.jsonl` in the main checkout: one verifier row (`verifier-L1.md`).
2. `sed -n 2,3p .sdlc/runtime/tasks/1161-quoted-pickup-sha/verifier-L1.md`: the verdict reads `pass`.
3. `python3 plugins/sdlc/scripts/digest.py collect --since 2026-12-19` proposes no T-1161 learning.

## Expected
The first verdict (fail: the results comment was not yet posted, learning 2 of the hand-made 2026-12-19 page) is kept as its own result file and `runs.jsonl` row, or the resumed pass names the fail it replaced.

## Actual
Observed: `runs.jsonl` holds one verifier row and `verifier-L1.md` reads pass; the fail appears only in the factory log. That the resumed verifier rewrote the file in place is a guess (see Context).

## Context
Found by T-1173's comparison (`docs/reports/2026-12-19-ship-digest-comparison.md`, learnings row).

Mechanism, confirmed from the factory transcript: the T-1161 verifier ended its first turn with `verifier fail <path>` and wrote `verifier-L1.md` with verdict fail (21:09:53Z). The factory resumed the same agent with SendMessage; it rewrote `verifier-L1.md` in place with verdict pass and ended `verifier pass <path>` (21:10:04Z). `dispatch.py record` ran once, after that, so it saw only the pass. The sub-agent transcript (`<projects>/*/*/subagents/agent-<id>.jsonl`, which `record --agent-id` already finds through `find_subagent_transcript`) still holds both end lines.

Direction (the solo may pick another that meets the criteria): `record` reads every assistant turn-ending `verifier <status> <path>` line in the transcript; when an earlier one is `fail` and the result is `pass`, it keeps that fail, either as its own `runs.jsonl` row with the fail text saved beside the result, or as a field on the pass row that `digest.py`'s verifier source (`digest.py` around line 366) reads. A fresh second attempt (`dispatch.py prepare` again, as T-1172 did) already leaves two rows and must not change.

Files: `plugins/sdlc/scripts/dispatch.py` (record and its selftest), `plugins/sdlc/scripts/digest.py` (verifier source and selftest), the factory doc that says how to resume a verifier if it needs a line, CHANGELOG. Do not rewrite existing run records (T-1161's stays as it is).

Verifier: run the selftests and a control yourself; no CI run is needed or allowed.

## Acceptance criteria
- [ ] A `dispatch.py` selftest case records a verifier whose transcript ends one turn with `verifier fail <path>` and a later turn with `verifier pass <path>`, the result file reading pass: the record keeps the fail (row or field) with its failing text, and the case fails with the fix removed.
- [ ] A `digest.py selftest` case proposes a "verifier fail then pass" learning from that kept fail, and an existing case with two separate attempts still yields exactly one learning.
- [ ] A verifier with one turn, or with several turns that never failed, records exactly as before (selftest case).
- [ ] `dispatch.py selftest`, `digest.py selftest` and `check.sh --changed` pass.

## Constraints
The failing test lands before or with the fix, never after.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 45431fc59c5b
- Changed: see commits
- Commits: bab3cfb T-1176: dispatch.py record keeps a verifier's earlier fail when it was resumed to a pass; bc49c82 T-1176: record lane T-1176-t1176
- Check: 1 dispatch.py selftest case records a resumed verifier (fail turn then pass turn, result pass), kee...: pass
- Check: 2 digest.py selftest proposes a fail-then-pass learning from the kept fail, and two separate attemp...: pass
- Check: 3 one-turn verifier or several turns that never failed record as before: pass
- Check: 4 dispatch.py selftest, digest.py selftest and check.sh --changed pass: pass
- Follow-up: note: redck.py deviations printed no process deviation lines; no red... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/dispatch.py:181 docs the earlier_fails field... -> notes.md
