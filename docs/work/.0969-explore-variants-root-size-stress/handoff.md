---
id: T-0969
title: "explore-variants: a base-size stress drives the system root, and text size is measured"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0969-t0969
worktree: ../nonoun-work.worktrees/T-0969-t0969
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Issue #114: a root-size stress control set `font-size` on a wrapper, but the system under test sizes text from the root (`--text-base` is `1rem + ...`). Lengths followed the wrapper, text did not, and the measurement line never checked text size, so the page reported "correct" while showing wrong text.

## Intent
- Do:
  1. `references/ui.md`: when the stress is the system's base size, drive it through the system's own mechanism (the root font size, or the token the system documents), never a wrapper, unless the system says a wrapper is its scope.
  2. `references/ui.md` (and SKILL.md if it states the measurement rule): measure every dimension the question is about; with a size stress, measure the text size as well as the box, and flag a mismatch.
  3. If a fluid scale would shift the result, the page turns it off and says so.
  4. If the template or `feedback.js` provides the size stress or the measurement line, change it to match, with a check case that fails on a wrapper-driven size whose text does not follow.
- Non-goals: no changelog; no version bump.
- Done when: the criteria pass.

## Context
- Source: GitHub issue #114 (https://github.com/kimgranlund/nonoun-work/issues/114), filed by the maintainer. Read it with `gh issue view 114`; its text is the request, quoted in Goal above.
- Skill files: `plugins/design/skills/explore-variants/` (SKILL.md, `references/ui.md`, `assets/template.html`, `assets/feedback.js`, `scripts/check.mjs`, `scripts/check.page.html`). Plugin rules and checks: `plugins/design/AGENTS.md`.
- Browser check: Playwright is already installed at `/private/tmp/claude-501/s/979436078817/scratchpad/pw`; run `node scripts/check.mjs /private/tmp/claude-501/s/979436078817/scratchpad/pw` inside `plugins/design/skills/explore-variants` (Chromium and WebKit).
- Other explore-variants tickets run in parallel (T-0967 to T-0970). Keep edits to the lines this issue needs; add a new check as its own case in `check.mjs` and its own block in `check.page.html`, not by rewriting shared ones.
- Do not edit `plugins/design/AGENTS.md`'s "differs from source" text: the conductor records every explore-variants change there after the wave lands. Say in the report what that line should gain.
- Related closed tickets: T-0951 (Compare fix, issue #110), T-0952 (group control re-read). Read their Outcome before changing the code they touched.

## Acceptance criteria
- `references/ui.md` states the root-mechanism rule, the text-size measurement and the fluid-scale rule (quote the lines in the report).
- If item 4 applied: the new check fails on the wrapper-driven fixture and passes on the root-driven one (show both runs); otherwise the report says why no shipped code drives the stress.
- `node scripts/check.mjs /private/tmp/claude-501/s/979436078817/scratchpad/pw` inside `plugins/design/skills/explore-variants` passes in Chromium and WebKit.
- `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean.

## Constraints
- No em dashes.

## Outcome

2026-12-10 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 46bea30b6395
- Changed: see commits
- Commits: 2d90c87 T-0969: explore-variants UI recipe drives a base-size stress through the root and measures text size (#114); 81c563d T-0969: record lane T-0969-t0969
- Check: 1 references/ui.md states the root-mechanism rule, the text-size measurement and the fluid-scale rule: pass
- Check: 2 Item 4 either checked with a failing/passing fixture, or the report says why no shipped code driv...: pass
- Check: 3 `node scripts/check.mjs <pw>` passes in Chromium and WebKit: pass
- Check: 4 `python3 scripts/check-packaging.py` exits 0 and `git diff --check` is clean: pass
- Follow-up: note: plugins/design/AGENTS.md "differs from source" should gain that... -> notes.md
- Follow-up: note: criterion #3's check cannot go red from this change, since only a... -> notes.md
