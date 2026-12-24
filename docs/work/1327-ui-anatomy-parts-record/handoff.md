---
id: T-1327
issue: 700
title: "design: ui-anatomy describes a component in a parts record and compares pages with it"
type: feature        # feature | bug | chore | spike | idea
status: ready
size: L2
priority: P2
depends: [T-1326]
created: 2026-12-24
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The structure of a component is written down once, so that a program can compare it with a page or with another version.

## Context
Scope: `docs/planning/design/ui-anatomy.md`, decided on 2026-12-24 from the answers on #696. Read it first. Three of the four projects put such a record first. The record is called a parts record, because "anatomy" already names a drawing in one project.

## Acceptance criteria
- [ ] 1. A JSON schema holds: parts, who creates each one, when it exists, count, order and parent, accepted content, role, name and relations, who owns each attribute, focus holder and number of tab stops, and states with their source.
- [ ] 2. The schema can hold every structural field of the `ui-frameworks` manifests (`role`, `focus`, `tabindex`, `formAssociated`, `states`, and `kind`, `tag`, `at`, `lazy`, `attrs`, `when`, `pseudo` of `parts`), because the next ticket moves them here. A table shows the mapping.
- [ ] 3. The checker compares a rendered page with a record, and two records with each other. It names the first differing part and its owner.
- [ ] 4. A project maps its own part names and selectors to the record without changing its markup.
- [ ] 5. Records and example pages exist for combobox (also on a text area), grid, tree, menu with mixed rows, and two-axis pad. Each record fails on a page with one part missing or moved.

## Constraints
- Files: `plugins/design/skills/ui-anatomy/**`
- Shared: `plugins/design/changelog.d/**`, `plugins/design/AGENTS.md`
