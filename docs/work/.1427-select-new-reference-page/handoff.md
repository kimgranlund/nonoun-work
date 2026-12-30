---
id: T-1427
issue: 818
title: "sdlc: a new reference page starts only the checks that read it"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
A new page in `plugins/sdlc/references/` starts the checks that can read it, not every check.

## Intent
- Do: a rule in `check_select.py` for a new or changed page there, with the proof of which jobs read or list that folder.
- Non-goals: fewer checks at a release; a rule for paths nobody looked at.
- Done when: the criteria below hold.

## Context
The maintainer asked on 2026-12-28 where test time can be saved. `T-1389` added one page to the references, and `check.sh --changed` picked all 152 jobs: 2,366 s on a busy machine. "Any other plugins/sdlc/ path: every job" in `check_select.py` is the rule that did it.

## Acceptance criteria
- [ ] 1. The report names each job that reads or lists the folder, found by a trace of the jobs, not by reading the code only.
- [ ] 2. The files of `T-1389` pick those jobs and the jobs of `messages.py`, and clearly fewer than all.
- [ ] 3. A path that no rule knows still picks every job. A test holds it and is red without the rule.
- [ ] 4. A fault planted in a page is found by the picked jobs whenever the full run finds it. At least three kinds of fault are tried.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/check_select.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Pull request #831, commit 0010c7f17, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
