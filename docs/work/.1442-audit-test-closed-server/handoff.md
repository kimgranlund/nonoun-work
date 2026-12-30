---
id: T-1442
issue: 880
title: "dev-tools: the test of google-analytics accepts each way a closed server refuses"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
---

## Goal
A closed test server gives one result, whichever way the system reports it.

## Context
Release check 52574913778 for 1.0.96 was red in one of 134 jobs. The test "a public address: its own pages and scripts, and nothing else" expects `fetch failed ECONN...` after its server has closed. On the Linux runner the skill reported `fetch failed UND_ERR_SOCKET`, which says the same: a kept connection was closed by the other side. The skill was right and the test too narrow. It did not repeat on a Mac in 600 tries.

## Acceptance criteria
- [ ] 1. The test accepts both codes and still fails when the skill reports no failure.

## Constraints
- Files: `plugins/dev-tools/skills/google-analytics/tests/audit.test.mjs`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (The test accepts ECONN... and UND_ERR_SOCKET; its 25 tests pass. A clean Linux run is part of the release check of 1.0.97.) · verifier: none · base: none
- Changed: see commits
- Commits: none
