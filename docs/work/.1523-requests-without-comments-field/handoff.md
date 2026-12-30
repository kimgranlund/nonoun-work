---
id: T-1523
issue: 1034
title: "dev-tools: a saved request without its comments is not called unanswered"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Nobody answers twice, or closes a request, because an export was incomplete.

## Intent
- Do: tell missing comments from an empty list, in both skills.
- Non-goals: fetching comments, a change of the live path or the form.
- Done when: the criteria below hold.

## Context
Found by codex and replayed by nonoun-author on a Mac on 2026-12-30: with a saved file that lacks `comments`, `find_requests.py` prints `your answer: none yet` and `input_request.py collect` prints `nobody answered`. Both exit 0.

## Acceptance criteria
- [ ] 1. `find-input-requests`: missing or empty (`null`) comments are named as not known, without a count and without `none yet`. The other requests are still listed.
- [ ] 2. `input-request`: missing, `null` or anything but a list ends with exit 2, names the field and gives no verdict.
- [ ] 3. An empty list still means that nobody answered, and a real answer still counts, in both.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/find-input-requests/scripts/**`, `plugins/dev-tools/skills/input-request/scripts/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1523: A saved request without its comments is no longer called unanswered. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit c3994fe09869b688d983cbb644ae1097852a65eb is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
