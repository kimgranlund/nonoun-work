---
id: T-1620
issue: 1245
title: "repository: work records may go to main while a release is checked"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
Tickets can be filed and closed during the hour a release needs.

## Intent
- Do: Give `prepare-release.py` a check that says whether `main` still matches the commit that Codex tested on Linux, apart from work records.
- Non-goals: A weaker rule for code, tests, settings or guides; a change to `fill-release-report.py`; a change to who starts a check.
- Done when: the criteria below hold.

## Context
`docs/references/release.md` says in step 10 that `origin/main` must be the commit that was tested, else start again. So nothing may be filed on `main` between the request to Codex and the start of the check on GitHub, about 45 minutes on 31 December. `fill-release-report.py` already allows changes in ticket records after the Linux commit.

## Acceptance criteria
- [ ] 1. `python3 scripts/prepare-release.py --same-as <commit>` ends with 0 when every change since that commit is a ticket record, and prints both commits.
- [ ] 2. It uses the list of allowed paths that `fill-release-report.py` has, from one place, and allows only the part about work records.
- [ ] 3. Any other path, a changed file mode, a symbolic link and a commit that is no ancestor are refused with the path named. Each has a case that is red without the rule.
- [ ] 4. A record whose text decides a check, such as the lists that a script reads from `docs/work`, is refused. The pull request names what it found.
- [ ] 5. Step 10 of the release guide uses the command.

## Constraints
- Files: `scripts/prepare-release.py`, `scripts/fill-release-report.py`, `scripts/test_prepare_release*.py`, `scripts/test_fill_release*.py`
- Shared: `changelog.d/**`, `docs/references/release.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1620: Read in full and tried on two real commits: it accepts a main with ticket records only and names every other path. The long check of the joined batch is green. Commit 1712c0a6a620599c31dfb61cfb6f0d06b4d6d904 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
