---
id: T-1326
issue: 699
title: "design: ui-anatomy checks the structure of a rendered page without any setup"
type: feature        # feature | bug | chore | spike | idea
status: claimed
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
