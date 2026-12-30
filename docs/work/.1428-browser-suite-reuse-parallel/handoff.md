---
id: T-1428
issue: 819
title: "design: the browser suite reuses unchanged passes"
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
The browser suite of a release runs only what can have changed.

## Intent
- Do: a fingerprint per check in place of one for the whole tree; reuse of a pass with the same fingerprint.
- Non-goals: removing checks; running the suite in GitHub CI; several checks at once, which has its own ticket.
- Done when: the criteria below hold.

## Context
The maintainer asked on 2026-12-28 where test time can be saved. At 1.0.94 the 51 checks took 2,974 s, one after another; `wireframe-review` took 1,044 s of it. Today `fingerprint` in `scripts/check-design-browser.sh` covers the whole skills tree, so any change makes every earlier pass stale. Reuse makes a release check less strict, so the maintainer decided on it: yes, with a full run at every fifth release (see Answers). #857 adds one check to the same two scripts. Do not wait for it: nonoun-author joins the two. A cloud session has no real browser for this. Build it against the stub test. nonoun-author makes the real runs on a Mac.

## Acceptance criteria
- [ ] 1. A check runs again when its skill, a file of another skill that it reads, the check itself, Node, Playwright or the browser changed. One case for each, red without its part.
- [ ] 2. When it cannot be shown what a check reads, the check runs.
- [ ] 3. The summary says for each reused pass from which commit it comes. A release shows how many ran and how many were reused.
- [ ] 4. One option runs everything again, whatever was stored. The release steps say when to use it, proposed as every fifth release.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/check-design-browser.sh`, `scripts/test-design-browser.sh`, `docs/references/release.md`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Answers
- answer: 2026-12-29, asked "May a release reuse browser checks that already passed, when nothing they read has changed (T-1428)? Today all 51 run every time, about 50 minutes.", said "Yes, full run every fifth (Recommended)"

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #913, checked by nonoun-author at dcce218eb, merged with 2895aeddf. Read in full. I compared the list of peer skills with every script of the design plugin, and it is complete. With real browsers three passes that took 460 s were carried over with their commit, and nothing else was.) · verifier: none · base: none
- Changed: see commits
- Commits: none
