---
id: T-1327
issue: 700
title: "design: ui-anatomy describes a component in a parts record and compares pages with it"
type: feature        # feature | bug | chore | spike | idea
status: claimed
size: L2
priority: P2
depends: [T-1326]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1327-t1327
worktree: ../nonoun-work.wt/T-1327-t1327
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The structure of a component is written down once, so that a program can compare it with a page or with another version.

## Context
Scope: `docs/planning/design/ui-anatomy.md`, decided on 2026-12-24 from the answers on #696. Read it first. Seven of the ten projects put such a record first. In four of them, records with free text or many optional fields stayed empty or could not be checked. The record is called a parts record, because "anatomy" already has another meaning in four projects.

## Acceptance criteria
- [ ] 1. A JSON schema requires few fields per part: element, owner (page or component), role, name source, allowed content; and per component: focus target, label target, form owner. Optional: when a part exists, count, order and parent, relations, owner per attribute, number of tab stops, light or shadow tree, states with their source. Every field is read by the checker, and a case shows it. A field without a check is not in the schema.
- [ ] 2. The schema can hold every structural field of the `ui-frameworks` manifests (`role`, `focus`, `tabindex`, `formAssociated`, `states`, and `kind`, `tag`, `at`, `lazy`, `attrs`, `when`, `pseudo` of `parts`), because the next ticket moves them here. A table shows the mapping.
- [ ] 3. The checker compares a rendered page with a record, and two records with each other. It names the first differing part and its owner.
- [ ] 4. A project maps its own part names and selectors to the record without changing its markup.
- [ ] 5. A command writes a first record from a rendered page, one named state at a time. It marks what the page cannot say (owner, allowed content, required) as open instead of guessing.
- [ ] 6. Records and example pages exist for combobox (also on a text area), grid, tree, menu with mixed rows, labelled form field, and two-axis pad. Each record fails on a page with one part missing or moved.

## Constraints
- Files: `plugins/design/skills/ui-anatomy/**`
- Shared: `plugins/design/changelog.d/**`, `plugins/design/AGENTS.md`, `scripts/check-design.sh`, `scripts/check-design-browser.sh`, `scripts/test-design-browser.sh`
- A new check script is listed in `scripts/check-design.sh`: run it there when it needs no browser. When it needs one, run it in `scripts/check-design-browser.sh`, which runs before each release, with its stub in `scripts/test-design-browser.sh`.
