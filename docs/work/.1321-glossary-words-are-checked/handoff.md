---
id: T-1321
issue: 694
title: "docs: 'lane' gets one meaning in the glossary, and retired words are found by a check"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1321-t1321
worktree: ../nonoun-work.wt/T-1321-t1321
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A word in the glossary means one thing, and a word the glossary has retired is found by a check instead of by a reader.

## Context
`docs/references/glossary.md` holds 10 terms and a column of aliases nobody should write. No check was found that reads that column (2026-12-24). "Lane" is defined there as the route a ticket takes (`solo`, `fix`, `chain`), as `steps.py lane` prints it. `lanes.py`, `worktrees.md` and the session agents use it for the worktree a ticket is written in, and "fanout lane" is defined that way too. The maintainer asked for both to be fixed on 2026-12-24.

Many aliases in the column are ordinary words (`phase`, `mode`, `worker`, `rank`), so a check for all of them would mostly report correct sentences.

## Acceptance criteria
- [ ] 1. The glossary defines `lane` as the worktree and branch one ticket is written in, and has a term `route` for `solo`, `fix` or `chain`. The entry of `route` says that `steps.py lane` and the `Lane:` line keep their names. The entries of `fanout lane` and of any other term that uses the word agree.
- [ ] 2. It has an entry for `write area` (T-1320) that sets it apart from a lane, and for each other term that the report shows with two meanings in this repository. At most five new terms, each with two places that use it.
- [ ] 3. An alias in backticks in the last column is checked; an alias without them is advice, as today. The first line of the glossary and `docs/specs/doc-standards/knowledge-ops.md` say so.
- [ ] 4. `docs_check.py` warns, with file and line, where a checked alias stands as a whole word in a Markdown file that git tracks. It skips code spans and blocks, link targets, the glossary itself, `docs/work/`, `docs/reports/`, `docs/archive/` and changelogs. A repository without a glossary, or without a backticked alias, gets the output it got before.
- [ ] 5. The report lists for every alias how often it occurs, how many of those uses were read, and how many of the read ones have the retired meaning. For an alias that stays advice it names one correct use as `path:line`, since one already decides that it gets no backticks (narrowed on 2026-12-24 after the first check: reading all 805 uses of "mode" decides nothing more). Only an alias with no correct use elsewhere gets backticks. The places that use one are corrected in the same change, up to 30; with more, the alias stays advice and the report says so.
- [ ] 6. Prose that says "lane" for the route is corrected in `docs/references/` and `docs/specs/sdlc/` only. No command, output, file name, agent, skill or managed block changes.
- [ ] 7. Selftest cases cover a checked alias, an advice alias, a code span, a link target, a skipped folder and part of a longer word, and each fails when its rule is removed. `docs_check.py --root .` reports 0 errors.
- [ ] 8. `plan_check.py`, which reads the same alias column, still finds an alias that now stands in backticks. A selftest case fails without the change.

## Constraints
- Starts after release 1.0.88 (maintainer decision 2026-12-24).
- Out of scope: moving the glossary to `vocabulary.json`, other plugins' `terms.json` files, and renaming a command.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `docs/references/glossary.md`, `docs/specs/doc-standards/knowledge-ops.md`, `docs/specs/doc-standards/README.md` (the row and the rule line for S-8), `docs/specs/sdlc/**`, `plugins/sdlc/scripts/docs_check.py`, `plugins/sdlc/scripts/plan_check.py`
- Shared: `changelog.d/**`, `docs/references/**`

## Outcome

2026-12-24 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: eba54dc1f6e7
- Changed: see commits
- Commits: 7b434a3 T-1321: a case for the words around a skipped span; f095bda T-1321: a failing case for each rule of S-8; 8bdf5bc T-1321: criterion 5 asks for one correct use, not a count of all; 560adb2 T-1321: lane and route get one meaning each, and retired words are checked; 5a956b5 T-1321: scope takes in the rule list, which names every rule; 996ba95 T-1321: scope takes in plan_check.py, which reads the same column; f02bbce T-1321: record lane T-1321-t1321
- Check: 1 `lane` is the worktree and branch, `route` is a new term, other entries agree: pass
- Check: 2 entry for `write area` and for terms with two meanings, at most five new, two places each: pass
- Check: 3 backticked alias is checked, plain one is advice, both documents say so: pass
- Check: 4 `docs_check.py` warns with file and line, skips the listed places, unchanged output otherwise: pass
- Check: 5 the report lists for every alias its occurrences, reads and retired meanings, with a correct use ...: pass
- Check: 6 route prose corrected in `docs/references/` and `docs/specs/sdlc/` only; no command, output, file...: pass
- Check: 7 selftest cases fail when their rule is removed; `docs_check.py --root .` reports 0 errors: pass
- Check: 8 `plan_check.py` finds a backticked alias, with a selftest case that fails without the change: pass
- Follow-up: decide: plugins/sdlc/scripts/docs_check.py alias_rule reads line by line... -> notes.md
- Follow-up: decide: docs/specs/sdlc/solo-lane/solo-lane-contract.md:8 and... -> notes.md
- Follow-up: note: docs/specs/sdlc/solo-lane/solo-lane-assessment.md:2 pins the... -> notes.md
- Follow-up: note: docs/README.md:40 and docs/specs/sdlc/README.md:17 use plan file in... -> notes.md
