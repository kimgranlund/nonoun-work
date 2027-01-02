---
id: T-1764
issue: 1538
title: "sdlc: fourteen places where a guide and its program disagree are repaired"
type: bug             # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
Each command and each name in the SDLC guides works as it stands there.

## Intent
- Do: Repair every row of the table "Other findings" in the report of T-1748 (#1501). Where guide and program disagree, the program and the newer rule win, and the guide changes.
- Non-goals: The landing section (its own ticket); changing a program; a change of a model or effort default.
- Done when: the criteria below hold.

## Context
The report `docs/reports/2027-01-02-sdlc-review-t1748.md` in #1536 names for each row the guide line, the program line and what happened in a trial. Among them: `--worktree` with `--exec` stops with exit 2, roles are offered at levels they do not have, `fanout.py cover` needs `--gate`, and the trace review reads a Summary that a scout does not write. Base on #1528 when it is ready, for the generated profiles. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining. Files that a generator of this repository writes are in scope when your change makes them stale.

## Acceptance criteria
- [ ] 1. For each of the rows the PR names the repaired line and the command that now works as written, or says with a reason why the guide was right.
- [ ] 2. The level of a role that has only one is stated, and a request for another gets a clear answer.
- [ ] 3. A planned outcome in a brief and the Outcome that a close writes can no longer stand under the same heading.
- [ ] 4. Generated profiles are made again, and no model, effort or right changes.

## Constraints
- Files: `plugins/sdlc/skills/**/*.md`, `plugins/sdlc/agents/*.md`, `plugins/sdlc/references/worktrees.md`
- Shared: `changelog.d/**`
