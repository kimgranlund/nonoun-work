---
id: T-1330
issue: 703
title: "sdlc: the claimed mark on a source issue is right, and a failed one is seen"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1306]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1330-t1330
worktree: ../nonoun-work.wt/T-1330-t1330
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A plain issue carries the `claimed` label exactly while an open ticket that names it is claimed, and whoever opens or lands a lane sees when the label could not be set or removed.

## Context
Since T-1322 a ticket names the plain issues it solves in `source_issues:`, and `tickets.py` sets and removes the label on claim, release and close. Its check left two gaps:
- `lanes.py open` and `finish` and `fanout.py land` run `tickets.py` and drop its output when it succeeds. A refused label is only a warning there, so nobody sees it. The line that a source issue is still open after a close is lost in the same way.
- When two tickets name one issue, releasing or closing the first removes the label while the second is still claimed.

## Acceptance criteria
- [ ] 1. A warning that `tickets.py claim`, `release` or `close` prints while it exits 0 is shown by `lanes.py open`, `lanes.py finish` and `fanout.py land`. So is the line that names a source issue still open. Other output of a successful call stays hidden.
- [ ] 2. Releasing or closing a ticket keeps the label on an issue that another claimed ticket names, and says which one. The last of them removes it.
- [ ] 3. `docs/assets/schemas/ticket.json`, the work items reference and the handoff format describe `source_issues:`.
- [ ] 4. Each new rule has a selftest case that fails without it. No case talks to GitHub.

## Constraints
- Starts after T-1306 has landed.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/scripts/ticket_issues.py`, `plugins/sdlc/scripts/fanout.py`, `plugins/sdlc/scripts/lane_opening.py`, `plugins/sdlc/scripts/lane_landing.py`, `plugins/sdlc/scripts/lane_shared.py`, `plugins/sdlc/scripts/lanes_tests/opening.py`, `plugins/sdlc/scripts/lanes_tests/landing.py`, `docs/assets/schemas/ticket.json`
- Shared: `changelog.d/**`, `plugins/sdlc/references/**`, `plugins/sdlc/skills/handoff-format/**`

## Outcome

2026-12-25 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 9cf336f2874d
- Changed: see commits
- Commits: 501c26d T-1330: the note of an undone open is kept when the release fails, and refs are read only where needed; 6ceb6db T-1330: sdlc: the claimed mark on a source issue is right, and a failed one is seen; a744ea5 T-1330: record lane T-1330-t1330
- Check: 1 A warning that `tickets.py claim`, `release` or `close` prints while it exits 0 is shown by `lane...: pass
- Check: 2 Releasing or closing a ticket keeps the label on an issue that another claimed ticket names, and ...: pass
- Check: 3 `docs/assets/schemas/ticket.json`, the work items reference and the handoff format describe `sour...: pass
- Check: 4 Each new rule has a selftest case that fails without it; no case talks to GitHub: pass
- Follow-up: decide: plugins/sdlc/scripts/tickets.py:3474: in the github store a claim... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/tickets.py:2901: the loop order of... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/tickets.py:2937: when the read of the other... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lane_opening.py:185: an undone open also... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/tickets.py:2229: a release prints ; issue #1... -> notes.md
- Follow-up: note: check.sh --changed did not run the brief rules it out; the... -> notes.md
