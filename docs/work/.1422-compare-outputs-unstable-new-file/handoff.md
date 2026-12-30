---
id: T-1422
issue: 813
title: "dev-tools: compare_outputs names a new file that differs between the builds after a move"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
`compare_outputs.py` says of every file that differs between two builds of one state that nothing is proved about it, also when the file is new after the move.

## Repro
1. Store one build before the move, then two builds after it.
2. Let both later builds hold `new.txt`, once with the content 1 and once with 2. Let `sometimes.txt` stand in only one of them.
3. Run `compare`.

## Expected
Both files are named in the section about files that differ between builds, and accepting them as `added` does not hide that.

## Actual
The section says 0. After the two `added` lines are accepted, the command ends with exit 0.

## Context
Found by the second independent check of T-1384, in `differences()`. The version before the repairs did the same. Two smaller points of the same check:
- The AFTER header counts the last build only, while the COUNT line counts all builds after the move.
- "Carry out approved moves" in `SKILL.md` says to store a fresh build, also for a project that builds nothing, and no longer names running the checks of step 3 again.

## Acceptance criteria
- [ ] 1. A new file with other content in each later build is named as differing, and so is one that stands in only some of them. Each has a test that is red without the fix.
- [ ] 2. An accepted `added` line does not turn such a file into a proved one.
- [ ] 3. The two smaller points are repaired.

## Constraints
The failing test lands before or with the fix, never after.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/repo-organization/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Pull request #826, commit d7d48aa44, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
