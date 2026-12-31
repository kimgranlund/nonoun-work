---
id: T-1587
issue: 1171
title: "docs: the older open questions in the notes get their answer or a next step"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The list of open follow-ups holds only questions that are really open.

## Intent
- Do: Go through the `- decide:` lines of `docs/work/NOTES.md` above line 2226 that end without a ticket, in the way T-1579 did for the newest 80.
- Non-goals: Repairing what the notes describe, rewriting a note, the lines that T-1579 already read, filing tickets.
- Done when: the criteria below hold.

## Context
T-1579 settled 54 of the newest 80 lines, and 140 follow-ups were still counted as open afterward. Its report `docs/reports/2026-12-30-open-notes-answered.md` is the model. Its last line read was 2226.

## Acceptance criteria
- [ ] 1. The report names the first and the last line it read and how many lines without a ticket it found. If there are more than 120, it reads the newest 120 and says where the next part starts.
- [ ] 2. Each line has one of three results: settled with a ticket and a commit that shows it, still open with who can answer, or cannot tell with what is missing.
- [ ] 3. A settled line gets only ` -> T-NNNN` at its end. A comparison with the base shows that no other byte of the file changed.
- [ ] 4. An acceptance by the maintainer counts only with the maintainer's own words in `docs/work/DECISIONS.md` or in the outcome of a ticket.
- [ ] 5. The report recommends up to three follow-ups that are worth a ticket, each with the fault a user would see, and says for each that no ticket for it exists yet.
- [ ] 6. The number of open follow-ups before and after is given with the command that counts them.

## Constraints
- Files: `docs/work/NOTES.md`, `docs/reports/**`
- Shared: none

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1587: I compared the notes byte for byte: 79 lines changed, and each only gained its ticket. Commit 3ede32b4763e3b65674c20bab982cced92fd47d2 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
