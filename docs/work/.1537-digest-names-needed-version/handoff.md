---
id: T-1537
issue: 1056
title: "sdlc, design: a digest that is too new for the page builder says so"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Somebody with two plugin versions that do not match knows which one to update.

## Intent
- Do: name the needed version of the builder, and point to it in the error.
- Non-goals: dropping fields, a looser check.
- Done when: the criteria below hold.

## Context
Found by codex in the review of the old notes on 2026-12-30 (#1039, `docs/reports/2026-12-30-note-verdicts.md`, line 2671 there). The commands are in the report. A digest from a newer `sdlc` with the field `not_tested` makes an older `ship-digest` stop with `unknown key not_tested`. The person sees no page and no way on.

## Acceptance criteria
- [ ] 1. `digest.py collect` writes the lowest version of the `design` plugin that reads its output to the error stream, and it is right for the current fields. A check fails when a field is added without that.
- [ ] 2. The builder answers an unknown key with the key and the sentence that the `design` plugin may be older than the file and how to update it.
- [ ] 3. The check of the data is as strict as before.
- [ ] 4. The guide of `ship-digest` says it in one sentence.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/digest.py`, `plugins/design/skills/ship-digest/scripts/build.mjs`, `plugins/design/skills/ship-digest/SKILL.md`, `plugins/design/skills/ship-digest/scripts/check.mjs`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1537: Read in full. In batch 4 the long check (173 jobs) and the design check (56 checks) passed on the joined commit. Commit bd9ec4c230612df32f34196b952a8805257c6637 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
