---
id: T-1522
issue: 1033
title: "design: two page builders never write over the file they read"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A built page never replaces the data it was built from.

## Intent
- Do: compare the target with every input before anything is written, in both builders.
- Non-goals: a change of the pages, the schema or the collector.
- Done when: the criteria below hold.

## Context
Found by codex and replayed by nonoun-author on a Mac on 2026-12-30: `build.mjs` of `wireframe-review` and of `ship-digest` exit 0 when source and target are the same file, and the JSON becomes HTML.

## Acceptance criteria
- [ ] 1. `wireframe-review`: a target that is the manifest, the feedback or the controller is refused before writing, with the name of the file. The input keeps every byte.
- [ ] 2. `ship-digest`: the same for the digest.
- [ ] 3. A hard link, a symbolic link and another spelling of the same path are refused too. A case holds each.
- [ ] 4. A separate page can be built twice in a row.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/wireframe-review/scripts/build.mjs`, `plugins/design/skills/wireframe-review/scripts/selftest.mjs`, `plugins/design/skills/ship-digest/scripts/build.mjs`, `plugins/design/skills/ship-digest/scripts/check.mjs`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1522: Both page builders now refuse to write over a file they read, also through a link. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit c999c2de7540be08428d01ce6ce40cdadd6eea30 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
