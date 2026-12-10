---
id: T-0970
title: "explore-variants: prototype CSS cannot restyle an as-built specimen"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0970-t0970
worktree: ../nonoun-work.worktrees/T-0970-t0970
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Issue #115: a round-1 helper rule in the system's own layer (`@layer nowind { .icon { width: ... } }`) stayed on the page and beat the system's `size-8` in the next round, so "as built" buttons drew a 20px cell instead of 32px. The page also carried a stale copy of the system's bundle.

## Intent
- Do:
  1. `references/ui.md` (and SKILL.md where it covers rounds): prototype CSS for a variant is scoped to that variant (`[data-variant="x"] ...`, or `:where()` so real classes win); never a bare class selector in the system's own layer.
  2. When a round switches a variant to the real implementation, its helpers are removed, the system's bundle is copied again, and its source and time are recorded under Technical details.
  3. A check for specimens marked as built: each element's computed size must not change when the page's own stylesheet is disabled. Ship it as an in-page check or a `check.mjs` case with a fixture (a leaked bare-class helper must fail; a scoped one must pass); say which and why.
- Non-goals: no changelog; no version bump.
- Done when: the criteria pass.

## Context
- Source: GitHub issue #115 (https://github.com/kimgranlund/nonoun-work/issues/115), filed by the maintainer. Read it with `gh issue view 115`; its text is the request, quoted in Goal above.
- Skill files: `plugins/design/skills/explore-variants/` (SKILL.md, `references/ui.md`, `assets/template.html`, `assets/feedback.js`, `scripts/check.mjs`, `scripts/check.page.html`). Plugin rules and checks: `plugins/design/AGENTS.md`.
- Browser check: Playwright is already installed at `/private/tmp/claude-501/s/979436078817/scratchpad/pw`; run `node scripts/check.mjs /private/tmp/claude-501/s/979436078817/scratchpad/pw` inside `plugins/design/skills/explore-variants` (Chromium and WebKit).
- Other explore-variants tickets run in parallel (T-0967 to T-0970). Keep edits to the lines this issue needs; add a new check as its own case in `check.mjs` and its own block in `check.page.html`, not by rewriting shared ones.
- Do not edit `plugins/design/AGENTS.md`'s "differs from source" text: the conductor records every explore-variants change there after the wave lands. Say in the report what that line should gain.
- Related closed tickets: T-0951 (Compare fix, issue #110), T-0952 (group control re-read). Read their Outcome before changing the code they touched.

## Acceptance criteria
- The recipe lines for items 1 and 2 exist (quote them in the report).
- The new check fails on a fixture with a bare-class helper in the system layer and passes with the helper scoped (show both runs).
- `node scripts/check.mjs /private/tmp/claude-501/s/979436078817/scratchpad/pw` inside `plugins/design/skills/explore-variants` passes in Chromium and WebKit.
- `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean.

## Constraints
- No em dashes.

## Outcome

2026-12-10 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: fa9979ba94ba
- Changed: see commits
- Commits: 807439c T-0970: explore-variants prototype CSS is scoped to its variant, and an in-page check flags an as-built specimen the page restyles (#115)
- Check: 1 Recipe lines for items 1 and 2 exist: pass
- Check: 2 The new check fails on a bare-class helper fixture and passes with it scoped: pass
- Check: 3 `node scripts/check.mjs /private/tmp/claude-501/s/979436078817/scratchpad/pw` in `plugins/design/...: pass
- Check: 4 `python3 scripts/check-packaging.py` exits 0 and `git diff --check` is clean: pass
- Follow-up: note: plugins/design/AGENTS.md "differs from source" should gain the... -> notes.md
- Follow-up: note: redck deviations printed no process deviation: lines; no red... -> notes.md
