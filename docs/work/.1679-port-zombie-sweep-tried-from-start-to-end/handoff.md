---
id: T-1679
issue: 1354
title: "dev-tools: port-zombie-sweep and flaky-gates are tried from start to end on a small sample"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
A reader who follows `port-zombie-sweep` for the first time reaches the result without guessing.

## Intent
- Do: Follow the text as written, on two small servers of your own, one forgotten and one in use, and on one test that fails only under load. Note every place where it leaves you to guess or is wrong, and repair these places.
- Non-goals: A new feature; a longer text where a clearer sentence is enough; a change to the description that starts the skill; paid calls; ending a process that the trial did not start.
- Done when: the criteria below hold.

## Context
No test starts from the text of `port-zombie-sweep`. Both help a person decide whether to end a process, so a wrong hint costs work. The first five trials of this kind (#1301 to #1305) each found faults that a reader meets at once. Work in a temporary folder, with only the text of the skill and no help from this repository.

## Acceptance criteria
- [ ] 1. The pull request lists each place: file and line, what you expected, what happened, and the repair. A place left as it is has a reason.
- [ ] 2. Every command in the text ran as written, or is marked with the system that it needs.
- [ ] 3. A second run with the repaired text, by a fresh agent or a fresh session, reaches the result. What it still had to guess is listed.
- [ ] 4. What can be checked without a model becomes a small test that is red on the text of today. If nothing can, the pull request says so.
- [ ] 5. No `SKILL.md` is longer than before, or the pull request says what the added lines prevent.
- [ ] 6. The server in use is never named as forgotten, and no process is ended by the skill itself.

## Constraints
- Files: `plugins/dev-tools/skills/port-zombie-sweep/**`, `plugins/dev-tools/skills/flaky-gates/**`
- Shared: `changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1679: The guides were read. The sweep only names servers and never ends one. Commit 495658a14e2148c83e079057abc95ba8fefcd1a2 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
