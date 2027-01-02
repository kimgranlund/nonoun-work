---
id: T-1723
issue: 1446
title: "chore: ui-docs-site: compare linked and current controls"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
budget_usd: 30
---

## Goal
Readers can compare actual and proposed controls and recover the exact source version of each example.

## Intent
- Do: Add versioned side-by-side demonstrations to ui-docs-site.
- Non-goals: Rewriting the historical fixtures to imply a published package already supports this profile.
- Done when: The acceptance checks below pass with recorded evidence.

## Context
D6 · P2 · Linked control spacing. [Shared geometry, four composite controls and 13 reference cases](https://github.com/kimgranlund/affine-ui/issues/190).

Depends on [A3](https://github.com/kimgranlund/affine-ui/issues/192), [N2](https://github.com/kimgranlund/nowind/issues/239), [N3](https://github.com/kimgranlund/nowind/issues/240). Related work includes #1409. Keep the feature and the existing feedback or trial issues separate.

## Constraints
- Files: `plugins/design/skills/ui-docs-site/`
- Shared: `changelog.d/`

## Acceptance criteria
- [ ] Extend `references/variants-and-geometry.md` and the adapters or fixtures under `examples/{affine,nowind}/`. The existing records document Affine 0.55.0 and Nowind 1.11.0. Preserve their source pins or refresh the pins and rendered outputs together.
- [ ] Generate the HTML and Markdown from the same records. Compare the same text, height setting, icon treatment and measurement origin. Show actual source defaults separately from normalized comparisons.
- [ ] Include a 14px example, a 16px height sweep and a pill with a single icon. Verify links, accessible names, narrow layouts and both color schemes.

## Verification
Run `node scripts/test.mjs --no-browser` from `plugins/design/skills/ui-docs-site/`. Run `python3 scripts/check-packaging.py` from the repository root. Record the rendered checks separately, including browser and package versions where applicable.

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1723: PR #1448 read in full and checked on the Mac with the whole batch. Its commit 7962955e9176f8fdbf3443568757f662d740c6b3 is in main at c376a3fb85dc794c67bd85c3ba527713b80414ee.) · verifier: none · base: none
- Changed: see commits
- Commits: none
