---
id: T-1132
issue: 332
title: "code-projects: preserve undeclared layouts and local rules"
type: bug             # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1117, T-1131]  # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1132-t1132
worktree: ../nonoun-work.worktrees/T-1132-t1132
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
Honor the repository's explicit profile and nearer local conventions. Preserve an existing undeclared layout through setup and validation.

## Context
P1 follow-up to #315 and #308. Reproduced at `6dcb1b3` with Python 3. The reference checker in `plugins/code-projects/tests/check_context.py` treats any occurrence of “lean repository profile” as a declaration and falls back to full otherwise. This can demand unapproved files or suppress a real layout failure. Run after #331 because both change the same checker and tests.

## Repro
1. Copy `plugins/code-projects/tests/fixtures/lean-repo` to a temporary directory called `$root`.
2. Replace “lean repository profile” with “existing app” in its root `AGENTS.md`. Leave the routes and existing local conventions intact.
3. Run `python3 -B plugins/code-projects/tests/check_context.py "$root" --setup`.
4. Run `python3 -B plugins/code-projects/tests/check_context.py "$root"`.
5. Set `$root` to a fresh temporary copy of the full fixture, `full-repo`.
6. Append “Do not use the lean repository profile.” to its root `AGENTS.md`.
7. Add a top-level `tools/lint.py` without a folder index.
8. Repeat both commands.

## Expected
The first layout stays intact. The second remains full and reports the missing `tools/INDEX.md`.

## Actual
The undeclared case proposes four files and fails with four missing-file errors. The full case reports `profile lean: nothing to create` and `PASS profile lean: 0 error(s)`.

## Constraints
Read `plugins/code-projects/AGENTS.md` and the profile precedence in `plugins/code-projects/skills/context/SKILL.md`. Keep current fixtures valid. No automatic migration, new required metadata, dependency on Context or changes to inventory ownership.

## Acceptance criteria
- Tests reproduce both failures, cover explicit lean and full, distinguish new projects from existing undeclared ones and exercise a nearer local override and a genuinely ambiguous declaration.
- Setup and validation agree. Ambiguity surfaces an actionable decision without writes. Missing routes still fail. File snapshots prove no migration and the existing fact remains discoverable once.
- `python3 -B -m unittest discover -s plugins/code-projects/tests -v` passes, including the standalone run without Context installed.
- `python3 scripts/check-packaging.py` and `git diff --check` pass. Record the failing control, corrected result and any unverified behavior in the build report.
