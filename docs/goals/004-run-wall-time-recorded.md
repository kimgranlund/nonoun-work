---
id: G-004
title: Every solo and verifier run records its wall time
status: active
owner: maintainer
created: 2026-12-10
horizon: 2027-Q1
kpis: [K-006]
---
## Outcome
Every solo and verifier run in this repository records its wall-clock duration in `runs.jsonl`, so minutes per closed ticket, the Performance pillar's measure, can be read.

## Why
[The SDLC pillars](../specs/sdlc/pillars.md) measure Performance as wall minutes per closed ticket, and that number cannot be read today: since 2026-11-10, 267 of 309 runs have no `duration_ms`, so `solo_stats.py` prints 0 minutes for every priced run. It serves the mission's "verified, closed work" by making the time it takes visible.

## Scope
In: `dispatch.py record` and `solo_run.py` as they fill `duration_ms`, and the conductor's record calls (the completion notice carries the duration). Out: changing what a run does, timing targets (a later goal once the number is readable), and runs older than the window.

## Done when
- [K-006](../kpi/006-runs-without-duration.md) reads 5 or below for a window inside 2027-Q1.

## History
- 2026-12-10: proposed and activated in a /charter round; the maintainer chose the goal and the KPI target.
