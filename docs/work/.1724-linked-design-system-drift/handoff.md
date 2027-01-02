---
id: T-1724
issue: 1447
title: "chore: ui-design-system: detect broken spacing relationships"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1718, T-1719]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
budget_usd: 60
---

## Goal
A design audit can distinguish a broken relationship from an intentional and documented override.

## Intent
- Do: Detect broken sizing relationships in ui-design-system.
- Non-goals: Duplicating the geometry engine or treating every fixed step as a defect.
- Done when: The acceptance checks below pass with recorded evidence.

## Context
D7 · P2 · Linked control spacing. [Shared geometry, four composite controls and 13 reference cases](https://github.com/kimgranlund/affine-ui/issues/190).

Depends on D1 (T-1718, #1441), D2 (T-1719, #1442). Related work includes #738, #1413, #856. Keep the feature and the existing feedback or trial issues separate.

## Constraints
- Files: `plugins/design/skills/ui-design-system/`
- Shared: `changelog.d/`

## Acceptance criteria
- [ ] In `references/{foundations,tokens,anatomy-journeys,conformance,drift}.md`, document how to trace a design choice to its derived roles and rendered parts. Keep the geometry equations in their owning skill.
- [ ] Extend the probe and drift fixtures to compare the same control across two heights and two layout settings. Include a deliberately frozen 8px gap on a 40px linked button. Report the expected 10px, actual 8px, affected part and winning declaration.
- [ ] Accept a declared text-step override. Wait for the selected theme to finish rendering before measuring. Reuse the work in [#856](https://github.com/kimgranlund/nonoun-work/issues/856) where available.

## Verification
Run `node scripts/drift-probe.mjs <playwright-project> chromium` from `plugins/design/skills/ui-design-system/`. Run `python3 scripts/check-packaging.py` from the repository root. Record the rendered checks separately, including browser and package versions where applicable.

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1724: PR #1448 read in full and checked on the Mac with the whole batch. Its commit 7962955e9176f8fdbf3443568757f662d740c6b3 is in main at c376a3fb85dc794c67bd85c3ba527713b80414ee.) · verifier: none · base: none
- Changed: see commits
- Commits: none
