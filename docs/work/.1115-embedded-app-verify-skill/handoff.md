---
id: T-1115
issue: 306
title: "dev-tools: embedded-app verification in browser-extension-verify"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: [T-1114]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1115-t1115
worktree: ../nonoun-work.worktrees/T-1115-t1115
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`dev-tools:browser-extension-verify` also covers embedded apps: editor plugins, embedded widgets and webviews checked against the host's real frame relationships and message contract (#296). This is a reference and fixtures inside that skill, not a new skill.

## Context
- Source: issue #296. Read it in full with `gh issue view 296`, and the plan on `gh issue view 306 --comments`; its build and verify steps apply, except that the maintainer decided on 2026-12-19 to fold this into `browser-extension-verify` instead of adding an `embedded-app-verify` skill (dev-tools has about 30 of its 2,000 description characters left).
- Read `plugins/dev-tools/AGENTS.md` before editing. `browser-extension-verify/SKILL.md` is 7,048 characters; add one pointer line and a short section, and put the material in `references/embedded-frames.md`.
- Its description may gain a few words only if the dev-tools total stays under 2,000 (`python3 scripts/context_review.py inventory --out <tmp>`); do not shorten other skills' descriptions.
- Examples and fixtures are synthetic. Name no real product, person or private project. Name other skills, never link across plugins.
- Evidence reporting follows the skill's existing `references/evidence-record.md`.

## Do
- Write `references/embedded-frames.md` with direct-child and nested-frame fixtures under the skill's `examples/`, showing a parent-only receiver that passes the first and misses an authorized reply in the second, and a corrected receiver with an explicit expected sender per fixture.
- Check sender, exact origin, payload shape, correlation id and pending operation; reject a sibling window, lookalike origin, malformed data, mismatched id, replay and a reply after dismissal; consume a valid reply once. Cover resize limits, focus return, shortcut ownership, inherited themes, unavailable capabilities, teardown, and that the installed entry point loads the intended resources.
- Report simulated and native evidence apart, with a short installed-host walkthrough and the fixture-only checks marked.

## Acceptance criteria
- `plugins/dev-tools/skills/browser-extension-verify/references/embedded-frames.md` exists, `SKILL.md` points to it in one line, and the `browser-extension-verify` row in `plugins/dev-tools/AGENTS.md` mentions embedded apps.
- The nested-frame fixture shows the parent-only failure and the corrected receiver accepting exactly one valid reply in both fixtures (the command and Chromium version in the result, or a skip reason without a browser).
- `python3 scripts/context_review.py inventory --out <tmp>` keeps dev-tools under 2,000 description characters, and no new skill directory exists under `plugins/dev-tools/skills/`.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 6e9d1d973913
- Changed: see commits
- Commits: 49bbb24 T-1115: embedded-app frame checks in browser-extension-verify; 4c8512a T-1115: record lane T-1115-t1115
- Check: 1 embedded-frames.md exists, SKILL.md points to it in one line, AGENTS.md row mentions embedded apps: pass
- Check: 2 nested-frame fixture shows the parent-only failure and the corrected receiver accepts exactly one...: pass
- Check: 3 dev-tools stays under 2,000 description characters, no new skill directory: pass
- Check: 4 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: decide: plugins/dev-tools/skills/browser-extension-verify/scripts/verify-fr... -> notes.md
- Follow-up: decide: The native installed-host walkthrough is described in... -> notes.md
- Follow-up: note: maintainer item 2, rerun through gate_lock with... -> notes.md
- Follow-up: note: maintainer item 3, synthetic fixtures name no real product: git... -> notes.md
- Follow-up: note: plan verify 1, run both fixtures in Chromium with command and... -> notes.md
- Follow-up: note: plan verify 2, parent-only control passes direct and loses the... -> notes.md
- Follow-up: note: plan verify 3, corrected receiver accepts exactly one valid reply... -> notes.md
- Follow-up: note: plan verify 4, separate installed-host walkthrough covering entry... -> notes.md
- Follow-up: note: plan verify 5, a skipped run leaves behavior unverified and names... -> notes.md
- Follow-up: note: plan build 3, opaque-origin and sandbox limits documented and... -> notes.md
- Follow-up: note: plan build 1, inventory before and after with the total under... -> notes.md
