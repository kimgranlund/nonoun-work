---
id: T-1721
issue: 1444
title: "feat: ui-frameworks: generate controls with linked spacing"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1718, T-1719]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
budget_usd: 60
---

## Goal
A generated kit preserves the same geometry with and without access to neighboring skills.

## Intent
- Do: Generate linked controls from ui-frameworks and verify peer consumers.
- Non-goals: Retuning unrelated materials or historical showcase examples.
- Done when: The acceptance checks below pass with recorded evidence.

## Context
D4 · P1 · Linked control spacing. [Shared geometry, four composite controls and 13 reference cases](https://github.com/kimgranlund/affine-ui/issues/190).

Depends on D1 (T-1718, #1441), D2 (T-1719, #1442). Related work includes #1412, #1406, #1407. Keep the feature and the existing feedback or trial issues separate.

## Constraints
- Files: `plugins/design/skills/ui-frameworks/` `plugins/design/skills/component-variants/scripts/geometry.mjs`
- Shared: `changelog.d/`
From the repository root, regenerate affected peer copies in the same change with `node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs`. Run it again with `--check`. Edit the owning source only. Exclude unrelated generated changes.

## Acceptance criteria
- [ ] Teach `ui-frameworks/scripts/tokens.mjs` and the kit recipes to consume the selected profile. Keep size and layout distinct when generating density variants. Update `docs/specs/css-contract.md`, `foundation.md` and `icons.md` where the contract changes.
- [ ] Build a disposable kit from the skill alone and compare with a build using sibling sources. Verify button, field and grouped controls in both directions and exercise `python3 scripts/verify-kit.py geometry`.
- [ ] Check the consumers that pin dials or cache measurements in `component-variants` and `wireframe-review`. Verify `ui-materials` still resolves its expected geometry and vocabulary. Keep the explicitly standard-preset `ui-showcase-bento/sources/ui-geometry.json` example reproducible.

## Verification
Run `python3 scripts/verify-kit.py geometry` from `plugins/design/skills/ui-frameworks/`. Run `python3 scripts/check-packaging.py` from the repository root. Record the rendered checks separately, including browser and package versions where applicable.

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1721: PR #1448 read in full and checked on the Mac with the whole batch. Its commit 7962955e9176f8fdbf3443568757f662d740c6b3 is in main at c376a3fb85dc794c67bd85c3ba527713b80414ee.) · verifier: none · base: none
- Changed: see commits
- Commits: none
