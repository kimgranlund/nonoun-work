---
id: T-1549
issue: 1102
title: "sdlc: no guide waits for an answer that the lane script never gives"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
An agent that reads when to use the short lane `/sdlc:fix` gets a rule that can come true.

## Intent
- Do: Say in every guide what `steps.py lane` really answers (`solo`, `lean` or `full`), and that `/sdlc:fix` runs only when the user asks.
- Non-goals: A change of how the lane is chosen; a new answer of the script; closed tickets, dated reports and the changelog. `.claude/agents/nonoun-author.md` stays as it is: the maintainer changes it.
- Done when: the criteria below hold.

## Context
Checked on 2026-12-30: `lane_action` in `plugins/sdlc/scripts/steps.py` returns `solo`, `lean` or `full`. The root `AGENTS.md`, the maintainer guide, `plugins/sdlc/AGENTS.md`, `agents/factory.md`, the `fix` skill and two templates in `onboard.py` say that `/fix` runs "when the lane script prints `fix`". That never happens. `git grep` for `lane script` finds the places, also in other words.

## Acceptance criteria
- [ ] 1. No current guide, skill, agent or template says that the script prints `fix`, and each place that names its answers names all three. The report lists the places found and the search used.
- [ ] 2. A test compares the answers named in the guides with those that `lane_action` can return, and fails when a guide names another one or when the script gets a new one.
- [ ] 3. The managed block in the root `AGENTS.md` is written by the generator in `onboard.py`, not by hand, and `onboard.py check` is clean here. A project with the old text is told in the usual way that a newer text exists.
- [ ] 4. The roles for both hosts are generated again with `claude_roles.py generate` and `codex_roles.py generate`, and `generate --check` passes for both.
- [ ] 5. The description of the `fix` skill does not get longer, and `AGENTS.md` stays within its size limit.

## Constraints
- Files: `AGENTS.md`, `docs/references/maintainer-guide.md`, `plugins/sdlc/agents/factory.md`, `plugins/sdlc/adapters/codex/**`, `plugins/sdlc/skills/fix/**`, `plugins/sdlc/scripts/onboard.py`, `plugins/sdlc/scripts/steps.py`, `docs/specs/repo-onboarding/design.md`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1549: Read in full and tested in batch 5. No guide waits for the missing answer any more. Commit fc4eb7acae6794d76400a2729bc8611f0dd7ade7 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
