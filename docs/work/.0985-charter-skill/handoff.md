---
id: T-0985
title: "An sdlc skill draws out mission, principles, goals and KPIs and writes them to docs/goals and docs/kpi"
type: idea           # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0985-t0985
worktree: ../nonoun-work.worktrees/T-0985-t0985
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
An sdlc skill draws out a repo's mission, guiding principles, goals and KPIs from the person and writes them as `docs/goals/G-NNN` and `docs/kpi/K-NNN` files that pass `docs_check.py` rules G-1 to G-5.

## Intent
- Do:
  - Decide the name (working name `/sdlc:charter`) and whether it is a new skill or a mode of `grill` or `clarify`.
  - Ask grounded AskUserQuestion rounds, in `grill`'s closed-question style, for mission, principles, goals and the KPI that measures each goal (measure, read command, before value, target).
  - Write the files in the formats `plan-verification` and `fleet-retro` already read; read the existing `docs/goals/` and `docs/kpi/` files first and propose edits to them instead of duplicates.
- Non-goals: no change to how `plan-verification` or `fleet-retro` read goals and KPIs; no new docs home.
- Done when: the criteria pass.
- (gap: new skill or a mode of an existing one; default: a new sibling skill to `grill`)

## Context
- Raised by the maintainer on 2026-12-10, asking whether `grill` extracts intent and higher-order principles. It does not: `grill` settles design forks, `clarify` sharpens one ask, `plan-verification` reads goals and KPIs but assumes they exist, and `onboard` only names the `goals/` and `kpi/` homes.
- Existing files: `docs/goals/001` to `003` and `docs/kpi/001` to `003`, written by hand. Rules: `docs_check.py` G-1 to G-5. Readers: `plugins/sdlc/skills/plan-verification/SKILL.md`, `plugins/sdlc/skills/fleet-retro/SKILL.md`.
- Nearest outside the plugin: `context-system`'s "With the person" interview (one change) and the user-scoped `find-intent` (one ask).

## Acceptance criteria
- A run on a throwaway repo with no `docs/goals/` writes at least one goal and one KPI file, and `python3 plugins/sdlc/scripts/docs_check.py` reports 0 errors there.
- `plan-verification` given the written goal id takes Outcome, Why and Done when from it unchanged.
- `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean.

## Constraints
- No em dashes. Plugin rules: `plugins/sdlc/AGENTS.md`.

## Outcome

2026-12-10 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: a9bf64c57801
- Changed: see commits
- Commits: 393b208 T-0985: charter skill; f19b78f T-0985: record lane T-0985-t0985
- Check: 1 A run on a throwaway repo with no `docs/goals/` writes at least one goal and one KPI file, and `d...: pass
- Check: 2 `plan-verification` given the written goal id takes Outcome, Why and Done when from it unchanged: pass
- Check: 3 `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean: pass
- Follow-up: note: plugins/sdlc/skills/charter/SKILL.md:5 allowed-tools lists only... -> notes.md
- Follow-up: note: Criterion 1 has no live AskUserQuestion run, because a sub-agent... -> notes.md
