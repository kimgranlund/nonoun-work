---
id: T-0994
title: "factory, hybrid and live sessions run the daily report once every 24 hours"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-0993]     # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-11
claimed_by: nonoun-author 2026-12-11
branch: lane/T-0994-t0994
worktree: ../nonoun-work.worktrees/T-0994-t0994
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A `sdlc:factory`, `sdlc:hybrid` or `sdlc:live` session runs `daily_report.py run` once every 24 hours on its own, so each consumer repo reports its sdlc performance and defects to the plugin repository as GitHub issues.

## Intent
- Do:
  - In `plugins/sdlc/agents/factory.md`, `hybrid.md` and `live.md`, add one short rule: at session start, and as a `/loop 24h` the session arms once (re-armed when its 7-day expiry lapses), run `python3 <plugin>/scripts/daily_report.py run`; it skips itself when it ran in the last 24 hours. Report its printed lines in one status line; a posted issue is an external write the maintainer authorized on 2026-12-11 (`docs/work/DECISIONS.md`).
  - Regenerate the Claude and Codex agent definitions (`claude_roles.py generate`, `codex_roles.py generate`) so parity checks pass.
  - Say in `live.md` that a live session records few runs, so its report holds mostly CI and machine findings.
- Non-goals: no change to `daily_report.py`; no headless or cloud scheduler.
- Done when: the criteria pass.

## Context
- Depends on T-0993 (`plugins/sdlc/scripts/daily_report.py`). Plugin rules: `plugins/sdlc/AGENTS.md`; generated agents: `plugins/sdlc/adapters/claude/levels.json`, `plugins/sdlc/scripts/claude_roles.py`, `plugins/sdlc/scripts/codex_roles.py`.

## Acceptance criteria
- `grep -l daily_report.py plugins/sdlc/agents/factory.md plugins/sdlc/agents/hybrid.md plugins/sdlc/agents/live.md` lists all three files.
- `python3 plugins/sdlc/scripts/claude_roles.py generate --check` and `python3 plugins/sdlc/scripts/codex_roles.py generate --check` exit 0.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0; `python3 scripts/check-packaging.py` passes; `git diff --check` is clean.

## Constraints
- No em dashes. No changelog, no version bump. Model and effort values unchanged.

## Outcome

2026-12-11 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 61ce17330a7a
- Changed: see commits
- Commits: 17d4295 T-0994: factory, hybrid and live sessions run daily_report.py daily; a478436 T-0994: record lane T-0994-t0994
- Check: 1 grep -l daily_report.py lists factory.md, hybrid.md, live.md: pass
- Check: 2 claude_roles.py generate --check and codex_roles.py generate --check exit 0: pass
- Check: 3 check.sh --changed, check-packaging.py, git diff --check: pass
