---
id: T-1737
issue: 1479
title: "sdlc: scout, dig, research and architect are tried from start to end on a small sample"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A reader who follows `scout` for the first time reaches the result without guessing.

## Intent
- Do: Follow the text as written, on a made-up shop with one odd line that an old commit explains, and one question that only an outside page answers. Note every place where it leaves you to guess or is wrong, and repair these places.
- Non-goals: A new feature; a longer text where a clearer sentence is enough; a change to the description that starts the skill; paid calls.
- Done when: the criteria below hold.

## Context
No test starts from the text of `scout`. Each of the four answers another kind of question. A reader with a question in plain words must reach the right one. Use a program in place of the agents, so the trial costs nothing. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining. The first five trials of this kind (#1301 to #1305) each found faults that a reader meets at once. Work in a temporary folder, with only the text of the skill and no help from this repository.

## Acceptance criteria
- [ ] 1. The pull request lists each place: file and line, what you expected, what happened, and the repair. A place left as it is has a reason.
- [ ] 2. Every command in the text ran as written, or is marked with the system that it needs.
- [ ] 3. A second run with the repaired text, by a fresh agent or a fresh session, reaches the result. What it still had to guess is listed.
- [ ] 4. What can be checked without a model becomes a small test that is red on the text of today. If nothing can, the pull request says so.
- [ ] 5. No `SKILL.md` is longer than before, or the pull request says what the added lines prevent.
- [ ] 6. Four questions in plain words lead to four different guides, and the pull request names the sentence that decided each.

## Constraints
- Files: `plugins/sdlc/skills/scout/**`, `plugins/sdlc/skills/dig/**`, `plugins/sdlc/skills/research/**`, `plugins/sdlc/skills/architect/**`
- Shared: `changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1737: The four guides were read and their launcher test runs as a job. Commit fe7e815099fda929a4f4eb4df64aee12a354cc2a is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
