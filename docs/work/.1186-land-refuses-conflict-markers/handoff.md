---
id: T-1186
issue: 521
title: "bug: sdlc: lanes.py finish lands a merge that still holds conflict markers"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1186-t1186
worktree: ../nonoun-work.worktrees/T-1186-t1186
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`lanes.py finish` refuses to land a ticketed lane whose commits add a conflict marker, as it already does for a ticketless lane.

## Intent
- Do: run the existing T-0872 marker guard (`diff_markers` over the staged change and over `git log --cc` of `<into>..<branch>`) in the ticketed finish path (`finish_steps`) before its commit and land steps, with the same stop messages and nothing committed or merged; add a ticketed case to the selftest beside `case_finish_markers`.
- Non-goals: a new marker pattern; checking trailing whitespace; any change to the ticketless path; a check.sh job.
- Done when: the acceptance criteria below hold.
- If Do needs more steps than this level allows (L1-L2 3, L3 6, L4 10, L5 15), file two tickets.

## Context
Defect seen 2026-12-20: landing T-1181, the factory merged main into the lane, a resolve script failed, and the shell chain committed `CHANGELOG.md` with `<<<<<<< HEAD`, `=======` and `>>>>>>> main` lines ("Merge main into lane/T-1181-t1181", e7d9fa74a). `lanes.py finish T-1181-t1181 --verifier-agent-id ...` then merged it to main (da99b8ddb) and pushed; the markers were removed a minute later in 75c40bd0e.

`plugins/sdlc/scripts/lanes.py` has the guard (T-0872, `MARKER_RE`, `diff_markers`, docstring "marker guard"), but only `finish_ticketless` calls it (the `stop('commit', 'conflict marker in ...')` and `stop('land', ...)` lines). `finish_steps`, the path every ticketed lane takes, never does. The guard's log form must cover a merge commit resolved with markers (it uses `git log --cc`), which is exactly this case.

## Acceptance criteria
- [ ] `python3 -B plugins/sdlc/scripts/lanes.py selftest` passes with a new ticketed case: a lane whose branch holds a merge commit that added `<<<<<<< ` and `>>>>>>> ` lines (then a clean tip is not required) stops with `land: stopped: conflict marker in <path> at <sha7> ...; nothing merged`, main unmoved and the lane open; a staged marker stops the commit step; a lane without markers still lands (control).
- [ ] Removing the new guard call from `finish_steps` in a disposable copy turns that case red.
- [ ] `python3 plugins/sdlc/scripts/check.py`, `bash plugins/sdlc/scripts/check.sh --changed` and `git diff --check` pass; the `finish` docstring says the guard covers ticketed lanes; CHANGELOG Unreleased names the fix (T-1186, #521).

## Constraints
Local checks only, in temporary repositories. Do not change the ticketless path's behavior or messages.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 2acaca99e407
- Changed: see commits
- Commits: 150271d T-1186: bug: sdlc: lanes.py finish lands a merge that still holds conflict markers; 4bdd245 T-1186: lanes.py finish refuses conflict markers on ticketed lanes; c4f2677 T-1186: record lane T-1186-t1186
- Check: 1 `python3 -B plugins/sdlc/scripts/lanes.py selftest` passes with the new ticketed case (staged mar...: pass
- Check: 2 Removing the new guard call from `finish_steps` in a disposable copy turns the case red: pass
- Check: 3 check.py, `check.sh --changed`, `git diff --check`, finish docstring, CHANGELOG: pass
- Follow-up: note: plugins/sdlc/scripts/lanes.py:5051 case_finish_markers, the... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes.py:5088 with the staged guard removed... -> notes.md
