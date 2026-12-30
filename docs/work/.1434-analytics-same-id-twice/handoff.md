---
id: T-1434
issue: 864
title: "dev-tools: google-analytics reports two tags with the same ID"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
---

## Goal
The audit of `google-analytics` says so when a page loads the same ID twice.

## Intent
- Do: a finding for one measurement ID that two tags load, with both places.
- Non-goals: reading an account; deciding which tag to remove; a change to the consent test.
- Done when: the criteria below hold.

## Context
Two tags with the same ID can count each visit twice. The audit lists both under Tags and gives no FOUND line, so a reader has to notice it alone. The check of `T-1358` found this, and the release report of 1.0.96 names it as a limit. The findings start at `const findings = []` in `scripts/audit.mjs`, and only when a plan is given.

## Acceptance criteria
- [ ] 1. Two loads of the same ID that run on one page give one FOUND line with the ID and both places, with a plan and without one. Two complete HTML pages with the usual tag each give none. Where the audit cannot tell whether two files run together, the line says so.
- [ ] 2. No such line for: one tag, two different IDs, one tag that configures two IDs, and an ID that only appears in a text or a comment. One case for each.
- [ ] 3. A loader and its own `config` call for the same ID are one tag, not two.
- [ ] 4. Each new rule has a case that is red without it.
- [ ] 5. The page that lists what the audit finds names the new line.

## Constraints
- No request to Google and no real ID in a test: use made-up ones.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/google-analytics/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Pull request #866, commit 506435c5c, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
