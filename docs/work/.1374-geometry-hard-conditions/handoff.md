---
id: T-1374
issue: 754
title: "design: ui-geometry tries a page under difficult conditions"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1374-t1374
worktree: ../nonoun-work.wt/T-1374-t1374
---

## Goal
Ui-geometry tries a page under difficult conditions.

## Intent
- Do: one command that opens given pages under named conditions and prints the smallest case that fails.
- Non-goals: repairing the page; measuring colours; a login.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #741. Wanted first by 7 of 9 projects. One tried text at 200 % for the first time to answer us, and 9 of 34 pages scrolled sideways. Another test had set the wrong width without noticing. `scripts/observe.mjs` and `scripts/collect.js` already read lengths from a page.

## Acceptance criteria
- [ ] 1. Conditions: narrow window, narrow container, text at 200 %, labels twice as long, a low window. The project can turn each off and add its own values.
- [ ] 2. Findings: sideways scrolling, clipped text, overlapping controls, a control outside the window that cannot be reached by scrolling, touch areas that meet. Each names the page, the element, the condition and the smallest failing size, found by narrowing down.
- [ ] 3. Every line prints the width, height and text size that the page really had, read back from the page. When the read value differs from the one asked for, the run fails.
- [ ] 4. It works with an address and nothing else. A page that did not open, or that shows a login, is reported and never counted as fine.
- [ ] 5. Exceptions name one element and one condition, with a reason, and stay in the output.
- [ ] 6. Offline fixture pages with one planted fault each and one page without a fault. Each finding is red alone when its rule is removed.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- No new dependency: Playwright comes from the project. New tests must run in `node --test` without a browser, or skip with a printed reason, because the gate runs them everywhere.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-geometry/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-27 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 6267d18f414e
- Changed: see commits
- Commits: b5f2607 T-1374: design: ui-geometry tries a page under difficult conditions; 2044bb4 T-1374: every fault that a read has seen is narrowed down, not only the one at the tried value; 4ca612c T-1374: the browser suite runs the page cases of the hard conditions; 5f4f514 T-1374: ui-geometry reads the start value of every condition, and its page cases run on their own; 8e61dd8 T-1374: ui-geometry tries pages under five difficult conditions and names the smallest size that fails; 1e59571 T-1374: record lane T-1374-t1374
- Check: 1 Conditions: narrow window, narrow container, text at 200 %, labels twice as long, a low window; t...: pass
- Check: 2 Findings: sideways scrolling, clipped text, overlapping controls, a control out of reach, touch a...: pass
- Check: 3 Every line prints the width, height and text size the page really had, read back from the page; a...: pass
- Check: 4 It works with an address and nothing else; a page that did not open or shows a login is reported ...: pass
- Check: 5 Exceptions name one element and one condition, with a reason, and stay in the output: pass
- Check: 6 Offline fixture pages with one planted fault each and one without a fault; each finding is red al...: pass
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: the SKIPS row names a check script that is new in this lane, so no check that ran on main stops running; it is registered in the browser suite, which release.md step 11 runs before every tag. Gate files, approved for this one refusal: the old scripts/check-design.sh refuses only check-conditions-browser.mjs as unlisted, because the script is new; read in gate.log: 128 of 128 jobs ok, design gate 25 checks with 0 failed, no other failing line.: scripts/check-design.sh: the `SKIPS` list gains `ui-geometry/scripts/check-conditions-browser.mjs`, so the design gate lets that check script go unrun; its 15 page cases run only in `scripts/check-design-browser.sh`, which the land gate does not run.
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: the SKIPS row names a check script that is new in this lane, so no check that ran on main stops running; it is registered in the browser suite, which release.md step 11 runs before every tag. Gate files, approved for this one refusal: the old scripts/check-design.sh refuses only check-conditions-browser.mjs as unlisted, because the script is new; read in gate.log: 128 of 128 jobs ok, design gate 25 checks with 0 failed, no other failing line.: gate files: scripts/check-design-browser.sh, scripts/check-design.sh, scripts/test-design-browser.sh: main's own checks refused the change
- Follow-up: decide: plugins/design/skills/ui-geometry/references/conditions.md:37 a... -> notes.md
- Follow-up: note: scripts/check-design.sh:107 the full bash scripts/check-design.sh... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/scripts/check-conditions-browser.... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/scripts/conditions.mjs:161 my own... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes.py the owners list still holds... -> notes.md
- Follow-up: note: docs/work/1374-geometry-hard-conditions/skips.md:10 the Tree holds... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/scripts/conditions.mjs:1 during... -> notes.md
- Follow-up: note: python3 redck.py deviations printed no process deviation; the... -> notes.md
