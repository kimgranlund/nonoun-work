---
id: K-007
title: Share of releases green on their first full check and first CI run
status: active
owner: maintainer
created: 2026-12-10
unit: percent
direction: hold
target: "= 100"
baseline: {value: 100, date: 2026-12-10, source: gh run list --workflow release-check.yml (62 of 62 v* tags, CI half only), verified: true}
measure: gh run list --workflow release-check.yml --limit 100 --json headBranch,conclusion,createdAt
read: of the v* tags in the window, the share whose earliest run's conclusion is success and whose release report's full check.sh row shows no --rerun
cadence: per release
goals: [G-005]
---
## Definition
A release counts as green when both hold: its earliest release-check CI run on the tag succeeded, and its `docs/reports/<date>-release-1-0-N.md` Verification row for the full `check.sh` records a pass on the release sha with no `--rerun`.

## Reading it
- The CI half is one command; the full-check half is read by hand from the release reports.
- The baseline covers the CI half only: 62 of 62 tags. The full-check half was not tallied for past releases.
- A release cut after a fixed red full run counts as not green, even when the tag itself was never red.

## History
- 2026-12-10: proposed in a /charter round.
