---
id: T-1720
issue: 1443
title: "chore: ui-geometry: check linked spacing against published kits"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1718]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
budget_usd: 60
---

## Goal
Maintainers can identify which measured package values differ from the agreed geometry and why.

## Intent
- Do: Verify the geometry skill against released kit measurements.
- Non-goals: Treating a guide preview as evidence that a package ships a feature.
- Done when: The acceptance checks below pass with recorded evidence.

## Context
D3 · P1 · Linked control spacing. [Shared geometry, four composite controls and 13 reference cases](https://github.com/kimgranlund/affine-ui/issues/190).

Depends on D1 (T-1718, #1441), [A2](https://github.com/kimgranlund/affine-ui/issues/191), [N1](https://github.com/kimgranlund/nowind/issues/238), [A3](https://github.com/kimgranlund/affine-ui/issues/192), [N2](https://github.com/kimgranlund/nowind/issues/239), [N3](https://github.com/kimgranlund/nowind/issues/240) (D1, A2 and N1 for tokens, A3, N2 and N3 for the rendered comparisons). Related work includes #1387. Keep the feature and the existing feedback or trial issues separate.

## Constraints
- Files: `plugins/design/skills/ui-geometry/`
- Shared: `changelog.d/`

## Acceptance criteria
- [ ] Record the version, source and digest for each measured package. The current `ui-geometry/references/affine-kit.json` records @affine-ui/tokens 0.45.0. Preserve it as historical evidence or replace it through a documented version update.
- [ ] Extend `scripts/kit-fixture.mjs`, `kit-map.mjs` and `kit-parity.test.mjs` for the agreed coverage. Use a separate Nowind adapter for its public tokens. Measure rendered button and field parts when a token cannot describe the result.
- [ ] Check base sizes and product, content and brand tiers. Report missing mappings, known exceptions and newly fixed cases separately. A deliberate doubled gap must fail. Report absent browser coverage as skipped.

## Verification
Run `node --test scripts/kit-parity.test.mjs` from `plugins/design/skills/ui-geometry/`. Run `python3 scripts/check-packaging.py` from the repository root. Record the rendered checks separately, including browser and package versions where applicable.

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1720: PR #1448 read in full and checked on the Mac with the whole batch. Its commit 7962955e9176f8fdbf3443568757f662d740c6b3 is in main at c376a3fb85dc794c67bd85c3ba527713b80414ee.) · verifier: none · base: none
- Changed: see commits
- Commits: none
