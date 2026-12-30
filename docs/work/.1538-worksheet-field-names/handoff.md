---
id: T-1538
issue: 1057
title: "design: fill-worksheet works with a field named like a method of the browser"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A worksheet opens whatever its fields are called.

## Intent
- Do: call the method of the element through its prototype.
- Non-goals: refusing names, a change of the preview.
- Done when: the criteria below hold.

## Context
Found by codex in the review of the old notes on 2026-12-30 (#1039, `docs/reports/2026-12-30-note-verdicts.md`, line 2483 there). The commands are in the report. A field named `replaceChildren` makes the frame of the preview throw while it loads. The same page with the name `ok` works.

## Acceptance criteria
- [ ] 1. A worksheet with fields named `replaceChildren`, `append`, `remove` and `submit` opens, and its preview updates while typing, without an error in the console.
- [ ] 2. The other calls on forms and their elements in the assets of the skill are looked through, and the report names each place with the same risk.
- [ ] 3. The case is red without the repair.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/fill-worksheet/assets/places.js`, `plugins/design/skills/fill-worksheet/assets/worksheet.js`, `plugins/design/skills/fill-worksheet/scripts/check.mjs`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1538: Read in full. In batch 3 the long check (46 jobs) and the design check passed on the joined commit. Commit cbdfc2493f03a0b94fdb67184c4472cc1e03834f is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
