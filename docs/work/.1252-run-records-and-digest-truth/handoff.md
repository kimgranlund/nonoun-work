---
id: T-1252
issue: 592
title: "sdlc: attempt records, the digest schema and the solo statistics each misreport a normal case"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1252-t1252
worktree: ../nonoun-work.worktrees/T-1252-t1252
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Run records and the reports built from them show what happened in three cases that occur in normal use.

## Context
1. An attempt record stays failed. When `dispatch.py record` refuses a report and the corrected report is then recorded, `runs.jsonl` gets the good row but `<role>-<level>.attempt.json` keeps `"status": "failed"`, `exit_code` 3. Seen on T-1244 verifier L2: one attempt id, both states.
2. The digest cannot show a CI run in progress. `plugins/sdlc/scripts/digest.py` writes null for `ci.finished_at` and `ci.conclusion` while a run is going, but `plugins/design/skills/ship-digest/references/digest.schema.json` requires strings, so the page does not build.
3. `plugins/sdlc/scripts/solo_stats.py` (`verdict_of`) and `digest.py` read only the headline under `## Verdict`. Since T-1187 a pass that its own criteria contradict is invalid for every pipeline decision (`results.py checked_verdict`), but these two still count it as a pass. Check `scripts/traces/` for the same.

## Acceptance criteria
- [ ] After a refused report and a recorded correction, the attempt record says the attempt completed; one whose correction never lands still says failed.
- [ ] A digest JSON with a CI run in progress (null `finished_at` and `conclusion`) validates and builds, and the page says the run is still going. Both schema copies match (`scripts/schema-copy.mjs`).
- [ ] `solo_stats.py`, `digest.py` and any trace reader that judges a verifier result do not count a pass that `checked_verdict` calls invalid, when the result carries the role header `dispatch.py record` writes. A result without that header predates the rule and keeps its headline verdict, whatever its `## Criteria` lines hold.
- [ ] Each of the three has a case that fails on the present code.
- [ ] The selftests of the changed scripts, `python3 plugins/sdlc/scripts/check.py`, the design gate for `ship-digest` and `git diff --check` pass, and both changelogs name their changes.

## Constraints
Local checks only.

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: c2a31b5da972
- Changed: see commits
- Commits: 0bc3d50 T-1252: say how a result without a role header reads; 547ff5c T-1252: record lane T-1252-t1252
- Check: 1 After a refused report and a recorded correction the attempt record says completed, and one never...: pass
- Check: 2 A digest with a CI run in progress validates and builds, the page says the run is still going, an...: pass
- Check: 3 `solo_stats.py`, `digest.py` and the trace readers do not count a headered pass `checked_verdict`...: pass
- Check: 4 Each of the three has a case that fails on the present code: pass
- Check: 5 Selftests of the changed scripts, `check.py`, the design gate for `ship-digest`, `git diff --chec...: pass
- Follow-up: decide: plugins/sdlc/scripts/results.py:396 a headerless headline such as... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/results.py:396 31 headed tracked records... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/bench-summary.sh:39 still calls... -> notes.md
- Follow-up: note: criterion #3 names dispatch.py record in prose and the span parser... -> notes.md
- Follow-up: note: plugins/design/skills/ship-digest/scripts/build.mjs:126 carried... -> notes.md
