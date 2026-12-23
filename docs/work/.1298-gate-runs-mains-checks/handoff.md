---
id: T-1298
issue: 671
title: "sdlc: a changed gate script does not judge its own landing"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1297]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-23
claimed_by: nonoun-author 2026-12-23
branch: lane/T-1298-t1298
worktree: ../nonoun-work.wt/T-1298-t1298
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A ticket that changes the scripts of the land gate is also judged by the version main has.

## Context
`lanes.py finish` runs `land_gate:` inside the merged code, so a ticket that weakens `check.sh` is judged by the weaker `check.sh`. Running main's file by its own path does not help: `check.sh` finds the scripts it tests from its own folder, so it would test main. The files have to be put into the merged tree.

Gate scripts changed in 26 of the last 120 landed tickets, so the extra run costs one gate on about one ticket in five.

## Acceptance criteria
- [ ] 1. `.sdlc/config` takes `gate_files: <glob>...`, default none, read from the main checkout. Without it nothing changes.
- [ ] 2. When a lane changes, deletes or renames a file that `gate_files:` matches, `finish` first runs `land_gate:` on the merged code with every such file as `into` has it. A file only the lane has stays. Red stops the landing before anything merges, and the message names the files and says main's own checks refused the change.
- [ ] 3. The normal gate on the merged code runs as before, also after a green first run. A lane that changes no such file runs no extra gate.
- [ ] 4. The tree with main's files is a throwaway: nothing of it reaches the landed commit, and it is gone after green, red and an interrupted run that is started again.
- [ ] 5. No receipt from one of the two runs stands in for the other.
- [ ] 6. When main's version cannot judge the change, for example because the ticket renames a script the gate runs, `finish --approved "<who: why>"` (T-1297) lands on the normal gate alone, and the approval is kept in the ticket's `## Outcome`.
- [ ] 7. Selftest cases: a lane that guts the gate script and breaks the code is refused; the same lane without the first run would land; a lane that tightens the gate script lands; an approval lands a renamed script. Each fails when its rule is removed.
- [ ] 8. This repository's `gate_files:` lists, one step deep: every script a `job fast` line of `check.sh` or a `CHECKS` row of `check-design.sh` starts to judge other files, every script such a judge starts as a command, and the modules it imports itself to judge with. What a listed file imports from further down is out of scope (narrowed 2026-12-23 after three checks: following every import puts an extra gate on 60 of 120 landings instead of 48); the references name that limit and say the verifier covers it. The references that describe `land_gate:` describe `gate_files:`.

## Constraints
- Starts after T-1297 has landed.
- A selftest that lives inside the script it tests (`lanes.py selftest`) cannot be protected this way. Say so in the reference; T-1297 covers it.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/fanout.py`, `plugins/sdlc/scripts/gate_receipt.py`, `.sdlc/config`, `docs/planning/sdlc/write-areas.md`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`, `plugins/sdlc/references/worktrees.md`

## Outcome

2026-12-23 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: c5529d4661b8
- Changed: see commits
- Commits: 63105c3 T-1298: criterion 8 says how deep the list of gate files goes; 5d1b29b T-1298: the references say how deep the list of gate files goes; dcd64bd T-1298: gate_files lists steps.py, which check.py lints shipped files with; 954b16a T-1298: gate_files lists every script the gate judges other files with; ad07ccb T-1298: main's gate files judge a lane that changes them; 30c6235 T-1298: record lane T-1298-t1298
- Check: 1 `.sdlc/config` takes `gate_files: <glob>...`, default none, read from the main checkout: pass
- Check: 2 A changed, deleted or renamed gate file gets a first run with main's copy, red stops before the m...: pass
- Check: 3 The normal gate runs as before, no extra run for an unrelated lane: pass
- Check: 4 The tree with main's files is a throwaway: pass
- Check: 5 No receipt from one run stands in for the other: pass
- Check: 6 `--approved` lands on the normal gate alone and the Outcome keeps it: pass
- Check: 7 The selftest cases, each failing when its rule is removed: pass
- Check: 8 `gate_files:` lists, one step deep, the judges, the commands they start and the modules they impo...: pass
- Follow-up: decide: some unlisted selftests also judge product files -> notes.md
- Follow-up: fix-now: docs/references/sdlc-internals.md:199 leaves these out "because... -> notes.md
- Follow-up: decide: criterion 8 says "every script such a judge starts as a command"... -> notes.md
- Follow-up: note: criterion 8 was narrowed on main in 63105c3b5, after this build's... -> notes.md
- Follow-up: note: the figures "60 of 120" and "48" in sdlc-internals.md:200 are... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/loosened.py does not read gate_files:, so a... -> notes.md
- Follow-up: decide: plugins/sdlc/agents/factory.md:59 mentions land_gate: and not... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/lanes.py case_checks_no_ticket: no case fails... -> notes.md
