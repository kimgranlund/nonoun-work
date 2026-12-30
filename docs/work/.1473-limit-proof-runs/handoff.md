---
id: T-1473
issue: 942
title: "sdlc: a builder proves each rule once, and the guides close four small gaps"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A builder proves that each new rule matters, without hours of repeated runs.

## Intent
- Do: write the limit into the guide of the solo role, and close four gaps in the guides of the solo and the factory.
- Non-goals: less proof for a rule; a change to what a verifier checks.
- Done when: the criteria below hold.

## Context
Three tickets of 1.0.97 spent hours on such runs. All real faults were found by a checker who tried what a user would do. Beside this, rows 1872, 2072, 2123 and 2541 of `docs/reports/2026-12-30-open-notes-sdlc.md` are still true: `solo.md` lost the sentence on making the worktree first when the raw command is used; `factory.md` names `land_gate:` and not `gate_files:`; no line asks to keep writers out of a lane between the verdict and `finish`; only the `ask` skill says that the factory also reports the list of open questions.

## Acceptance criteria
- [ ] 1. `plugins/sdlc/agents/solo.md` says: remove each rule that you add or change once, and see its case fail. Repeat it only for a rule or a case that changed since. Run it on the smallest test that holds the case, not on a whole selftest, when such a test can run alone. The time saved goes into two tries as a user would do them, named in the report.
- [ ] 2. The form of the list `## Rule proofs` stays, and a verifier still samples it. No text asks for less than one proof for each rule.
- [ ] 3. Each of the four gaps is closed in the file that owns the fact, or the report shows the line that closed it before.
- [ ] 4. Both generated sets of agents are written again and their checks pass. The size limits of the agent files hold.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/agents/solo.md`, `plugins/sdlc/agents/factory.md`, `plugins/sdlc/adapters/codex/agents/**`, `plugins/sdlc/agents/solo-L*.md`, `plugins/sdlc/agents/factory-L*.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #948, checked by nonoun-author at a275574f0, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
