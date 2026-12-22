---
id: T-1270
issue: 634
title: "sdlc: rerun only the failed test alone, and record it as flaky on the receipt"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1270-t1270
worktree: ../nonoun-work.wt/T-1270-t1270
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
One test that fails because the machine is busy costs a rerun of that test, not of the whole suite, and the failure stays on record.

## Context
Depends on T-1269 (receipts). Maintainer decision 2026-12-21: rerun only the failed test alone; if it passes, record it as flaky and go on. Consumer repositories lost 15 to 20 minutes per flake. A warning from the same day: a test that failed only on a slow machine and passed alone three times was a real bug, a lock that counted its pauses instead of reading the clock. So passing alone is not proof that the code is right. The `dev-tools:flaky-gates` skill explains how to tell contention from regression.

## Acceptance criteria
1. One command takes a red receipt, the failed test's name and the command that runs only that test, runs it once through the queue, and on a pass writes the flake to the receipt: test, first failure text, load at both runs, and the single run's result. The receipt then covers its tree and command as T-1269 defines, and everything that prints it says "passed with 1 flaky test" and names it, never just "passed".
2. A second failure keeps the receipt red. More than two failed tests, a run that was stopped or timed out as a whole, and a tree that differs from the receipt's are refused, each with its reason. A red run of Python's unittest is always refused, whole or stopped early, because its log does not say which; the rule serves pytest, node:test, vitest, jest and Playwright. (Replan, maintainer decision 2026-12-22: four checks each found one more unittest run that stopped early and counted as green.)
3. The change's own tests are not excused: a test in a file the change touches is refused, and the text tells the role to treat a test of code the change touches as a real failure.
4. The same test recorded as flaky twice within 14 days in one repository prints a line that asks for a ticket, with both failure texts. The text says a flake that shows up as a time limit is first read as a possible timing bug in the product.
5. Builder, solo, verifier and factory text say the same rule once, in one home, and link to it.
6. `references/local-first.md` says how a role gets a browser: use the installed Playwright and its cached builds; when an install is needed, set `PLAYWRIGHT_SKIP_BROWSER_GC=1`, because a plain `playwright install` deletes cached builds other projects share (a verifier did that on 2026-12-21).
7. Each new rule has a case that fails when the rule is removed; the report lists the rule, the case and the red run (the rules added after the first two checks are listed in `1270-factory-fix.md` beside it).
8. `python3 plugins/sdlc/scripts/check.py`, `python3 scripts/check-packaging.py` and `git diff --check` pass, and so does the selftest of every script the change touches; generated agent copies are regenerated; the change has a changelog entry (`changelog.d/T-1270.md`) and `python3 plugins/sdlc/scripts/changelog.py check` exits 0. (Replan, 2026-12-21: this asked for an edit of `CHANGELOG.md`, which T-1272 replaced with entry files.)

## Constraints
- Standard library only, Python 3.9. Disposable repositories and state folders only; never the live gate queue.
- Changed role text stays as short as it is now: replace a sentence before adding one.
- Files: `plugins/sdlc/**`, `.codex/**` and other generated copies, `docs/specs/sdlc/**`, `docs/references/sdlc-internals.md`, `changelog.d/**`

## Outcome

2026-12-22 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 73561a43b1b3
- Changed: see commits
- Commits: 900eb4e T-1270: a red unittest run is always repeated whole; 6322492 T-1270: refuse a unittest run that reports more failures than it shows; 5803e27 T-1270: read from the log that a unittest run may have stopped early; b9982d1 T-1270: read the short stop-at-first-failure flags
- Check: 1 one command reruns the failed test and records the flake: pass
- Check: 2 a second failure stays red; over two failures, a stopped or timed-out run, another tree and any r...: pass
- Check: 3 a test in a file the change touches is refused: pass
- Check: 4 the same test flaky twice in 14 days asks for a ticket: pass
- Check: 5 the rule has one home and the four roles link to it: pass
- Check: 6 `local-first.md` says how a role gets a browser: pass
- Check: 7 each new rule has a case that fails without it, listed: pass
- Check: 8 gates, selftests, generated copies and changelog entry: pass
- Follow-up: decide: 1270-factory-fix.md gives the red run of the unittest rule by... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/gate_receipt.py:329 the unittest failure-count... -> notes.md
- Follow-up: note: the pytest, vitest, jest and playwright log formats are checked... -> notes.md
- Follow-up: note: this attempt ran past its 25 minute budget, mostly waiting on the... -> notes.md
