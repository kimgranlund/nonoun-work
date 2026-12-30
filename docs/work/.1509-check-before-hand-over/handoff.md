---
id: T-1509
issue: 1015
title: "repository: one command checks a change before the hand over"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A builder finds the usual joining faults in about a minute, before the pull request.

## Intent
- Do: a script `scripts/check-handover.py` that picks the quick checks for the changed files and names each fault with its repair.
- Non-goals: the full check, the design gate, a browser; a new rule for the content of a change.
- Done when: the criteria below hold.

## Context
The batch after 1.0.98 had four faults that quick checks would have shown at once: a guide over its size limit (#998), and in #982 a request key without a row in the guide, two browser helpers that were on no list, and two new files missing in the copies of `ui-frameworks`. They cost two long runs. The quick checks are: `check-packaging.py`, `docs_check.py`, `changelog.py check`, `check_spelling.py`, `peer-copies.mjs --check`, `check-design-browser.sh --list`, and for a change of a design skill its own headless check.

## Acceptance criteria
- [ ] 1. `python3 scripts/check-handover.py [<base>]` runs only the checks that fit the changed files, side by side, and prints one line for each with its time. The base is `origin/main` by default.
- [ ] 2. Each of the four faults above, put back in a scratch copy, is found and named with the command that repairs it. A case holds each.
- [ ] 3. A slow check (over 60 seconds) is named with its command and not run. `--slow` runs it.
- [ ] 4. It writes nothing in the checkout, also when a check would generate files.
- [ ] 5. A missing tool, such as Node, is named as not checked. The end line then says that the result is not complete, and the exit code says so.
- [ ] 6. `docs/references/maintainer-guide.md` names the command as the last step before a hand over.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/check-handover.py`, `scripts/test_check_handover.py`, `plugins/sdlc/scripts/check.sh` (one job), `docs/references/maintainer-guide.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1509: One command now checks a change before the hand over, and it is in use. The joined batch passed all 169 selected checks on the Mac. Commit e827eb8ce9092d4141a2815d793a39fa0e111dd7 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
