---
id: T-1010
issue: 126
title: "dev-tools ships the claude-code-projects skill"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-13
claimed_by: nonoun-author 2026-12-13
branch: lane/T-1010-t1010
worktree: ../nonoun-work.worktrees/T-1010-t1010
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`dev-tools` ships the `claude-code-projects` skill (prepare a repo for Claude Code cloud sessions and hand work between local and cloud), reviewed and adapted so it reads right as a plugin skill.

## Context
- Source: `/Volumes/kimba/.claude/skills/claude-code-projects` (SKILL.md, `references/` 4 files, `templates/` 6 files plus a `__pycache__`). The source volume is read-only: copy from it, never write to it.
- Maintainer decision 2026-12-14: it ships in `dev-tools`, not `context`; `context:context-system` stays the owner of entry-file structure and is linked by name.
- `plugins/dev-tools/AGENTS.md`: add a Source table row; links to another plugin's skill go by name; no `__pycache__` or `.DS_Store`; SKILL.md under the `scripts/check-packaging.py` size limit.
- SKILL.md says "This skill lives in `~/.claude`, so cloud sessions cannot see it." As a plugin skill that line must say what is true for a plugin: a cloud session sees it only when the plugin is available there; the in-session rules still go into the repo's entry file.

## Acceptance criteria
- `plugins/dev-tools/skills/claude-code-projects/` holds SKILL.md, `references/` and `templates/` from the source with no `__pycache__`, and `plugins/dev-tools/AGENTS.md` has its Source row.
- `templates/test_cloud_setup.py` still runs (`python3 -I plugins/dev-tools/skills/claude-code-projects/templates/test_cloud_setup.py` or its documented invocation) or the report says why it is a template that cannot run here.
- No line of the skill names a `~/.claude` home for itself, a personal path, or a name or email; `grep -rnE '/Users/[a-z]|kimba|kimgranlund' plugins/dev-tools/skills/claude-code-projects` prints only lines that are generic examples inside a check.
- `python3 scripts/check-packaging.py` passes, both marketplace files agree, and `git diff --check` is clean.
