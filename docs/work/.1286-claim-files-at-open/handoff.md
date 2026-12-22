---
id: T-1286
issue: 659
title: "sdlc: a ticket claims the files it writes when its lane opens"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1286-t1286
worktree: ../nonoun-work.wt/T-1286-t1286
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Two tickets that write the same file are never open together, because opening a lane claims the files its ticket lists.

## Intent
- Do: claim at `lanes.py open`; enforce the writer limit; tell agents how to list files and what to do at a refusal.
- Non-goals: checks at landing (T-1288), the verifier's commit (T-1287), `fanout.py run`, any change of default.
- Done when: the criteria below hold.

## Context
Design: `docs/planning/sdlc/write-areas.md`, rules 1 to 5 and 8. `lanes.py claim` (`claim_paths`, T-0874) already refuses an own claim that meets another open lane's, lets two append claims meet with a warning, and `close` drops a lane's claims. Nothing calls it when a lane opens, and no agent text mentions it. On 2026-12-22 five overlapping tickets changed `lanes.py`, with no claim recorded.

In a replay of the last 40 landed tickets, 20 had a `Files:` line, 19 of those changed nothing outside it (changelogs and generated files left out), and 12 named a whole plugin. Claims on the lists as written would have made the queue almost serial (67.6 h, against 37.9 h with exact lists and shared paths as append), so criteria 6 to 8 are as important as the refusal.

Lane: solo at L3. It is one mechanism in one script, so a plan adds nothing.
 `scope_text` already reads `Files:` lines for another check.

## Acceptance criteria
- [ ] 1. With the setting on, `lanes.py open <lane> --ticket <id>` claims the handoff's `Files:` paths as own and its `Shared:` paths as append, in the same locked step that creates the lane. Two opens at the same moment on one file give one lane and one refusal.
- [ ] 2. A `Files:` path another open lane claims refuses the open, names that lane and the path, and leaves no branch, worktree, record or claim behind.
- [ ] 3. A ticket with no `Files:` line opens only when no other writer lane is open, and while it is open no other writer lane opens. The refusal says to add the line.
- [ ] 4. `max_writers: <n>` (default 4 with the setting on) refuses one writer lane more and names the open ones.
- [ ] 5. A folder path, a glob and a file not created yet are all claimed as meant, and a path outside the repository is refused.
- [ ] 6. A path that matches a `shared_paths:` glob of `.sdlc/config` is claimed as append even when the ticket lists it under `Files:`, so two tickets that both list the changelog folder open together.
- [ ] 7. A `Files:` entry that covers a whole plugin or top-level folder opens with a warning that names it. A lane can give back part of its claim: after it releases a folder and claims one file in it, another ticket can open on the rest.
- [ ] 8. The ticket templates, `handoff-format`, `factory.md`, `solo.md` and `references/worktrees.md` say how to write both lines, to list files and not whole plugins, that a writer releases what it will not change once it has read the code, and that it claims a further file before it edits it and stops when the claim is refused.
- [ ] 9. With the setting off, the existing `lanes.py` selftest passes unchanged.

## Constraints
- Off unless `.sdlc/config` has `write_areas: on`; without it every command prints and does what it does today.
- Each new guard has a case that fails when the guard is removed.
- Build on `claim_paths`; no second claim store.
- Files: `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/skills/ticket/templates/**`, `plugins/sdlc/skills/handoff-format/**`, `plugins/sdlc/agents/**`, `plugins/sdlc/adapters/codex/agents/**`, `plugins/sdlc/references/worktrees.md`
- Shared: `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`, `changelog.d/**`

## Outcome

2026-12-22 · lane: solo L3 · verdict: pass · verifier: verifier-L2 (sonnet) · base: 95841020ca20
- Changed: see commits
- Commits: 44b1cbb T-1286: skip lines in the close format; 0f538b2 T-1286: lane solo, skipped roles; 971a35a T-1286: a ticket claims the files it writes when its lane opens; 1e1bdbb T-1286: record lane T-1286-t1286
- Check: 1 open claims Files as own and Shared as append in the locked step; two opens on one file give one ...: pass
- Check: 2 a claimed Files path refuses, names lane and path, leaves nothing: pass
- Check: 3 a ticket with no Files line opens only alone, and nothing opens beside it: pass
- Check: 4 max_writers, default 4: pass
- Check: 5 folder, glob, new file claimed as meant; outside refused: pass
- Check: 6 shared_paths makes a Files entry append: pass
- Check: 7 whole plugin warns; release gives part back: pass
- Check: 8 templates, handoff-format, factory.md, solo.md, worktrees.md say how to write both lines and what...: pass
- Check: 9 setting off, existing lanes.py selftest passes unchanged: pass
- Follow-up: decide: plugins/sdlc/scripts/lanes.py:1249 with the setting on, sweep... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes.py:1248 the comment "whose status was... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes.py:4008 with the setting off, claim and... -> notes.md
- Follow-up: note: plugins/sdlc/skills/ticket/templates/feature.md:26 new tickets... -> notes.md
- Follow-up: fix-now: docs/planning/sdlc/write-areas.md:7 still says "Not built", though... -> notes.md
