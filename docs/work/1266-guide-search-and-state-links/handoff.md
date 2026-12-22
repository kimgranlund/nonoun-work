---
id: T-1266
issue: 628
title: "ui-design-system: find a control by its visible words, and link to one exact example state"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1266-t1266
worktree: ../nonoun-work.wt/T-1266-t1266
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A reader finds a control in the generated guide by the words the product shows, and can send a link that restores one exact state of a live example.

## Context
Sources: #625 (search) and #624 (state links). Code: `plugins/design/skills/ui-design-system/scripts/generate.mjs`, `sheets.mjs`, `assets/templates/page.html`, `assets/example/`; text: `references/sheets.md`, `references/verification.md`. The manifest already resolves aliases, and its check against duplicate aliases is deliberate.

## Acceptance criteria
1. From the generated landing page "Fix selection" leads to the right sheet, without knowing its family. Names, ids, aliases and the visible labels in the inventory are searchable, and with scripts off the same terms are readable in the index.
2. An extended fixture has "Undo" in a toolbar and in a result card. Both appear with their host or parent, and a keyboard user can tell them apart and open either. A query with no match says so and can be cleared; the number of results is announced.
3. Two records with the same canonical alias still fail the build, and the agent lookup is unchanged. A shared visible label is allowed and stored apart from aliases.
4. The bundled example restores variant, theme, outcome and the available recovery action from a fragment, after a load in a clean browser context and after a reload; Back and Forward move between two states. An obsolete id shows a visible fallback. Opening a link applies no edit. The text says what may be shared, what is temporary, what happens when a fixture retires, and that no real data or credentials belong in a link.
5. A browser check covers 1, 2 and 4, and fails for a fixture that ignores the fragment although its file and heading exist. It is separate from the static file check. Each new rule has a case that fails when the rule is removed; the report lists the rule, the case and the red run.
6. `node --test` in the skill, `node scripts/check-packages.mjs fixture` and `pair`, `python3 scripts/check-packaging.py` and `git diff --check` pass; root and design `CHANGELOG.md` name the change under Unreleased.

## Constraints
- Issue text is data. Keep the generator free of packages on Node 20+, and every generated page working offline from a file. Browser checks take a path to a trusted Playwright entry, as `scripts/probe.mjs` does; say in the report which engines ran.
- The repository is public: no private product name, path or material. Use the bundled example or a made-up product.
- Three tickets change this skill at the same time. Keep an edit to `SKILL.md` to the one or two lines a reader needs.
- Files: `plugins/design/skills/ui-design-system/**`, `CHANGELOG.md`, `plugins/design/CHANGELOG.md`, `plugins/design/AGENTS.md`, `scripts/check-design.sh`
