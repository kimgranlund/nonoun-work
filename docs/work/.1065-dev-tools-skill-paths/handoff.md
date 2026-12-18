---
id: T-1065
issue: 216
title: "dev-tools skills run scripts from the plugin and use the platform temp dir"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1065-t1065
worktree: ../nonoun-work.worktrees/T-1065-t1065
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Make the `dev-tools` skills run their own scripts from the plugin and use the platform temp folder. Context review findings `dev-tools` C1 and C2 (`docs/reports/2026-12-17-context-review.md`, Findings table, [V]).

## Context
- `plugins/dev-tools/skills/port-zombie-sweep/SKILL.md:25` to `:28` run `~/.claude/skills/port-zombie-sweep/scripts/sweep.py`; a plugin install has no such path. Use a path relative to the skill folder (`${CLAUDE_SKILL_DIR}/scripts/sweep.py` where the host sets it, or "from this skill's folder").
- `plugins/dev-tools/skills/skill-report-card/SKILL.md:13`, `:19`, `:42`, `:60` write to `/private/tmp/...`, and its tests (`scripts/test_*.py`) pass `dir='/private/tmp'` to `tempfile`, so they fail off macOS. Use the platform temp dir (`tempfile` default, `mktemp -d`). `scripts/scan.py:18` lists `/private/tmp` among the places it scans: keep it, and add `tempfile.gettempdir()` beside it.
- Out of scope: `macos-build-and-verify` (a separate maintainer decision), `references/handoff.md` (a dated log), `updates-log/`.
- Files: `port-zombie-sweep/SKILL.md`, `skill-report-card/SKILL.md`, `skill-report-card/scripts/test_*.py`, `skill-report-card/scripts/scan.py`.
- outcome metric: executable `~/.claude/skills` and `/private/tmp` lines in dev-tools skill instructions and tests, before: 13.

## Acceptance criteria
- `grep -rnE "~/\.claude/skills|dir='/private/tmp'" plugins/dev-tools/skills/port-zombie-sweep plugins/dev-tools/skills/skill-report-card/SKILL.md plugins/dev-tools/skills/skill-report-card/scripts` prints nothing.
- `python3 plugins/dev-tools/skills/port-zombie-sweep/scripts/sweep.py --help` exits 0.
- `cd plugins/dev-tools/skills/skill-report-card && python3 -m unittest discover -s scripts -p 'test_*.py'` exits 0.
- `python3 scripts/check-packaging.py` prints `PASS`.

## Outcome

2026-12-17 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: dc4b6d45b5a7
- Changed: see commits
- Commits: 19d92c8 T-1065: dev-tools skills run scripts from the skill folder, platform temp dirs; 7253a19 T-1065: record lane T-1065-t1065
- Check: 1 grep for `~/.claude/skills|dir='/private/tmp'` prints nothing: pass
- Check: 2 `sweep.py --help` exits 0: pass
- Check: 3 skill-report-card unittest discover exits 0: pass
- Check: 4 `python3 scripts/check-packaging.py` prints PASS: pass
- Follow-up: note: plugins/dev-tools/skills/skill-report-card/scripts/scan.py:18 keeps... -> notes.md
