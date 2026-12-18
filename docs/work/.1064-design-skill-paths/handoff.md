---
id: T-1064
issue: 215
title: "design skills run scripts from the plugin, not a personal copy"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1064-t1064
worktree: ../nonoun-work.worktrees/T-1064-t1064
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Make the `design` skills run their own scripts from the plugin, not from a personal `~/.claude/skills` copy, and pick a temp folder that exists on every platform. Context review findings `design` C1 and C2 (`docs/reports/2026-12-17-context-review.md`, Findings table, [V]).

## Context
- `plugins/design/skills/ui-materials/SKILL.md:203` and `:204` run `node ~/.claude/skills/ui-materials/scripts/check.mjs` and `request.mjs`. Anyone who installed the plugin and has no personal copy gets "file not found".
- Use a path relative to the skill folder (`${CLAUDE_SKILL_DIR}/scripts/...` where the host sets it, or say "from this skill's folder"); keep one form across the edited lines.
- `plugins/design/skills/wireframe-review/references/workflows/reference-sheets.md:7`, `:181` and `workflows/build.md:81` name `/private/tmp`, which is macOS only: say "a fresh temp folder (`mktemp -d`)" instead.
- Out of scope: dated reports, evidence JSON and `docs/decisions.md`, which record past runs; `ui-frameworks/scripts/siblings.mjs`, whose `~/.claude/skills` lookup is one fallback among several.
- Files: the three files above.
- outcome metric: executable `~/.claude/skills` and `/private/tmp` lines in design skill instructions, before: 5.

## Acceptance criteria
- `grep -rnE '~/\.claude/skills|/private/tmp' plugins/design/skills/ui-materials/SKILL.md plugins/design/skills/wireframe-review/references/workflows` prints nothing.
- `node plugins/design/skills/ui-materials/scripts/check.mjs` run from the repository root exits 0, so the path the skill now names works.
- `python3 scripts/check-packaging.py` prints `PASS`.

## Outcome

2026-12-17 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: af035312472c
- Changed: see commits
- Commits: 0e1df89 T-1064: design skills run scripts from the skill folder, temp dirs from mktemp; 40f51f5 T-1064: record lane T-1064-t1064
- Check: 1 grep for `~/.claude/skills|/private/tmp` in ui-materials/SKILL.md and wireframe-review/references...: pass
- Check: 2 `node plugins/design/skills/ui-materials/scripts/check.mjs` from repo root exits 0: pass
- Check: 3 `python3 scripts/check-packaging.py` prints PASS: pass
- Follow-up: note: plugins/design/skills/ui-materials/SKILL.md:202 says "Run from this... -> notes.md
