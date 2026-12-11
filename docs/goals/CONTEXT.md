# goals

One intended outcome per file (`G-NNN`): what, why, scope, owner, status, and the KPIs in `kpi/` that show it is met. The contract is [goals and KPIs](../specs/repo-onboarding/goals-and-kpi.md). Read the goal a ticket or a `/goal` block cites; a change plan goes in `planning/` or `specs/`.

## Mission
Six peer plugins that let Claude Code and Codex turn an ask into verified, closed work, at the lowest cost that still passes one independent verifier. The repository's purpose and ownership: [AGENTS.md](../../AGENTS.md#purpose-and-ownership); what improvements to SDLC are for: [the SDLC pillars](../specs/sdlc/pillars.md).

## Principles
- Done is better than perfect: trust capable models given useful context, and add a check or gate only for a defect that actually happened, with a negative control.
- Every ticket passes one independent verifier on a different model family; it is never weakened to save time or money.
- Resilience first: work survives interruption and is never traded for speed or cost.
- One home per fact: stale context is a defect, fixed in the same change.
- A new idea becomes a new ticket, never a larger one; replan once, then ask.
- The maintainer decides policy, model and effort values, and publishing.
- The brand-design council and the rsi Council stay separate and never reference each other.

<!-- sdlc:managed:start v2 sha256:b17ae6eb7956 -->
## Contents

- [001-fleet-load-without-gate-reds.md](001-fleet-load-without-gate-reds.md)
- [002-restart-and-blocked-run-cost.md](002-restart-and-blocked-run-cost.md)
- [003-solo-lane-first-pass.md](003-solo-lane-first-pass.md)
- [004-run-wall-time-recorded.md](004-run-wall-time-recorded.md)
- [005-release-green-first-run.md](005-release-green-first-run.md)
- [006-issues-answered-in-a-week.md](006-issues-answered-in-a-week.md)
<!-- sdlc:managed:end -->
