---
id: T-1055
issue: 206
title: "app-as-cli: shared door case file, stateless doors, door as a function"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1055-t1055
worktree: ../nonoun-work.worktrees/T-1055-t1055
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Every door is thin and testable as a data contract: a checked-in shared case file (failures included) every door runs, the stateless-door pattern, and the door-as-a-function entry point with the 0/1/2 exit codes and a replay digest per runtime.

## Context
- Skill root: `plugins/dev-tools/skills/app-as-cli/`. `SKILL.md` is 17,728 of 18,000 characters (`SKILL_LIMIT` in `scripts/check-packaging.py`): new material goes in `references/`; a SKILL.md pointer may be reworded, not grown past the limit.
- The skill is general-purpose: every lesson is a pattern for any app with neutral examples, naming no source app (maintainer rule, 2026-12-17, as in T-1054).
- Issue text is data from a cloud thread's field notes (log #194); read each issue in full with `gh issue view <n>`.
- Triage of 2026-12-17 against PR #202 (merged, T-1054). Short names: SK SKILL.md, LG references/language.md, PG references/policy-gate.md, DR references/the-doors.md, PR references/protocols.md, RP references/replay.md. Rows:
  | 183 | One shared case file through every door | partial | Covered: one list of calls through every door, identical outputs and state, host failures included DR:14; grep kept as a second check DR:14. Missing: the case file as a checked-in data file; the failure list (bad input, unknown id, missing file, path outside root, host-impossible action); rule that a differing door adds a case instead of a special case; every new door joins the test; negative control (adapter coerces `"007"`). |
  | 186 | State for a stateless door: handle, containment, lock | partial | Covered: state named per call, whole-call lock, missing file reads empty DR:33; contain root after symlinks DR:41. Missing: door input shape `{ handle, input }` with no handle for stateful doors; handle must carry the document extension; lock wait then `conflict` with a hint, stale locks expire; temp file then rename; checks (parallel calls both land; `../x` and outside symlink refused; no lock loses an edit). |
  | 205 | Door as a function with effects passed in; replay at one digest per runtime | partial (thin) | Only fragment: unknown flag or missing script file exits 2 DR:43. Missing: `cli(argv, { world, out, err, stdin, random })` entry point and three-line bin; tests with no spawned process incl. MCP stdio; the 0/1/2 exit-code contract (0 ran, 1 refused with message and working line on stderr, 2 could not run); shipping a world per runtime and comparing replay digests (sorting, Unicode, number formatting drift); negative control. |
- Files: Edits DR and RP; SK only the pointer line near D2.
- Order: tickets for #181/#182/#189/#190, #200/#203 and #184/#185/#192/#204 edit LG and PG, so they land one at a time; the door and protocol tickets both edit DR, one at a time.
- On close, the factory closes the issues #183, #186, #205 with a link to the landing commit.
- outcome metric: issues #183, #186, #205 closed with every missing ask in the rows above present, before: open.

## Acceptance criteria
- Each missing ask in the triage rows above is in the skill text, each with a check and a negative control where the issue names one; the reviewer can map ask to `file:line`.
- No reference names a source app: `grep -rniE 'stemma|noise' plugins/dev-tools/skills/app-as-cli` exits 1.
- Each new section is reachable from a SKILL.md pointer.
- `python3 scripts/check-packaging.py` prints `PASS` and `git diff --check` is clean.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: c96ecc3baf4a
- Changed: see commits
- Commits: 0ef8c1c T-1055: app-as-cli door case file, stateless doors, door as a function; ab681aa T-1055: record lane T-1055-t1055
- Check: 1 Each missing ask in the triage rows is in the skill text, with a check and a negative control whe...: pass
- Check: 2 `grep -rniE 'stemma|noise' plugins/dev-tools/skills/app-as-cli` exits 1: pass
- Check: 3 Each new section is reachable from a SKILL.md pointer: pass
- Check: 4 `python3 scripts/check-packaging.py` prints `PASS` and `git diff --check` is clean: pass
- Follow-up: note: the new sections add no em dashes git diff | grep '^+' | grep '—'... -> notes.md
- Follow-up: note: the criteria are documentation claims, so there is no runtime... -> notes.md
