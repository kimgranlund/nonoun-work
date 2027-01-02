---
id: T-1718
issue: 1441
title: "feat: ui-geometry: derive spacing from control height"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
budget_usd: 60
---

## Goal
A designer can calculate the same linked spacing in a browser and in the command-line tool.

## Intent
- Do: Teach ui-geometry to derive and explain the linked profile.
- Non-goals: Changing the meaning of existing explicit presets.
- Done when: The acceptance checks below pass with recorded evidence.

## Context
D1 · P1 · Linked control spacing. [Shared geometry, four composite controls and 13 reference cases](https://github.com/kimgranlund/affine-ui/issues/190).

Depends on [A1](https://github.com/kimgranlund/affine-ui/issues/190). Related work includes #741, #1387. Keep the feature and the existing feedback or trial issues separate.

[Derivation code](https://github.com/kimgranlund/nonoun-work/blob/639886e/plugins/design/skills/ui-geometry/scripts/derive.mjs) · [Equations](https://github.com/kimgranlund/nonoun-work/blob/639886e/plugins/design/skills/ui-geometry/references/equations.md)

The current default preset is `affine`. Its exact lines and older unit presets have different meanings. Adding a few constants alone cannot express a part gap that follows height while a row gap follows layout.

## Constraints
- Files: `plugins/design/skills/ui-geometry/` `plugins/design/skills/component-variants/scripts/derive.mjs` `plugins/design/skills/ui-materials/scripts/derive.mjs` `plugins/design/skills/ui-materials/scripts/peers.json` `plugins/design/skills/wireframe-review/scripts/derive.mjs` `plugins/design/skills/ui-kit-inspector/examples/inspector-panel/geometry-runtime/` `plugins/design/skills/ui-frameworks/scripts/peers/ui-geometry/`
- Shared: `changelog.d/`
From the repository root, regenerate affected peer copies in the same change with `node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs`. Run it again with `--check`. Edit the owning source only. Exclude unrelated generated changes.

## Acceptance criteria
- [ ] Introduce an explicit linked profile with validated inputs and a named default for new linked work. Recognize a project’s existing preset. Preserve explicit `affine`, `standard` and `ladder` results and identify the active profile in output.
- [ ] Update `SKILL.md`, `references/{equations,presets,lines}.md`, `terms.json`, `dimensions.json` and the relevant derivation, fitting and rule checks. Explain which rows are linear for fixed choices, and where a clamp or an override changes the rule. Do not infer a profile from a single standard-height sample.
- [ ] Verify CSS and JSON emission, local scopes and the 13 cases. Run the browser checks and preset tests. Regenerate affected peer copies in this change using the peer-copy procedure in Constraints.

## Verification
Run `node --test scripts/derive.test.mjs scripts/preset.test.mjs scripts/knowledge.test.mjs` from `plugins/design/skills/ui-geometry/`. Run `python3 scripts/check-packaging.py` from the repository root. Record the rendered checks separately, including browser and package versions where applicable.

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1718: PR #1448 read in full and checked on the Mac with the whole batch. Its commit 7962955e9176f8fdbf3443568757f662d740c6b3 is in main at c376a3fb85dc794c67bd85c3ba527713b80414ee.) · verifier: none · base: none
- Changed: see commits
- Commits: none
