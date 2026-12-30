---
id: T-1482
issue: 962
title: "brand-design: American English in the skills and in what they write"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: [794]    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
The skills of the brand-design plugin, and the text they produce by default, use American spelling.

## Intent
- Do: the brand-design part of issue #794. The design skills follow in a ticket of their own.
- Non-goals: a change to the voice of a brand, to quotes, to official names, to field names that others read, or to a language the user chose.
- Done when: the criteria below hold.

## Context
The maintainer asked for this in #794 and lists there what to keep. On the commit it names, a search found 30 candidates in 15 files; some are right in American English or stand in a quote.

## Acceptance criteria
- [ ] 1. The report lists each candidate of the search with its decision: changed, or kept with the reason (a quote, a name, a field, right as it is).
- [ ] 2. No quote, title, identifier or field name changed. A file name changes only together with every reference to it.
- [ ] 3. The skill that writes text for a brand says which spelling it uses without a wish of the user, and that the language and the spelling of the brand or the user go first.
- [ ] 4. A check finds a British spelling in a new line of the plugin and names file and line. Its list of words is short and comes from this search. A kept place is listed with its reason. The check has a case that is red. It is a new script, `scripts/check_spelling.py`, with its words, its plugins and its kept places in a data file beside it, so T-1485 only adds data. One line in `plugins/sdlc/scripts/check.sh` starts it in the fast tier.
- [ ] 5. The checks for packaging, links and skill routing pass.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/brand-design/**`, `scripts/check_spelling.py`, `scripts/spelling.json`, `plugins/sdlc/scripts/check.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #972, checked by nonoun-author at f9f8efdb3, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
