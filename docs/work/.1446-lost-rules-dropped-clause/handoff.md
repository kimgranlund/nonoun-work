---
id: T-1446
issue: 889
title: "context: the comparison of a shortened guide reports a dropped part of a sentence"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
`lost_rules.py` reports a rule that lost one of its parts, also when most of its words stay.

## Intent
- Do: name the words that are missing when a sentence has only a near match.
- Non-goals: judging meaning; a language model; a change to how sentences are split.
- Done when: the criteria below hold.

## Context
The script calls a sentence kept when the new guide holds one with 90 percent of the same words. In a long sentence a whole duty fits in the other 10 percent. Tried on 29 December:

- Old: "Before you publish the page, always run the full check on the final commit, read its last line, compare the number of jobs with the previous run and keep the log."
- New: the same sentence without "and keep the log".
- Output: "0 hints with signal words or numbers".

## Acceptance criteria
- [ ] 1. The example above gives a hint that shows the missing words. With the old script it is silent.
- [ ] 2. A sentence with another order or with a few other words, and no part missing, gives no hint. At least five such pairs are in the test.
- [ ] 3. A dropped exception ("unless ..."), condition ("if ...") and list item each give a hint, in a sentence of 25 words or more.
- [ ] 4. The report lists the hints of the old and the new script for three guides of this repository that were shortened, with the number of false ones.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/context/skills/context-system/scripts/lost_rules.py`, `plugins/context/skills/context-system/tests/test_lost_rules.py`
- Shared: `plugins/context/changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #892, checked by nonoun-author at c50e02774, merged with 8f6bb7cf8. Conditions beside a changed word are found now. I added when, until, while, before, after, without and or to the list, with cases.) · verifier: none · base: none
- Changed: see commits
- Commits: none
