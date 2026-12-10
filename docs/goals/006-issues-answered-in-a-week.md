---
id: G-006
title: No GitHub issue waits more than 7 days
status: active
owner: maintainer
created: 2026-12-10
horizon: 2027-Q1
kpis: [K-008]
---
## Outcome
No open GitHub issue on this repository is older than 7 days: each is built, declined or answered with a ticket within a week of filing.

## Why
Issues are how consumers of all six plugins report defects. Of 105 closed issues the median closed in 0.18 days, but 4 took over 7 days and the longest 21.3. It serves the mission across every plugin, not only sdlc.

## Scope
In: every open issue on `kimgranlund/nonoun-work`. Out: pull requests, and issues in other repositories.

## Done when
- [K-008](../kpi/008-issues-open-past-7-days.md) reads 0 at every weekly read through 2027-Q1.

## History
- 2026-12-10: proposed and activated in a /charter round; the maintainer chose the goal and the KPI target.
