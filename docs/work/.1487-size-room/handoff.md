---
id: T-1487
issue: 971
title: "repository: the checks say when a guide has almost no room left"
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
Two changes that each fit no longer push a skill guide over its limit without a word before they are joined.

## Intent
- Do: one notice in the package check.
- Non-goals: another limit, a shorter guide, a red result for a guide within its limit.
- Done when: the criteria below hold.

## Context
On 2026-12-29 one pull request brought `plugins/sdlc/skills/onboard/SKILL.md` to 18,462 characters. The limit is 18,000 and it stood at 17,876 before. Its author had left the full checks to the maintainer session, so it showed only after 24 changes were joined.

## Acceptance criteria
- [ ] 1. `python3 scripts/check-packaging.py` prints one line for each `SKILL.md` that has less than 300 characters of room, with its size, the limit and the room. The exit code stays 0.
- [ ] 2. With `--sizes <path>` it prints the size and the room of that guide only and is done in under a second, so a builder can run it alone. A guide over the limit is exit 1 there.
- [ ] 3. The limit is read from the one place that holds it today. A case at the edge (300 and 299 left, exactly at the limit, one over) is in the selftest.
- [ ] 4. The issue text for builders in `plugins/sdlc/agents/solo.md` stays as it is; the maintainer guide names the command where it speaks of validation.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/check-packaging.py`, `docs/references/maintainer-guide.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1487: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit 7ecb33dfa98ff16cd56499d7ab650b0d4cc08f8c is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
