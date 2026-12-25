---
id: T-1326
issue: 699
title: "design: ui-anatomy checks the structure of a rendered page without any setup"
type: feature        # feature | bug | chore | spike | idea
status: done
size: L2
priority: P2
depends: [T-1325]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1326-t1326
worktree: ../nonoun-work.wt/T-1326-t1326
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
One command reports the structural mistakes on a rendered page, in any framework, without a manifest.

## Context
Scope: `docs/planning/design/ui-anatomy.md`, decided on 2026-12-24 from the answers on #696. Read it first. Seven of the ten projects found no general check in their own code.

Known since T-1325 landed (2026-12-24, Chromium 153, Firefox 155, WebKit 26.6): the Tab key of the Playwright WebKit build passes over buttons and radios, so a tab stop that is missing only there is no finding. WebKit 26.6 has no `moveBefore`. An element reference from the page into a shadow tree reads back empty and leaves `aria-controls=""`, while one from the shadow tree out to the page is kept.

## Acceptance criteria
- [ ] 1. A table compares the wanted rules with axe-core (version and date named): covered, partly covered, not covered. The checker adds only what is not or partly covered, and says how to run axe-core for the rest.
- [ ] 2. Rules, where the comparison leaves them open: a half-built pattern (such as `aria-activedescendant` on a text area without `role="combobox"` and `aria-expanded`); an empty or dangling id reference while the popup is open; two elements with the same widget role in one widget; a popup role without a name; a label tied to an element that cannot be labelled; an interactive element inside an interactive role; more than one tab stop in a group that should have one; a group whose focus is lost when its content is drawn again.
- [ ] 3. Every rule has a page that must pass and a broken one that must fail, checked in a real browser. Two passing pages set role, name and relations through ElementInternals and element references, one of them in shadow DOM.
- [ ] 4. A finding names the element, the rule, what is expected and its source. A rule that needs a person's judgment is reported as a question.
- [ ] 5. States are part of a run: the caller names how to open each one, and the report says which states were looked at. A rule or a selector that finds no element is a failure, never a pass.
- [ ] 6. It runs from its own folder with a project's Playwright, and exits 2 without a browser.
- [ ] 7. `scripts/check-design-browser.sh`, which runs before each release, runs the browser proof in Chromium, and its stub test covers it (added 2026-12-24, after the first check).
- [ ] 8. A native name counts as a name: a grid, listbox or dialog named by its own markup, such as a table with a `caption`, gives no finding (added 2026-12-24).

## Constraints
- A text area that has `aria-activedescendant` and `aria-controls` is a question, not a finding: ARIA in HTML allows a `textarea` no role but textbox.
- Files: `plugins/design/skills/ui-anatomy/**`
- Shared: `plugins/design/changelog.d/**`, `plugins/design/AGENTS.md`, `scripts/check-design.sh`, `scripts/check-design-browser.sh`, `scripts/test-design-browser.sh`

## Outcome

2026-12-25 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: d6de710063de
- Changed: see commits
- Commits: 0d67ccf T-1326: design: ui-anatomy checks the structure of a rendered page without any setup; 0fa87ca T-1326: native names count, and the browser proof runs before a release; 61433ae T-1326: the browser proof runs before each release, and a native name counts; 165a561 T-1326: ui-anatomy checks a rendered page for structural mistakes; 64d4716 T-1326: record lane T-1326-t1326
- Check: 1 A table compares the wanted rules with axe-core (version and date named); the checker adds only w...: pass
- Check: 2 Rules for a half-built pattern, an empty or dangling reference while open, a doubled widget role,...: pass
- Check: 3 Every rule has a page that must pass and a broken one that must fail, checked in a real browser; ...: pass
- Check: 4 A finding names the element, the rule, what is expected and its source; a rule that needs judgmen...: pass
- Check: 5 States are part of a run, the report says which were looked at, and a rule or selector that finds...: pass
- Check: 6 It runs from its own folder with a project's Playwright, and exits 2 without a browser: pass
- Check: 7 `scripts/check-design-browser.sh`, which runs before each release, runs the browser proof in Chro...: pass
- Check: 8 A native name counts as a name: a grid, listbox or dialog named by its own markup, such as a tabl...: pass
- Deviation: loosened check approved: Kim Granlund: "build Issues and merge while I sleep. use advisor for review and approvals", 2026-12-25: advisor review: the old check-design.sh and test-design-browser.sh of main cannot know the three new ui-anatomy scripts; the versions in the lane pass, and the land gate runs with them: scripts/check-design.sh: `SKIPS` gains `ui-anatomy/scripts/check-page.mjs` and `ui-anatomy/scripts/check-rules.mjs`, so the audit of check scripts no longer stops on these two; `check-rules.mjs` now runs in `scripts/check-design-browser.sh` before a release, and `check-page.mjs` is the command itself
- Deviation: loosened check approved: Kim Granlund: "build Issues and merge while I sleep. use advisor for review and approvals", 2026-12-25: advisor review: the old check-design.sh and test-design-browser.sh of main cannot know the three new ui-anatomy scripts; the versions in the lane pass, and the land gate runs with them: gate files: scripts/check-design.sh, scripts/test-design-browser.sh: main's own checks refused the change
- Follow-up: note: plugins/design/skills/ui-anatomy/scripts/page-rules.mjs:59 Rule... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1326-ui-anatomy-checker/1326-solo-L2.md:292 the... -> notes.md
- Follow-up: decide: plugins/design/skills/ui-anatomy/scripts/page-rules.mjs:83 <table... -> notes.md
- Follow-up: decide: .sdlc/config:13 gate_files: names no ui-anatomy script grep -n... -> notes.md
- Follow-up: note: plugins/design/skills/ui-anatomy/scripts/check-rules.mjs:131 the... -> notes.md
- Follow-up: decide: plugins/design/skills/ui-anatomy/references/page-check.md:92 the... -> notes.md
- Follow-up: note: plugins/design/skills/ui-anatomy/scripts/check-rules.mjs:1 Firefox... -> notes.md
- Follow-up: note: scripts/check-design.sh:65 bash scripts/check-design.sh --changed... -> notes.md
