---
id: T-1275
issue: 642
title: "ui-design-system: the same tokens give the same CSS on every Node version"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1275-t1275
worktree: ../nonoun-work.wt/T-1275-t1275
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The token CSS a project generates does not change with the Node version, so the `GEN001` check only fails when the source changed.

## Repro
Release CI for `v1.0.83` failed one design check: `ui-design-system: node scripts/check-packages.mjs fixture`, `GEN001 generated.css`. The gate for this fixture is new in 1.0.83 (T-1260).

## Expected
The committed `assets/example/generated.css` matches on Node 20 and later.

## Actual
`ref.color.blue.700` maps to a red channel of `0.056259019750443` on Node 24.18.0 and `0.056259019750443014` on Node 22.23.5. `scripts/tokens.cjs` writes the unrounded result, and `inspect.cjs` compares it byte for byte.

## Acceptance criteria
1. `scripts/tokens.cjs` writes each channel with a fixed number of decimals that a last-digit difference cannot reach, and contrast is still computed from the unrounded colour.
2. `node scripts/check-packages.mjs fixture` passes on Node 22 and on Node 24.
3. A case fails when the rounding is removed, on any Node version; the report shows the red run.
4. `docs/references/release.md` tells the release author to run the design gate with the Node version that release CI uses.
5. `node --test` in the skill, `check-packages.mjs pair`, `python3 scripts/check-packaging.py` and `git diff --check` pass; root and design `CHANGELOG.md` name the change under Unreleased.

## Constraints
- Files: `plugins/design/skills/ui-design-system/**`, `docs/references/release.md`, `CHANGELOG.md`, `plugins/design/CHANGELOG.md`

## Outcome

2026-12-21 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L2 (sonnet) · base: ea11e930c267
- Changed: see commits
- Commits: ecb6235 T-1275: record lane T-1275-t1275
- Check: 1 `scripts/tokens.cjs` writes each channel with fixed decimals, contrast still from the unrounded c...: pass
- Check: 2 `node scripts/check-packages.mjs fixture` passes on Node 22 and 24: pass
- Check: 3 a case fails when the rounding is removed, on any Node version, and the report shows the red run: pass
- Check: 4 `docs/references/release.md` names the Node version for the design gate: pass
- Check: 5 `node --test`, `pair`, `check-packaging.py`, `git diff --check`, both changelogs: pass
- Follow-up: note: plugins/design/skills/ui-design-system/scripts/fixture-check.cjs:52... -> notes.md
- Follow-up: decide: the throwaway prefix in the verifier brief nonoun-work.wt/tmp/.. -> notes.md
- Follow-up: note: plugins/design/skills/ui-design-system/package.json allows Node... -> notes.md
