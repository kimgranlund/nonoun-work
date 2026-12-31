---
id: T-1574
issue: 1147
title: "design: the checks of ui-docs-site use the Playwright and browser you name, and clean up"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A person who names a Playwright project or a browser gets that one, and a test run leaves nothing behind.

## Intent
- Do: Repair how the scripts of ui-docs-site choose Playwright and the browser, and remove the temporary folder of the test.
- Non-goals: New checks, other browsers, changes to pages or records.
- Done when: the criteria below hold.

## Context
`scripts/lib/browser.mjs` looks in the working folder before `PLAYWRIGHT_FROM`, so an explicit choice loses to whatever is installed there. When `CHROME_PATH` cannot start, it silently uses another browser. `scripts/test.mjs` makes a temporary folder `ui-docs-site-*` and leaves it. The gate `scripts/check-design-browser.sh` works around that and needs no change.

## Acceptance criteria
- [ ] 1. `PLAYWRIGHT_FROM` is tried before the working folder. When it is set and holds no Playwright, the script says so by that name and ends with the not-run exit status 3, without trying another folder.
- [ ] 2. When `CHROME_PATH` is set and does not start, the script says so and ends with status 3 instead of using another browser.
- [ ] 3. Without either variable the order stays as today: installed Chrome, then Chromium of Playwright.
- [ ] 4. The result line of `check-page.mjs` names the browser and its version.
- [ ] 5. `test.mjs` removes its temporary folder after a pass, a failure and a not-run end, also with `--no-browser`. It removes only the folder it made.
- [ ] 6. Each of these has a case in `test.mjs` that fails when the rule is taken out, reported with its output. Cases that need no real browser run with `--no-browser`.

## Constraints
- Files: `plugins/design/skills/ui-docs-site/scripts/lib/browser.mjs`, `plugins/design/skills/ui-docs-site/scripts/check-page.mjs`, `plugins/design/skills/ui-docs-site/scripts/test.mjs`, `plugins/design/skills/ui-docs-site/references/checks.md`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1574: A named Playwright or browser is the only one tried, and nothing is left behind; the full browser run passed on a Mac in 107 seconds, including the deliberate breaks that were not repeated in the cloud. Commit 7680a4189cc15ac1d67cdc9620dde017145882d6 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
