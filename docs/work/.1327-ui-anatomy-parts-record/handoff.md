---
id: T-1327
issue: 700
title: "design: ui-anatomy describes a component in a parts record and compares pages with it"
type: feature        # feature | bug | chore | spike | idea
status: done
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

## Outcome

2026-12-25 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 13a1bff5faf4
- Changed: see commits
- Commits: 8daf87c T-1327: design: a first record skips an empty data-part, with its case; c966f6b T-1327: design: ui-anatomy describes a component in a parts record and compares pages with it; 7ff7309 T-1327: record lane T-1327-t1327
- Check: 1 A JSON schema requires few fields per part and per component, every field is read by the checker ...: pass
- Check: 2 The schema can hold every structural field of the `ui-frameworks` manifests, and a table shows th...: pass
- Check: 3 The checker compares a rendered page with a record and two records with each other, and names the...: pass
- Check: 4 A project maps its own part names and selectors to the record without changing its markup: pass
- Check: 5 A command writes a first record from a rendered page, one named state at a time, and marks what t...: pass
- Check: 6 Records and example pages exist for combobox (also on a text area), grid, tree, menu with mixed r...: pass
- Deviation: loosened check approved: Kim Granlund: "build Issues and merge while I sleep. use advisor for review and approvals", 2026-12-25: advisor review: main's old check-design.sh and test-design-browser.sh cannot know the new ui-anatomy check-records script; the lane's versions pass: gate files: scripts/check-design.sh, scripts/test-design-browser.sh: main's own checks refused the change
- Follow-up: note: Rule proofs, the two lines that failed the first attempt -> notes.md
- Follow-up: note: Rule proofs, the walk -> notes.md
- Follow-up: note: plugins/design/skills/ui-anatomy/scripts/parts-record.mjs:224 and... -> notes.md
- Follow-up: note: plugins/design/skills/ui-anatomy/scripts/check-records.mjs:257... -> notes.md
- Follow-up: note: plugins/design/skills/ui-anatomy/scripts/check-records.mjs:22... -> notes.md
- Follow-up: note: bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA... -> notes.md
- Follow-up: note: plugins/design/skills/ui-anatomy/scripts/parts-page.mjs: line 48 of... -> notes.md
- Follow-up: note: plugins/design/AGENTS.md:94: "T-1326" is back after "Chromium". -> notes.md
- Follow-up: note: scripts/check-design-browser.sh:28... -> notes.md
- Follow-up: decide: .sdlc/config:20: gate_files: does not name... -> notes.md
- Follow-up: note: plugins/design/skills/ui-anatomy/scripts/parts-record.mjs:213: a... -> notes.md
- Follow-up: note: the proof run waited 603 s for a slot of the gate queue load 18... -> notes.md
