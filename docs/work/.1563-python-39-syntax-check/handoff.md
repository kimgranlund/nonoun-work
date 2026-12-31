---
id: T-1563
issue: 1128
title: "repository: a file that Python 3.9 cannot read is found before the hand over"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Nobody hands over a script that does not start on the Python of a fresh Mac.

## Intent
- Do: Let `scripts/check-handover.py` read every changed Python file as Python 3.9 would.
- Non-goals: Library calls that 3.9 lacks; files that a change does not touch; a new job in `check.sh`; installing anything.
- Done when: the criteria below hold.

## Context
Seen on 2026-12-30 in #1122: `previous[key := value]` in `docs_check.py` is a `SyntaxError` on Python 3.9.6, which macOS brings along as `/usr/bin/python3`, and fine from 3.10 on. All checks in the cloud container passed, because its Python is newer. `ast.parse(..., feature_version=(3, 9))` on a newer Python lets some of these through, so try it with this very line first and say what it does.

## Acceptance criteria
- [ ] 1. With a Python 3.9 on the machine, the command uses it for the reading. Without one it uses the best other way, and the output says which one it was.
- [ ] 2. The line from #1122, a `match` statement and an `except*` in a changed file each give a failure with file and line. The tests plant all three, and a file with none of them passes.
- [ ] 3. If the way without Python 3.9 misses one of the three, the command finds that one by a rule of its own, or says in its output that it cannot see it.
- [ ] 4. A pull request without a changed Python file is as fast as before, and no file is run while it is read.

## Constraints
- Files: `scripts/check-handover.py`, `scripts/test_check_handover.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1563: A file that Python 3.9 cannot read is found before the hand over; read in full and seen with the real 3.9 compiler. Commit f68c12782276012ddcd2c5f64a0442121e81df25 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
