---
id: T-1624
issue: 1251
title: "repository: the test of the browser check runner takes less time"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
claimed_by: nonoun-author 2026-12-31
branch: lane/T-1624-t1624
worktree: .worktrees/T-1624-t1624
---

## Goal
The design gate gets shorter, because its longest check no longer takes three minutes.

## Intent
- Do: Measure where `scripts/test-design-browser.sh` spends its time, then remove waiting and repeated set-up.
- Non-goals: Fewer cases; a real browser in this test; a change to `check-design-browser.sh` that users of it would notice.
- Done when: the criteria below hold.

## Context
The report of T-1616 measured about 176 seconds for this check on macOS. It uses only stand-ins and no browser. It is the longest single check of the design gate, before `ui-colors` with about 100 seconds. #1243 changes this test in one line, so please start from a main that holds it.

## Acceptance criteria
- [ ] 1. The builder's report shows the time of each group of cases before and after, from three runs each on the same machine.
- [ ] 2. Every case that exists today still runs. The builder's report lists them, or shows the printed names before and after.
- [ ] 3. For each place where cases now share a set-up, one planted fault shows that a case still fails when it should.
- [ ] 4. A fixed wait is replaced only by waiting for an event, never by a shorter wait.
- [ ] 5. It runs with Bash 3.2 and with a current Bash.
- [ ] 6. If less than a quarter of the time can go, stop and report what takes it instead of changing the test.

## Constraints
- Files: `scripts/test-design-browser.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 40bcafb8abaf
- Changed: see commits
- Commits: a58d73c T-1624: bring main in; 5a66afe T-1624: the weaker spots are back and the guide is right; 7f981c6 T-1624: the test of the browser runner takes a quarter less time
- Check: 1 The builder's report shows the time of each group of cases before and after, from three runs each...: pass
- Check: 2 Every case that exists today still runs, and the report lists them or shows the names before and ...: pass
- Check: 3 For each place where cases now share a set-up, one planted fault shows that a case still fails: pass
- Check: 4 A fixed wait is replaced only by waiting for an event, never by a shorter wait: pass
- Check: 5 It runs with Bash 3.2 and with a current Bash: pass
- Check: 6 If less than a quarter of the time can go, stop and report instead of changing the test: pass
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: (1) scripts/test-design-browser.sh, five repeats with --jobs 3: a skipped or doubled check still fails, because the start lines are compared exactly and the stub log as a multiset; the order in which the stubs themselves write is compared nowhere now, accepted. (2) four group calls with --jobs 3: a serial --only call over several skills still runs to its end in the width cases (width 1, five checks) and in the retry of the interrupted call. (3) skips.md records the time budget yes of Kim: "Run the check (Recommended)" on 31 December for the second check, and again "Run the check (Recommended)" on 31 December for the third.: scripts/test-design-browser.sh: the five "<input>: every check runs" cases run with `--jobs 3`; launch order now comes from the runner's `start` lines and the stubs' log is compared as a sorted set, so the stubs' own order over the whole inventory is no longer compared.
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: (1) scripts/test-design-browser.sh, five repeats with --jobs 3: a skipped or doubled check still fails, because the start lines are compared exactly and the stub log as a multiset; the order in which the stubs themselves write is compared nowhere now, accepted. (2) four group calls with --jobs 3: a serial --only call over several skills still runs to its end in the width cases (width 1, five checks) and in the retry of the interrupted call. (3) skips.md records the time budget yes of Kim: "Run the check (Recommended)" on 31 December for the second check, and again "Run the check (Recommended)" on 31 December for the third.: scripts/test-design-browser.sh: the four group calls run with `--jobs 3`, so no case now runs a serial multi-skill `--only` call to the end.
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: (1) scripts/test-design-browser.sh, five repeats with --jobs 3: a skipped or doubled check still fails, because the start lines are compared exactly and the stub log as a multiset; the order in which the stubs themselves write is compared nowhere now, accepted. (2) four group calls with --jobs 3: a serial --only call over several skills still runs to its end in the width cases (width 1, five checks) and in the retry of the interrupted call. (3) skips.md records the time budget yes of Kim: "Run the check (Recommended)" on 31 December for the second check, and again "Run the check (Recommended)" on 31 December for the third.: docs/work/1624-browser-runner-test-takes-less-time/skips.md: the ticket's run time budget no longer stops at 120m (approval by the user recorded in the line).
- Follow-up: note: scripts/test-design-browser.sh:220 the output group's collect... -> notes.md
- Follow-up: note: scripts/test-design-browser.sh:220 the removed-row group's collect... -> notes.md
- Follow-up: note: scripts/test-design-browser.sh:630 the width group's exit "$fails"... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1624-browser-runner-test-takes-less-time/1624-s... -> notes.md
- Follow-up: note: scripts/test-design-browser.sh:220 when the whole script is started... -> notes.md
- Follow-up: note: scripts/check-design.sh still estimates 176 s for this check; it... -> notes.md
- Follow-up: note: scripts/test-design-browser.sh:541 sample of listed rule proofs... -> notes.md
- Follow-up: decide: scripts/test-design-browser.sh:662 the builder reports that "no... -> notes.md
