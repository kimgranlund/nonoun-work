---
id: T-1411
issue: 802
title: "context: compare a shortened guide with its source, rule by rule"
type: feature        # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
A shorter guide does not lose a rule without anybody noticing.

## Intent
- Do: a command that lists the rules of the old text that it does not find in the new one, for a person or an agent to judge.
- Non-goals: judging meaning; keeping a list of all rules.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 52 on the What shipped page on 2026-12-28. In two of three tickets that needed three checks (T-1290, T-1291, T-1293) a shorter guide had dropped rules. `old_sentences.py` of `context-system` (T-1386) already splits texts into sentences.

## Acceptance criteria
- [ ] 1. It takes a file and a base commit, or two files, and lists each old sentence with a duty, a ban or a number that has no near match in the new text, with its line.
- [ ] 2. A rule that moved to another named file counts as kept, with the place.
- [ ] 3. The output calls itself a list of hints and gives the step of reading each.
- [ ] 4. On the lost rules of T-1290 and T-1291 it lists them. The report says how many hits were wrong.

## Constraints
- Files: `plugins/context/skills/context-system/**`
- Shared: `changelog.d/**`, `plugins/context/AGENTS.md`
