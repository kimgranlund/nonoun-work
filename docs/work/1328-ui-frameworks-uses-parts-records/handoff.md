---
id: T-1328
issue: 701
title: "design: the structure of the kit components moves from ui-frameworks to parts records"
type: feature        # feature | bug | chore | spike | idea
status: claimed
size: L3
priority: P2
depends: [T-1327]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1328-t1328
worktree: ../nonoun-work.wt/T-1328-t1328
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The structure of a component has one format, owned by `ui-anatomy`. The kit in `ui-frameworks` uses it and stays complete by itself.

## Context
Scope: `docs/planning/design/ui-anatomy.md`, decided on 2026-12-24 from the answers on #696. Read it first. The maintainer chose to move the structure over instead of generating records from the kit. The kit has 60 components. Their manifests also hold paint, tokens, keys, events and targets, which stay in `ui-frameworks`.

## Acceptance criteria
- [ ] 1. The schema and the words for structure have their one home in `ui-anatomy`. `ui-frameworks` ships a generated copy through `skills/ui-geometry/scripts/peer-copies.mjs`, so each skill works alone, and a changed copy fails the check.
- [ ] 2. Each kit component has a parts record. Its manifest no longer holds those fields and names the record. No fact is in both.
- [ ] 3. The registry, `kit.css`, the props and the React and Svelte targets that the scripts write are byte for byte the same as before, except where a file prints the manifest itself. The differences are listed.
- [ ] 4. A kit made with `create-kit.mjs` before the change still passes `manifests.mjs --check`, or gets one clear message that names the command to move it. That command changes nothing without being asked.
- [ ] 5. The checker of `ui-anatomy` compares the rendered kit components with their records. Differences are fixed or listed as findings.
- [ ] 6. `bash scripts/check-design.sh` and the kit's browser checks pass.

## Constraints
- Files: `plugins/design/skills/ui-frameworks/**`, `plugins/design/skills/ui-anatomy/**`, `plugins/design/skills/ui-geometry/scripts/peer-copies.mjs`
- Shared: `plugins/design/changelog.d/**`, `plugins/design/AGENTS.md`, `scripts/check-design.sh`, `scripts/check-design-browser.sh`, `scripts/test-design-browser.sh`
- A new check script is listed in `scripts/check-design.sh`; one that needs a browser also runs in `scripts/check-design-browser.sh`, with its stub in `scripts/test-design-browser.sh`.
- Work through the 60 components with one script that moves the fields, so that a mistake is fixed in one place. Prove a rule per kind of rule, not once per component.
- T-1327 has landed: `ui-anatomy/references/parts-record.md` holds the table from each manifest field to the record, and `scripts/compare-record.mjs` and `scripts/draft-record.mjs` exist. A state in a record that holds in no look of the page is a failure, so each state a kit record names needs a step in a states file, or the record leaves it out and says why.
