---
id: T-1722
issue: 1445
title: "feat: ui-kit-inspector: explain linked spacing and overrides"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1718]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
budget_usd: 60
---

## Goal
A designer can see what sets a measured length and remove a local override without losing parent settings.

## Intent
- Do: Explain relationships and overrides in ui-kit-inspector.
- Non-goals: Creating a new theme interchange format.
- Done when: The acceptance checks below pass with recorded evidence.

## Context
D5 · P2 · Linked control spacing. [Shared geometry, four composite controls and 13 reference cases](https://github.com/kimgranlund/affine-ui/issues/190).

Depends on D1 (T-1718, #1441), [A4](https://github.com/kimgranlund/affine-ui/issues/193). Related work includes #1409. Keep the feature and the existing feedback or trial issues separate.

## Constraints
- Files: `plugins/design/skills/ui-kit-inspector/`
- Shared: `changelog.d/`

## Acceptance criteria
- [ ] Update `references/{system-jig,component-jig,layout-jig,theme-jig,change-set}.md` and `examples/inspector-panel/panel-geometry.js`. Show source, formula, measured value, selected profile and where an override applies.
- [ ] Contrast a height change with a layout change. Show how to widen padding without changing the gap. Reset a toolbar override, then change the parent and prove inheritance is restored.
- [ ] Compare inspector and command-line outputs. Verify the browser runtime and provenance were generated from the same source. Distinguish the inspector’s change set from either library’s import format.

## Verification
Run `bash scripts/check-design-browser.sh <playwright-project>` from the repository root. Run `python3 scripts/check-packaging.py` from the repository root. Record the rendered checks separately, including browser and package versions where applicable.

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1722: PR #1448 read in full and checked on the Mac with the whole batch. Its commit 7962955e9176f8fdbf3443568757f662d740c6b3 is in main at c376a3fb85dc794c67bd85c3ba527713b80414ee.) · verifier: none · base: none
- Changed: see commits
- Commits: none
