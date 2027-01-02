---
id: T-1719
issue: 1442
title: "feat: ui-anatomy: separate part position from content"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
budget_usd: 30
---

## Goal
A developer can describe several parts on either side of the main value without assigning behavior from position.

## Intent
- Do: Describe start, main and end independently of content type.
- Non-goals: Changing the public slot names or focus model of existing controls.
- Done when: The acceptance checks below pass with recorded evidence.

## Context
D2 · P1 · Linked control spacing. [Shared geometry, four composite controls and 13 reference cases](https://github.com/kimgranlund/affine-ui/issues/190).

Depends on [A1](https://github.com/kimgranlund/affine-ui/issues/190). Related work includes #1386. Keep the feature and the existing feedback or trial issues separate.

[Parts record](https://github.com/kimgranlund/nonoun-work/blob/639886e/plugins/design/skills/ui-anatomy/references/parts-record.md) · [Schema](https://github.com/kimgranlund/nonoun-work/blob/639886e/plugins/design/skills/ui-anatomy/references/parts-record.schema.json)

## Constraints
- Files: `plugins/design/skills/ui-anatomy/` `plugins/design/skills/ui-frameworks/scripts/peers/ui-anatomy/`
- Shared: `changelog.d/`
From the repository root, regenerate affected peer copies in the same change with `node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs`. Run it again with `--check`. Edit the owning source only. Exclude unrelated generated changes. Check the icon box guidance in ui-iconographer and the focus and target guidance in ui-interaction-dev.

## Acceptance criteria
- [ ] In `ui-anatomy`, document position, content type, ownership and behavior separately. The existing `at` field accepts start, end and “after …”. Keep old records valid. Reuse ordering where sufficient and introduce optional region metadata only if necessary.
- [ ] Include all four arrangements in the shared acceptance checks in the references and checker tests. Show that a field’s accessible label can live outside the control. Verify keyboard order and form ownership when the tag menu is a separate action.
- [ ] Regenerate the structure guide, schema and checker copies used by `ui-frameworks` in the same change. Link interaction and icon guidance only where behavior or the glyph box matters.

## Verification
Run `node scripts/check-arguments.mjs` from `plugins/design/skills/ui-anatomy/`. Run `python3 scripts/check-packaging.py` from the repository root. Record the rendered checks separately, including browser and package versions where applicable.

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1719: PR #1448 read in full and checked on the Mac with the whole batch. Its commit 7962955e9176f8fdbf3443568757f662d740c6b3 is in main at c376a3fb85dc794c67bd85c3ba527713b80414ee.) · verifier: none · base: none
- Changed: see commits
- Commits: none
