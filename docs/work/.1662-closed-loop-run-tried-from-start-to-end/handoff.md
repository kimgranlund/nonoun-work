---
id: T-1662
issue: 1320
title: "dev-tools: closed-loop-run is tried from start to end on a small sample"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
A reader who follows `closed-loop-run` for the first time reaches the result without guessing.

## Intent
- Do: Follow the text as written, on a small program with three planted faults, one of which cannot be repaired within the limits. Note every place where it leaves you to guess or is wrong, and repair these places.
- Non-goals: A new feature; a longer text where a clearer sentence is enough; a change to the description that starts the skill; paid calls.
- Done when: the criteria below hold.

## Context
No test starts from the text of `closed-loop-run`. Its worth is in the stops, so one run must end by a limit and not by success. The first five trials of this kind (#1301 to #1305) each found faults that a reader meets at once. Work in a temporary folder, with only the text of the skill and no help from this repository.

## Acceptance criteria
- [ ] 1. The pull request lists each place: file and line, what you expected, what happened, and the repair. A place left as it is has a reason.
- [ ] 2. Every command in the text ran as written, or is marked with the system that it needs.
- [ ] 3. A second run with the repaired text, by a fresh agent or a fresh session, reaches the result. What it still had to guess is listed.
- [ ] 4. What can be checked without a model becomes a small test that is red on the text of today. If nothing can, the pull request says so.
- [ ] 5. No `SKILL.md` is longer than before, or the pull request says what the added lines prevent.
- [ ] 6. One run ends by a limit, and its report lets a reader go on without asking.

## Constraints
- Files: `plugins/dev-tools/skills/closed-loop-run/**`
- Shared: `changelog.d/**`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1662: The long check is green on a Mac, and the guide now counts a probe as an attempt and names where a stopped run resumes. Commit 5af0fb02ceddc24e7234dad2dbdb2546b332fec2 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
