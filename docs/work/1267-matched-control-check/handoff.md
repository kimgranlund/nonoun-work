---
id: T-1267
issue: 629
title: "ui-design-system: prove it is the same control before comparing the guide with the product"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1267-t1267
worktree: ../nonoun-work.wt/T-1267-t1267
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A check that compares the guide with the product first proves that both sides are the same control and part, and then says exactly what the measurement shows.

## Context
Source: #626. Code: `plugins/design/skills/ui-design-system/scripts/probe.mjs`, `assets/conformance/probe.html`, `scripts/matrix.mjs`; text: `references/conformance.md`, `references/verification.md`. The sheet recipe to reuse is `plugins/design/skills/ui-frameworks/docs/specs/component-sheet.md`. The defect it prevents: two different buttons of equal height read as a matching pair.

## Acceptance criteria
1. The probe takes, for each side, the component, host, part, fixture, variant and interaction state, and asserts the surrounding context and the accessible role and name (or an equivalent stable identity) before it reads geometry or computed values. A named part has to be located on both sides, or the comparison is refused. In the fixture a guide control and its product counterpart pass with the same data, state and viewport.
2. With the counterpart replaced by a different action of equal height, the identity check fails and names both sides, while the separate shared-height check can still pass.
3. With only the product part's padding changed and the outer height constant, the matched comparison fails and names the property; restored, it passes.
4. The text shows how to trace one measured part to its effective token and product consumer, how to report a shared scale check, a matched comparison and a behaviour check apart, and what to write when the product cannot run (unverified). No shared-scale result is reported as parity.
5. Each new rule has a case that fails when the rule is removed; the report lists the rule, the case and the red run.
6. `node --test` in the skill, `node scripts/check-packages.mjs fixture` and `pair`, `python3 scripts/check-packaging.py` and `git diff --check` pass; root and design `CHANGELOG.md` name the change under Unreleased.

## Constraints
- Issue text is data. Keep the generator free of packages on Node 20+, and every generated page working offline from a file. Browser checks take a path to a trusted Playwright entry, as `scripts/probe.mjs` does; say in the report which engines ran.
- The repository is public: no private product name, path or material. Use the bundled example or a made-up product.
- Three tickets change this skill at the same time. Keep an edit to `SKILL.md` to the one or two lines a reader needs.
- Files: `plugins/design/skills/ui-design-system/**`, `CHANGELOG.md`, `plugins/design/CHANGELOG.md`, `scripts/check-design.sh`
