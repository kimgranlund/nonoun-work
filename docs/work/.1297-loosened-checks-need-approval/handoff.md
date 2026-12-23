---
id: T-1297
issue: 670
title: "sdlc: a ticket that loosens a check lands only with a person's approval"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-23
claimed_by: nonoun-author 2026-12-23
branch: lane/T-1297-t1297
worktree: ../nonoun-work.wt/T-1297-t1297
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
With write areas on, a ticket that loosens a check does not land until a person has approved it. Adding or tightening a check needs no approval (maintainer decision, 2026-12-22).

## Context
Nothing enforces that decision today: no script, and no verifier instruction, looks for a loosened check.

A replay of the last 120 landed tickets decided the shape. Check files change in about 70% of tickets and lose lines in about half, so a rule on touched files would stop most of them. A closed list of narrow signs stops almost none. But the one loosening a person really approved in that time, the `sweep` rule of T-1286, shows no such sign, and neither does a test T-1290 replaced with a narrower one. So the verifier's report carries this rule, and the script signs back it up.

`finish` reads `.sdlc/config` from the main checkout, so a lane cannot switch its own rule off. The verifier agents people run come from an installed release, so the instruction belongs in the prompt `dispatch.py prepare verifier` writes, not in the agent files.

## Acceptance criteria
All hold only with `write_areas: on`; without it nothing changes.

- [ ] 1. The verifier prompt asks for a `## Loosened checks` section: `None`, or one line per loosened check with its file and what no longer stops. It says what counts, in the words of `docs/planning/sdlc/write-areas.md#protected-files`. A finding there does not by itself make the verdict `fail`.
- [ ] 2. `lanes.py finish` stops before any commit or merge when the passing verifier report lists a loosened check, and prints each line. It also stops when that report has no such section, or an empty one, and says to ask the verifier for it.
- [ ] 3. `finish` stops the same way on each of these signs between the merge base and the lane, and on no other: (a) an existing test file, or a script with a selftest, has fewer cases, counted in the forms listed below; (b) an existing file has more skipped cases and no more running ones; (c) a `job` line is gone from `check.sh`; (d) a `job` line moved from `fast` to `full`; (e) in `.sdlc/config`, `write_areas:` or `land_gate:` changed or gone, `max_writers:` raised, or a `shared_paths:` entry added. A file new in the lane shows no sign.
  The forms counted in Python, and no others: test and case functions; a labelled call by bare name or as a method (`expect(...)`, `c.expect(...)`); a row of a list, tuple or dict table that the selftest code loops over, whatever its name; an `assert` statement in selftest code. The other languages are counted as built. A form left out, such as a helper with a name of its own (`_run_gate(...)`), is named in the documents of criterion 7 and is the verifier's to report. (Narrowed on 2026-12-23 after the first check.)
- [ ] 4. `lanes.py finish <lane> --approved "<who: why>"` lets such a lane land. The text follows the rule `dispatch.py --approved` uses, and a value that breaks it is refused. The approval and the lines it covers are kept in the closed ticket's `## Outcome`. `--approved` does not lift a missing section, a failed verdict or a red gate.
- [ ] 5. A replay over the landed tickets of the last 120 merges, run once and reported, prints how many each sign stops. More than 6 in total is a defect of the sign, not a finding about the tickets.
- [ ] 6. A selftest case plants each sign (a) to (e) and each report state (`None`, a listed line, no section), with a clean neighbour that lands. Each case fails when its rule is removed.
- [ ] 7. `docs/planning/sdlc/write-areas.md` (Protected files), `plugins/sdlc/references/worktrees.md` and `docs/references/sdlc-internals.md` say what is enforced, by what, and what only the verifier can see. The planning page holds the replay numbers.

## Constraints
- Out of scope: detecting by script a raised limit, a widened allowed list or a refusal turned into a warning. Those are the verifier's.
- Put the signs in a script of their own with a selftest, so `lanes.py` gains only the call.
- Which scripts judge a landing is T-1298, not this ticket.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/loosened.py`, `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/scripts/results.py`, `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/scripts/check.sh`, `docs/planning/sdlc/write-areas.md`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`, `plugins/sdlc/references/worktrees.md`

## Outcome

2026-12-23 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 578e004cb925
- Changed: see commits
- Commits: 5471db3 T-1297: the example of a check that can go unseen is one that does; 4379055 T-1297: tests for three counting rules; say what a removed check inside a case hides; 1153104 T-1297: count lost test cases in the listed forms; 86e59d1 T-1297: say which forms of a test case are counted; c440921 T-1297: a ticket that loosens a check lands only with a person's approval; 684bfa1 T-1297: record lane T-1297-t1297
- Check: 1 the verifier prompt asks for `## Loosened checks` with the planning page's words and no automatic...: pass
- Check: 2 `finish` stops before commit or merge on a listed line, a missing section or an empty one: pass
- Check: 3 `finish` stops on each sign (a) to (e) and on no other: pass
- Check: 4 `--approved` lands, is checked, is kept in `## Outcome`, and lifts nothing else: pass
- Check: 5 replay over the last 120 merges stops at most 6: pass
- Check: 6 selftest plants each sign and report state with a clean neighbour, and each case fails when its r...: pass
- Check: 7 the three documents say what is enforced, by what, and what only the verifier sees; the planning ...: pass
- Follow-up: note: no gate receipt covers this tree gate_receipt.py covers rc 1 for... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/loosened.py:171-183: removing the only counted... -> notes.md
