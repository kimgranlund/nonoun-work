---
id: T-1531
issue: 1048
title: "sdlc: a check that disappears inside a test is named"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A landing says when a test keeps its name and loses a check.

## Intent
- Do: compare the checks inside each test that exists on both sides.
- Non-goals: judging whether a changed check is weaker; new languages.
- Done when: the criteria below hold.

## Context
Decided by the maintainer on 2026-12-30, on the review of the open choices (#1031, `docs/reports/2026-12-30-open-choices.md`, question 2): "Extend the checks (Recommended)". `loosened.py` counts whole cases. A test function that loses one of its three assertions gives no sign (note 2062). A warning has a price: every one stops a landing for a review.

## Acceptance criteria
- [ ] 1. A test that exists before and after and has fewer checks inside gives a sign with file, test and both numbers. Python: `assert`, the methods of `unittest`, and the labelled calls the script knows. JavaScript and TypeScript: `assert` and `expect` calls.
- [ ] 2. No sign when the check moved to another test or a helper of the same change, when a loop over rows replaces single checks and as many rows stand there, and when the whole test was already reported. One case each.
- [ ] 3. The approval works as for the other signs.
- [ ] 4. Tried on the last 60 landings of this repository: the report lists every new sign with a sentence whether it was a real loss. If more than one in four is a false alarm, the ticket ends with that list and a proposal, and nothing changes.
- [ ] 5. Each rule has a case that is red without it.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/loosened.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-30 · lane: full L3 · verdict: closed by reason (Tried and not built, by criterion 4 of the ticket: over the last 60 landings the rule gave one new warning, and it was a false alarm. The landing check stays as it is. Evidence and a proposal: https://github.com/kimgranlund/nonoun-work/issues/1048#issuecomment-8229425890) · verifier: none · base: none
- Changed: see commits
- Commits: none
