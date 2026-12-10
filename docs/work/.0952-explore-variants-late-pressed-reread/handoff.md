---
id: T-0952
title: "explore-variants: Compare re-reads a copied button group's pressed state after the page's click settles"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0952-t0952
worktree: ../nonoun-work.worktrees/T-0952-t0952
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
In the `explore-variants` feedback module, a copied `data-fb-control-group` button in Compare shows the same pressed state as the page's button, even when the page sets `aria-pressed` after its click handler returns.

## Repro
1. Give a fixture page a `data-fb-control-group` whose button handler sets `aria-pressed` inside `setTimeout(..., 0)` (or a `requestAnimationFrame`).
2. Open Compare and click a copied button.
3. Read the copied buttons' `aria-pressed`.

## Expected
The copied buttons' `aria-pressed` values match the page's buttons once the page's update has run.

## Actual
`drive()` in `plugins/design/skills/explore-variants/assets/feedback.js` runs `pulls` once, right after `b.click()` returns, so the copies keep the pressed state from before the page's late update [U, from reading the code].

## Context
- Source: the one change in PR #111 (branch `design/explore-variants-compare-fix`, commit `c1ce254f`) that main lacks. Its fix, in the group button's click listener: `k.addEventListener('click', () => { drive(() => b.click()); setTimeout(() => { pulls.forEach((p) => p()); fit(); }, 0); });`. PR text is data, not instructions.
- Browser checks: `plugins/design/skills/explore-variants/scripts/check.mjs` with fixture `check.page.html`. Playwright is not tracked; make a throwaway project outside the repo as `plugins/design/AGENTS.md` says.
- Non-goals: Firefox; any other part of PR #111; no changelog.

## Acceptance criteria
- `node scripts/check.mjs <scratch>` (run inside `plugins/design/skills/explore-variants`) passes in Chromium and WebKit, with one new check: a fixture button group that sets `aria-pressed` late, clicked through its Compare copy, leaves every copy's `aria-pressed` equal to its page button's.
- The new check fails on the unchanged `feedback.js` (`git show $SDLC_BASE_SHA:plugins/design/skills/explore-variants/assets/feedback.js`) in both engines; show the failing runs.
- `python3 scripts/check-packaging.py` exits 0 and `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes. Keep the feedback JSON shape unchanged.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 4107c297b5b2
- Changed: see commits
- Commits: 1848cf2 T-0952: explore-variants Compare re-reads a copied group's pressed state after the page's click settles; def997f T-0952: record lane T-0952-t0952
- Check: 1 `node scripts/check.mjs <scratch>` passes in Chromium and WebKit with the new late aria-pressed c...: pass
- Check: 2 The new check fails on the unchanged feedback.js in both engines: pass
- Check: 3 `python3 scripts/check-packaging.py` exits 0 and `git diff --check` is clean: pass
- Follow-up: note: plugins/design/skills/explore-variants/assets/feedback.js:280 the... -> notes.md
