---
id: T-1066
issue: 217
title: "check-packaging fails on a skill that runs a script from ~/.claude/skills"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1066-t1066
worktree: ../nonoun-work.worktrees/T-1066-t1066
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Make the packaging check fail when a shipped skill tells the model to run a script through a personal `~/.claude/skills/<name>/` path, the defect context review finding C1 found in three skills (`docs/reports/2026-12-17-context-review.md`).

## Context
- Depends on T-1064 and T-1065, which remove the existing cases; land after both.
- `scripts/check-packaging.py` already checks skill sizes, routes and descriptions; add one rule there. Match only `SKILL.md` and `references/**/*.md` of each plugin, and only a path into `~/.claude/skills/` followed by `scripts/`. Prose that explains personal skills (for example `dev-tools/skills/claude-code-projects`) does not match because it names no script under the path.
- Files: `scripts/check-packaging.py` and its selftest or fixture if it has one.
- outcome metric: the new rule's findings on main, before: 3 skills (unchecked).

## Acceptance criteria
- `python3 scripts/check-packaging.py` prints `PASS` on the tree.
- Negative control: a copy of the tree under a scratch folder with `node ~/.claude/skills/ui-materials/scripts/check.mjs` appended to `plugins/design/skills/ui-materials/SKILL.md` makes `python3 scripts/check-packaging.py` (run from that copy) exit non-zero and name the file and line.
- `grep -c 'claude/skills' plugins/dev-tools/skills/claude-code-projects/SKILL.md` is at least 1 and the check still passes, so explanatory prose is not flagged.

## Outcome

2026-12-17 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 49b3692e132f
- Changed: see commits
- Commits: 1202d0d T-1066: check-packaging fails on a skill that runs a script from ~/.claude/skills; 05a23f8 T-1066: record lane T-1066-t1066
- Check: 1 `python3 scripts/check-packaging.py` prints PASS on the tree: pass
- Check: 2 Negative control with the appended `node ~/.claude/skills/ui-materials/scripts/check.mjs` line ex...: pass
- Check: 3 explanatory prose not flagged: pass
