---
id: T-0968
title: "explore-variants: every variant reads the shared stress controls"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0968-t0968
worktree: ../nonoun-work.worktrees/T-0968-t0968
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Issue #113: on a round-2 page the Small/Medium/Large switch (`data-fb-control-group="size"`) redrew the round-1 variants, but the round-2 variants hard-coded the medium size. The skill says a shared control applies "to every variant at once", but nothing checks it.

## Intent
- Do:
  1. Add a rule to SKILL.md step 5 and to "Reading the feedback": every variant added in a later round reads every shared control, or the page says which control it ignores and why.
  2. Add a check that fails on the defect: for each value of a shared control, the drawn markup or the measurements of every variant in the current round must change, and a variant that stays the same is flagged. Put it in `scripts/check.mjs` with a fixture in `scripts/check.page.html` (a variant that ignores the control must fail; one that reads it must pass), or as an in-page check the template ships, whichever the skill's structure supports; say which and why.
- Non-goals: no changelog; no version bump.
- Done when: the criteria pass.

## Context
- Source: GitHub issue #113 (https://github.com/kimgranlund/nonoun-work/issues/113), filed by the maintainer. Read it with `gh issue view 113`; its text is the request, quoted in Goal above.
- Skill files: `plugins/design/skills/explore-variants/` (SKILL.md, `references/ui.md`, `assets/template.html`, `assets/feedback.js`, `scripts/check.mjs`, `scripts/check.page.html`). Plugin rules and checks: `plugins/design/AGENTS.md`.
- Browser check: Playwright is already installed at `/private/tmp/claude-501/s/979436078817/scratchpad/pw`; run `node scripts/check.mjs /private/tmp/claude-501/s/979436078817/scratchpad/pw` inside `plugins/design/skills/explore-variants` (Chromium and WebKit).
- Other explore-variants tickets run in parallel (T-0967 to T-0970). Keep edits to the lines this issue needs; add a new check as its own case in `check.mjs` and its own block in `check.page.html`, not by rewriting shared ones.
- Do not edit `plugins/design/AGENTS.md`'s "differs from source" text: the conductor records every explore-variants change there after the wave lands. Say in the report what that line should gain.
- Related closed tickets: T-0951 (Compare fix, issue #110), T-0952 (group control re-read). Read their Outcome before changing the code they touched.

## Acceptance criteria
- The new check passes on a page where every variant reads the control, and fails on the same page with one variant hard-coding a size (show both runs).
- `node scripts/check.mjs /private/tmp/claude-501/s/979436078817/scratchpad/pw` inside `plugins/design/skills/explore-variants` passes in Chromium and WebKit.
- `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean.

## Constraints
- No em dashes.

## Outcome

2026-12-10 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 6ca84d1cc5fe
- Changed: see commits
- Commits: 4154f50 T-0968: every explore-variants variant reads the shared controls, and check.mjs fails one that does not (#113)
- Check: 1 The new check passes on a page where every variant reads the control, and fails on the same page ...: pass
- Check: 2 `node scripts/check.mjs /private/tmp/claude-501/s/979436078817/scratchpad/pw` inside explore-vari...: pass
- Check: 3 `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean: pass
- Check: 4 Constraint, no em dashes: pass
- Check: 5 Intent 1, rule in SKILL.md step 5 and "Reading the feedback": pass
- Follow-up: note: the new --page mode skips text inputs and a number input without... -> notes.md
- Follow-up: note: the conductor should add to plugins/design/AGENTS.md's... -> notes.md
