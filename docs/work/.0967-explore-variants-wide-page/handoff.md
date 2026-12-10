---
id: T-0967
title: "explore-variants: the template page is wide enough for specimens"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0967-t0967
worktree: ../nonoun-work.worktrees/T-0967-t0967
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Issue #116: `assets/template.html` sets `.page { max-width: 780px }`, a reading width, but the page is mostly specimens. At 780px the specimen grid fits three columns at most, wide specimens wrap and the comparison table scrolls sideways.

## Intent
- Do:
  1. `.page` becomes wide, about `max-width: min(1280px, 100%)`, keeping the side gutters.
  2. Prose keeps a reading measure on its own: `p` already has `max-width: 66ch`; give `.lede` and the facts lists the same.
  3. A `.stage` takes the full page width.
  4. If SKILL.md or a recipe states the page width, update that line.
- Non-goals: no change to `feedback.js`; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- Source: GitHub issue #116 (https://github.com/kimgranlund/nonoun-work/issues/116), filed by the maintainer. Read it with `gh issue view 116`; its text is the request, quoted in Goal above.
- Skill files: `plugins/design/skills/explore-variants/` (SKILL.md, `references/ui.md`, `assets/template.html`, `assets/feedback.js`, `scripts/check.mjs`, `scripts/check.page.html`). Plugin rules and checks: `plugins/design/AGENTS.md`.
- Browser check: Playwright is already installed at `/private/tmp/claude-501/s/979436078817/scratchpad/pw`; run `node scripts/check.mjs /private/tmp/claude-501/s/979436078817/scratchpad/pw` inside `plugins/design/skills/explore-variants` (Chromium and WebKit).
- Other explore-variants tickets run in parallel (T-0967 to T-0970). Keep edits to the lines this issue needs; add a new check as its own case in `check.mjs` and its own block in `check.page.html`, not by rewriting shared ones.
- Do not edit `plugins/design/AGENTS.md`'s "differs from source" text: the conductor records every explore-variants change there after the wave lands. Say in the report what that line should gain.
- Related closed tickets: T-0951 (Compare fix, issue #110), T-0952 (group control re-read). Read their Outcome before changing the code they touched.

## Acceptance criteria
- `grep -n 'max-width' plugins/design/skills/explore-variants/assets/template.html` shows the wide `.page` rule and a reading measure on `p`, `.lede` and the facts lists.
- `node scripts/check.mjs /private/tmp/claude-501/s/979436078817/scratchpad/pw` inside `plugins/design/skills/explore-variants` passes in Chromium and WebKit.
- `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean.

## Constraints
- No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: b93bd5c5ee80
- Changed: see commits
- Commits: 80ead49 T-0967: explore-variants template page is wide for specimens, prose at 66ch; stress slider reaches the new width (#116); 6cd0a86 T-0967: record lane T-0967-t0967
- Check: 1 grep max-width shows wide `.page` and reading measure on p, .lede, facts: pass
- Check: 2 check.mjs passes in Chromium and WebKit: pass
- Check: 3 check-packaging exits 0, git diff --check clean: pass
- Follow-up: note: no SKILL.md or reference line states 780px grep for 780 under... -> notes.md
