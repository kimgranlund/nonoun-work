---
id: T-1464
issue: 921
title: "repository: seven guides say again what the code does"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A reader of the guides gets the present behaviour.

## Intent
- Do: correct the seven places below.
- Non-goals: new rules; changes to scripts.
- Done when: the criteria below hold.

## Context
Confirmed on 2026-12-30 in `docs/reports/2026-12-30-open-notes-rest.md` (rows 2212, 2092, 1438, 2067, 1976, 2187 and 2186); read each row there for file, line and evidence. In short: the solo contract lists `fix` as an automatic lane, the script lists `lean`; the maintainer guide does not say what the reader record keeps (`tree_changed`); the compaction prompt names only the old state file; the internals assume that a selftest reads its own code only; the two plugin guides leave out the rule for skills of one plugin; the project instructions forbid the builder's model as reviewer and then fix one model without another choice; the pickup prompt and the brief of unfinished work do not name each other.

## Acceptance criteria
- [ ] 1. Each of the seven places says what the code does today. The report shows for each the line of code or the output that proves it.
- [ ] 2. No guide says the same fact in two places: where one exists, the other links to it.
- [ ] 3. `docs_check.py` ends without an error.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `docs/specs/sdlc/solo-lane/solo-lane-contract.md`, `docs/references/maintainer-guide.md`, `docs/references/sdlc-internals.md`, `docs/planning/compaction-prompt.md`, `plugins/context/AGENTS.md`, `plugins/code-projects/AGENTS.md`, `plugins/code-projects/skills/**`
- Shared: `plugins/*/changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #933, checked by nonoun-author at 25cb7b76e, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
