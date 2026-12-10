---
id: K-008
title: Open GitHub issues older than 7 days
status: active
owner: maintainer
created: 2026-12-10
unit: count
direction: hold
target: "= 0"
baseline: {value: 0, date: 2026-12-10, source: gh issue list --state open (0 open issues), verified: true}
measure: gh issue list --state open --limit 200 --json number,createdAt
read: count of issues whose createdAt is more than 7 days before the read
cadence: weekly
goals: [G-006]
---
## Definition
Open issues on `kimgranlund/nonoun-work` filed more than 7 days before the read. An issue answered with a ticket and left open counts until it is closed.

## Reading it
- A point-in-time count: read it on the same weekday.
- Closed-issue history, for context: 105 closed, median 0.18 days to close, 4 over 7 days, longest 21.3 (2026-12-10).

## History
- 2026-12-10: proposed in a /charter round.
