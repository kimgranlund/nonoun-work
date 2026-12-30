---
id: T-1471
issue: 938
title: "context: the route trial compares one-word conclusions, and the skill names its two newest routes"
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
A trial whose question already holds its answer is caught, also when the answer is one word.

## Intent
- Do: compare one-word conclusions with the question, and name the two routes in the description and the trigger list.
- Non-goals: new routes; runs of a paid model.
- Done when: the criteria below hold.

## Context
Rows 2449 and 2557 of `docs/reports/2026-12-30-open-notes-rest.md`. `plugins/context/skills/context-system/scripts/trials.py` leaves a conclusion of one word, such as the name of a tool, out of the comparison with the question; only the field `givesAway` catches it. The description in `SKILL.md` and the trigger list do not name the two routes that came last.

## Acceptance criteria
- [ ] 1. A question that holds its one-word answer is reported, with the word. A common word that merely stands in both is not. A case holds each and is red with the code of today.
- [ ] 2. The trials that the skill ships still pass, or the report names each that is now caught and repairs its question.
- [ ] 3. The description names both routes and stays within the limit of `scripts/context_review_probes.json` and the packaging check. The trigger list has two positive examples and one near miss for each. No probe is run.
- [ ] 4. The descriptions for Claude Code and Codex stay equal.

## Constraints
docs/reports/2026-12-30-open-notes-rest.md- Files: `plugins/context/skills/context-system/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #944, checked by nonoun-author at 7e23f2bb1, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
