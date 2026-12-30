---
id: T-1409
issue: 800
title: "sdlc: list the rules without a failing test before the independent check"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
The builder and the factory see which new rules no test holds, before a checker is paid to find them.

## Intent
- Do: a command that removes each added condition, operand, wrapping call and list entry of the changed code one at a time in a copy, runs the named tests, and lists what stays green.
- Non-goals: proving that a test is good; code that no test command covers.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 64 on the What shipped page on 2026-12-28. Three of seven tickets of 1.0.90 failed their first check this way (T-1336, T-1337, T-1339), and T-1386 did on 2026-12-28. Its builder had removed 516 pieces by a script of its own, but no wrapping calls. Several builders have now written such a script, each a new one.

## Acceptance criteria
- [ ] 1. One command takes the base commit and a test command, and lists every removal that stays green with file and line. Python and JavaScript.
- [ ] 2. It works on a copy and never changes the lane. It stops at a time limit and says how much it did not try.
- [ ] 3. The solo guide names it in the step "Rule proofs", and the report carries its last line.
- [ ] 4. On the state of T-1386 before its repair (`bb57af796`) it lists the two rules that the checker found.

## Constraints
- Files: `plugins/sdlc/scripts/rule_proofs.py` (new), `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`, `plugins/sdlc/agents/solo.md`, `plugins/sdlc/adapters/codex/agents/sdlc-solo-*.toml` (generated)
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #869, checked by nonoun-author at 7f0652c31, merged with 5e95ab854. Tried on an older commit with `--lines 126-131`. It lists exactly the two known gaps. One removal without an end still uses up all the time, and T-1443 (#881) covers that.) · verifier: none · base: none
- Changed: see commits
- Commits: none
