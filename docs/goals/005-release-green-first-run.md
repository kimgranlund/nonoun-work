---
id: G-005
title: Every release is green on its first run
status: active
owner: maintainer
created: 2026-12-10
horizon: 2027-Q1
kpis: [K-007]
---
## Outcome
Every marketplace release passes the full `check.sh` on its release commit without a `--rerun`, and its release-check CI run passes on the first try.

## Why
A red release run costs a fix, a rerun and a second look at a tagged tree; [the release runbook](../references/release.md) assumes green. It protects the mission's "verified" claim for what users install. All 62 `v*` tags so far passed release-check CI on their first run, so this goal guards a level already held.

## Scope
In: the full check before the tag and the release-check CI run, for every `v*` tag in the horizon. Out: lane-level `check.sh --changed` runs, and CI on branches.

## Done when
- [K-007](../kpi/007-release-first-run-green.md) reads 100 for the releases tagged in 2027-Q1.

## History
- 2026-12-10: proposed and activated in a /charter round; the maintainer chose the goal and the KPI target.
