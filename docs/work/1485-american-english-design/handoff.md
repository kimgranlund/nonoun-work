---
id: T-1485
issue: 966
title: "design: American English in brand-system and ui-design-system"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: [794]    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
The two design skills that issue #794 names, and the text they produce by default, use American spelling.

## Intent
- Do: the design part of issue #794, with the check that the ticket for brand-design adds.
- Non-goals: other design skills; quotes, official names, contract values and field names that others read.
- Done when: the criteria below hold.

## Context
The maintainer asked for this in #794 and lists there what to keep. It counted 124 candidates in 28 files of `ui-design-system`, two of them file names (`references/colour.md`, `references/behaviour.md`). Many open changes touch these files: start only when `main` holds #954 and #936, and build on the branch of T-1482 (#962) for the check.

## Acceptance criteria
- [ ] 1. The report lists each candidate with its decision: changed, or kept with the reason.
- [ ] 2. A renamed reference file has every link and every check that names it changed with it. A search for the old name finds nothing outside changelogs, reports and tickets.
- [ ] 3. No contract value, key, token name or fixture that a consumer compares changes. The outputs of the scripts of both skills are the same before and after, except for the words named in the report.
- [ ] 4. The check of T-1482 also covers these two skills, with each kept place listed.
- [ ] 5. `SKILL.md` of each skill stays below its size limit, and the design checks without a browser pass.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/brand-system/**`, `plugins/design/skills/ui-design-system/**`, `scripts/spelling.json`
- Shared: `changelog.d/**`
