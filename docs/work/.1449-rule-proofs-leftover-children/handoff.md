---
id: T-1449
issue: 895
title: "sdlc: a rule proof that fails by itself leaves its child programs running"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
No program that a rule proof started is left when that proof has ended.

## Intent
- Do: end the whole process group after every run of the test command, however the run ended.
- Non-goals: a change to the time limits of T-1443; another way to make removals.
- Done when: the criteria below hold.

## Context
`rule_proofs.py` runs the test command once per removed rule. Since T-1443 a run that is stopped for time ends with its process group. A run that ends by itself does not: `test()` waits for the command and returns. When a removed rule makes the test fail before it stops its own helper, that helper goes on. Seen on 29 December with a test that starts a sleeping child and stops it in its last line: five removals left five children. With hundreds of removals and a test that starts servers or browsers, they fill the computer.

## Acceptance criteria
- [ ] 1. After a red run, a green run and a stopped run, no process of the group is left. The same holds for the first run without a removal. A child that ignores SIGTERM is in the cases.
- [ ] 2. The result of each run is unchanged: a green run with a leftover child stays green, a red one stays red.
- [ ] 3. A group that is already gone is no error.
- [ ] 4. An interrupted `rule_proofs.py` (Ctrl-C) leaves no process of its running test.
- [ ] 5. Each rule has a case that goes red without it.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Stop only the group that the script itself started.
- Files: `plugins/sdlc/scripts/rule_proofs.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #900, checked by nonoun-author at 10929f3c9, merged with 8f6bb7cf8. 400 runs on this Mac with children that had ended, still ran or were left behind: no error and no process left.) · verifier: none · base: none
- Changed: see commits
- Commits: none
