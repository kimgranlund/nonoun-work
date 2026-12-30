---
id: T-1489
issue: 976
title: "design: ui-colors writes palette files that a class turns on in place of a role palette"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: [883]    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A project can ship tuned palettes as small optional files that replace a computed one, on a page or on one region.

## Intent
- Do: an opt-in layout of `scripts/families.mjs`, as issue #883 describes it.
- Non-goals: a change of the default output, the seeded stylesheet of #882, a change in another repository.
- Done when: the criteria below hold.

## Context
The maintainer wrote #883; its text is the scope, points 1 to 6 and "Done when". `scripts/families.mjs` writes one file per family today, under the name of the family, so it adds a palette and cannot stand in for `primary` or the neutral. `SKILL.md` of `ui-colors` has only a few characters of room: put details into `references/`.

## Acceptance criteria
- [ ] 1. `--packs primary,gray` writes one file per family that sets the own variables of the slot: 12 steps, 12 alpha steps and the label colour, light and dark together. Without `--packs` every output is the same byte for byte as before.
- [ ] 2. A class such as `.palette-blue` turns a pack on, on the page or on a region. Two packs on one page each colour their own region in light and dark, and a region without a pack keeps the default. A browser check in Chromium reads the computed colours.
- [ ] 3. With an optional layer name a project can place packs after its computed defaults and before its own values. A case shows both orders.
- [ ] 4. The run fails when a pack lacks a variable the slot declares, and names it. A check removes one variable and is red.
- [ ] 5. A status role such as danger is replaced only when the caller names it. A slot that does not exist is refused with the list of slots.
- [ ] 6. The manifest lists each pack with its class, slots, size and hash. The label colour on a solid keeps the contrast the skill promises, in each pack.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-colors/**`, `scripts/check-design-browser.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1489: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit 20441f96d8eb16a16874048c705c4057591b05b2 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
