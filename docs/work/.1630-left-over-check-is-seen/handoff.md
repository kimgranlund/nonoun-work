---
id: T-1630
issue: 1265
title: "repository: the browser runner test sees a check that was left running"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A stopped browser suite that leaves a check running makes its test fail.

## Intent
- Do: Let the case "no stub left running after the host kill" find the stand-in checks by their process, not by a path in their command.
- Non-goals: A change to `scripts/check-design-browser.sh`, unless the repaired case shows that it really leaves a check behind; a shorter or longer wait in the test.
- Done when: the criteria below hold.

## Context
The case searches the process list for the folder of the test. The runner starts most checks with a relative path (`node scripts/check-acceptance.mjs`), so that folder is not in their command. Tried on 31 December: with such a stand-in check started just before and still running for 20 s, the case printed `ok - no stub left running after the host kill`. The stand-in writes `begin <id> <process number>` and `end <id> <process number>` to its `events` file, so the numbers are there. T-1624 (#1251) changes the same file: start after it is on main. A real left-over was found the same day: a web server for the inspector group (`python3 -m http.server`, started by `scripts/check-design-browser.sh`) from a run of this test at 13:04 still ran two and a half hours later, without a parent and with its folder gone. Which run left it, and how that run ended, is not known.

## Acceptance criteria
- [ ] 1. With one stand-in check left running on purpose the case fails and names it. Without one it passes. The pull request shows both.
- [ ] 2. The same holds for a check that ignores TERM, and for a process that a check started itself.
- [ ] 3. A process number that the system gave to another program does not count as a left-over check.
- [ ] 4. The other cases that look for a left-over process or server in this file are tried the same way, and the pull request says for each whether it saw the planted one.
- [ ] 5. The test itself is ended with INT, with TERM and by a stop of its shell while the inspector server runs. The pull request says for each whether the server and the stand-in checks are gone within 10 seconds. Where one stays, the test stops it when it ends, or the pull request says why that cannot be done.
- [ ] 6. The other cases of the file keep their names, and all pass.

## Constraints
- Files: `scripts/test-design-browser.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1630: Tried on the Mac: a clean run with 141 cases, and no process left after INT, TERM and KILL to the test shell. Commit f73f533710df286ab1990225f99d9a91f561e283 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
