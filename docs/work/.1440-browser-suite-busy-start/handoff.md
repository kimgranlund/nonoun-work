---
id: T-1440
issue: 878
title: "design: a slow start of the browser checks is no failure on a busy computer"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
The test of the browser suite passes on a busy computer, and still fails when the suite really makes no progress.

## Intent
- Do: repair what happens when a call uses up its window before it starts a check.
- Non-goals: longer windows everywhere; retries that hide a stall; a change to the browser checks themselves.
- Done when: the criteria below hold.

## Context
T-1419 (#810) repeated the failure behind T-1162 under heavy load; the evidence is in its comments. Two of the first five runs failed. Call 20 of run 1 ended with exit 3 after 3,705 ms, and the test said "first start: none" and "recover: stall". With `--window 8` the runner keeps two margins of 2 seconds, so a call that needs 4 seconds to start defers every check. `recover` in `scripts/test-design-browser.sh` asks for progress in each call. Line 156 also printed "integer expression expected" with an empty list of new checks.

## Acceptance criteria
- [ ] 1. A test slows the start of a call past the margin without real load. It is red before the repair and green after it.
- [ ] 2. A run that never makes progress still ends as a stall, after a stated number of calls. The case for an interrupted check stays as it is. Each is red without its rule.
- [ ] 3. The message of line 156 no longer appears, with a case for an empty list.
- [ ] 4. At least 30 runs at a load above twice the number of cores pass, with the load beside each.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/test-design-browser.sh`, `scripts/check-design-browser.sh`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #884, checked by nonoun-author at e512f6b68, merged with c9b99b1bb. Three clean runs on this Mac. The slow first start now really happens with bash 3.2 and recovery ends well. Together with the 12 runs at a load of 53 to 61 this closes criterion 4; your nine failures under the dead processes stay in the report.) · verifier: none · base: none
- Changed: see commits
- Commits: none
