---
id: T-1428
issue: 819
title: "design: the browser suite reuses unchanged passes and runs the rest side by side"
type: chore           # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
The browser suite of a release runs only what can have changed, two or three checks at a time.

## Intent
- Do: a fingerprint per check in place of one for the whole tree; reuse of a pass with the same fingerprint; an option for several checks at once.
- Non-goals: removing checks; running the suite in GitHub CI.
- Done when: the criteria below hold.

## Context
The maintainer asked on 2026-12-28 where test time can be saved. At 1.0.94 the 51 checks took 2,974 s, one after another; `wireframe-review` took 1,044 s of it. Today `fingerprint` in `scripts/check-design-browser.sh` covers the whole skills tree, so any change makes every earlier pass stale. Reuse makes a release check less strict, so the maintainer decides before it is used for a release.

## Acceptance criteria
- [ ] 1. A check runs again when its skill, a file of another skill that it reads, the check itself, Node, Playwright or the browser changed. One case for each, red without its part.
- [ ] 2. When it cannot be shown what a check reads, the check runs.
- [ ] 3. The summary says for each reused pass from which commit it comes. A release shows how many ran and how many were reused.
- [ ] 4. One option runs everything again, whatever was stored. The release steps say when to use it, proposed as every fifth release.
- [ ] 5. With two and with three checks at once, three whole runs each give the same results as one after another, with the times and the load in the report. Checks that disturb each other are named and run alone.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/check-design-browser.sh`, `scripts/test-design-browser.sh`, `docs/references/release.md`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Answers
- answer: 2026-12-29, asked "May a release reuse browser checks that already passed, when nothing they read has changed (T-1428)? Today all 51 run every time, about 50 minutes.", said "Yes, full run every fifth (Recommended)"
