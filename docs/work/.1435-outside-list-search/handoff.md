---
id: T-1435
issue: 865
title: "design: the search for raw values skips id selectors and finds viewport units"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
---

## Goal
The search for raw values in a parts file finds the usual units and leaves id selectors alone.

## Intent
- Do: repair the command in `references/outside-list.md` and the sentence above it.
- Non-goals: a CSS parser; a new script; colours written as a word, which the page already names as a limit.
- Done when: the criteria below hold.

## Context
The page gives one `grep` for lines that skip a layer and promises "nothing if there is none". The check of `T-1373` found two cases against it: `#feedback { display: none; }` is printed, because `#fee` looks like a colour, and `50vh` is not printed.

## Acceptance criteria
- [ ] 1. The command prints a line for a raw colour in 3, 4, 6 and 8 digits, and for lengths in `px`, `rem`, `em`, `vh`, `vw`, `dvh`, `ch` and `%`.
- [ ] 2. It prints nothing for id selectors such as `#feedback`, `#add`, `#facade` and `a#bad:hover`, for `url(#fade)`, and for lines that only use `var(--...)`.
- [ ] 3. It gives the same output with the `grep` of macOS and with GNU `grep`. A test runs the command as the page prints it, on a file with every case above.
- [ ] 4. The sentence above it promises no more than the command does, and names what it still misses.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-design-system/references/outside-list.md`, `plugins/design/skills/ui-design-system/tests/**`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Pull request #867, commit 55c35ee92, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
