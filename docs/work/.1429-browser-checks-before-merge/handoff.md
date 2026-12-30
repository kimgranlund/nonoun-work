---
id: T-1429
issue: 820
title: "design: a ticket runs the browser checks of its skill before it merges"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
claimed_by: codex 2026-12-29
---

## Goal
A ticket that changes a skill with browser checks runs these checks before it merges.

## Intent
- Do: one command that picks the browser checks for the changed files, and the step in the merge that runs it.
- Non-goals: the whole suite at each merge; browser checks in GitHub CI.
- Done when: the criteria below hold.

## Context
The maintainer asked on 2026-12-28 how the checks run. A merge runs no browser check today; they are started by hand, so a fault can stay hidden until the release. It builds on the choice of checks per skill of the ticket "the browser suite reuses unchanged passes and runs the rest side by side".

T-1428 (#913) gave the suite `--reuse`, and T-1459 (#923) gives it `--jobs`. Build on the branch of #923, which is not on `main` yet. Codex has no real browser: prove the choice of checks with stand-ins, as `scripts/test-design-browser.sh` does. The maintainer session measures criterion 4 on the Mac.

## Acceptance criteria
- [ ] 1. A changed file of a skill picks the browser checks of that skill and of the skills that read it. A change outside the design skills picks none.
- [ ] 2. A broken page stops the merge, with the name of the check. A test holds it.
- [ ] 3. On a computer without Playwright the merge goes on and says clearly that the browser checks did not run.
- [ ] 4. The report gives the added time for three recent tickets.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/check-design-browser.sh`, `scripts/check-design.sh`, `scripts/test-design-browser.sh`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (Criteria 1 to 3: cases in scripts/test-design-browser.sh, green in the design gate of 1.0.99. Criterion 4: added time 226 s (T-1488), 902 s (T-1485), 618 s (T-1500), measured on 2026-12-30) · verifier: none · base: none
- Changed: see commits
- Commits: none
