---
id: T-1326
issue: 699
title: "design: ui-anatomy checks the structure of a rendered page without any setup"
type: feature        # feature | bug | chore | spike | idea
status: ready
size: L2
priority: P2
depends: [T-1325]
created: 2026-12-24
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
One command reports the structural mistakes on a rendered page, in any framework, without a manifest.

## Context
Scope: `docs/planning/design/ui-anatomy.md`, decided on 2026-12-24 from the answers on #696. Read it first. Seven of the ten projects found no general check in their own code.

## Acceptance criteria
- [ ] 1. A table compares the wanted rules with axe-core (version and date named): covered, partly covered, not covered. The checker adds only what is not or partly covered, and says how to run axe-core for the rest.
- [ ] 2. Rules, where the comparison leaves them open: a half-built pattern (such as `aria-activedescendant` on a text area without `role="combobox"` and `aria-expanded`); an empty or dangling id reference while the popup is open; two elements with the same widget role in one widget; a popup role without a name; a label tied to an element that cannot be labelled; an interactive element inside an interactive role; more than one tab stop in a group that should have one; a group whose focus is lost when its content is drawn again.
- [ ] 3. Every rule has a page that must pass and a broken one that must fail, checked in a real browser. Two passing pages set role, name and relations through ElementInternals and element references, one of them in shadow DOM.
- [ ] 4. A finding names the element, the rule, what is expected and its source. A rule that needs a person's judgment is reported as a question.
- [ ] 5. States are part of a run: the caller names how to open each one, and the report says which states were looked at. A rule or a selector that finds no element is a failure, never a pass.
- [ ] 6. It runs from its own folder with a project's Playwright, and exits 2 without a browser.

## Constraints
- Files: `plugins/design/skills/ui-anatomy/**`
- Shared: `plugins/design/changelog.d/**`, `plugins/design/AGENTS.md`, `scripts/check-design.sh`
