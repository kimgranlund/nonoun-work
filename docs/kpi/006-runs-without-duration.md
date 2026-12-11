---
id: K-006
title: Share of runs with no recorded wall time
status: active
owner: maintainer
created: 2026-12-10
unit: percent
direction: down
target: "<= 5"
baseline: {value: 86.4, date: 2026-12-10, source: the measure with 2026-11-10, verified: true}
measure: python3 -c "import json,glob,sys; r=[json.loads(l) for f in glob.glob('.sdlc/runtime/tasks/*/runs.jsonl') for l in open(f) if l.strip()]; r=[x for x in r if str(x.get('ts',''))>=sys.argv[1]]; print(len(r), sum(1 for x in r if not x.get('duration_ms')))" <since YYYY-MM-DD>
read: second number / first number * 100
cadence: per retro
goals: [G-004]
---
## Definition
Of the run rows in `.sdlc/runtime/tasks/*/runs.jsonl` with `ts` on or after the window start, the share whose `duration_ms` is null or 0. Every role counts, solo and verifier above all.

## Reading it
- The runtime records live only in the main checkout, which is git-ignored; a fresh clone reads 0 rows.
- Baseline 2026-12-10, since 2026-11-10: 267 of 309 rows had no duration. The conductor's `dispatch.py record` calls in that window passed no `--duration-ms`.
- Since T-0991, `dispatch.py record` derives `duration_ms` when `--duration-ms` is absent and marks the row `duration_source: derived`. Derived wall time runs from the attempt's `started_at` (a solo: its prepare row's `ts`) to the role's last transcript line (T-0995; to the record time only when no transcript timestamp exists), so a run recorded late does not count the wait and it still includes queue and idle time inside the run; a reported value carries no `duration_source`.
- A row with a duration is not proof the duration is right; spot-check one against its transcript.

## History
- 2026-12-10: proposed in a /charter round.
