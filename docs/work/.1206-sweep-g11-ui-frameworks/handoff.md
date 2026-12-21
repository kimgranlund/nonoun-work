---
id: T-1206
issue: 541
title: "design: G11 Keep copied UI kits and their examples aligned with shipped recipes"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1206-t1206
worktree: ../nonoun-work.worktrees/T-1206-t1206
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Preserve style inputs when restyling a kit and verify the same installed button in project, shadow-root and optional guide examples.

## Context
Sources: #385, #386, #387, #388

Under `plugins/design/skills/ui-frameworks`, registry checks validate source metadata and token checks compare against the generator itself. Neither exercises a copied kit in the browser. Use one disposable kit fixture across the checks below. Unprefixed paths and node commands are relative to this skill.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #385 Run `node scripts/manifests.mjs --check` and inspect registry() and the CLI in scripts/manifests.mjs against #385. Look for example mounts in docs/specs/manifest.md and the skill routes.
- #386 Run #386 Steps to reproduce for all six target and token combinations. Compare the original and regenerated CSS on ui-button or button[data-ui=button] at each density.
- #387 Run #387 Steps to reproduce with each target and repeat after copying kit/icons/phosphor including LICENSE to the same location in the project.
- #388 Compare SKILL.md Create a kit with #388 Alternatives you tried. Adopt tokens.css and button.css in an isolated shadow root and compare against a document with the same rules in both themes.

## Expected
- #385 An opt-in guide and sheet use the same shipped implementation and validate declared anatomy, accessible names, states and actions.
- #386 Select geometry from all installed recipes and retain configuration dependencies.
- #387 Explain how to include the licensed default inputs for regeneration while allowing custom sources and small prebuilt copies.
- #388 Explain how to initialize the full palette and base geometry before applying density deltas.

## Actual
- #385 All 60 manifests passed. The CLI compares registry and CSS index output. No companion example map, sheet recipe or live guide checks exist.
- #386 Both React and Svelte lost all three height declarations and the font-size declaration while --check passed. Chromium rendered 18px height and 16px type at every density. Web Components retained 28/32/36px heights and 14px type.
- #387 Source check passed. All three copies failed generation and checking with 15 missing SVGs. Supplying the source directory restored both commands.
- #388 Create a kit omits shadow scopes. In Chromium, compact alone left --unit-scale-f empty and type at 16px. Without a wrapper the face was transparent. A default parent restored 14px type and filled paint in both themes.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #385 `python3 plugins/design/skills/ui-frameworks/scripts/verify-kit.py sheet` must verify separate Enter and Space actions and no disabled action. Missing, empty, renamed, missing-part and unsupported-state mutations must each report ID, target and mismatch. Count live, frozen, proposed and exempt examples separately. Ordinary kits still pass `node scripts/manifests.mjs --check`.
- [ ] #386 `python3 plugins/design/skills/ui-frameworks/scripts/verify-kit.py geometry` must preserve consumed properties and compact/default/loose heights of 28/32/36px with 14px type in all six copies. At n=16 compare against ui-geometry output. Deleting --unit-scale-f must fail the independent check. Include badge and flatRings dependencies.
- [ ] #387 `python3 plugins/design/skills/ui-frameworks/scripts/verify-kit.py icons` must run `node scripts/icons.mjs` then `node scripts/icons.mjs --check` successfully with the licensed 15-file library and a custom source. Removing check.svg must give a nonzero result naming its path.
- [ ] #388 `python3 plugins/design/skills/ui-frameworks/scripts/verify-kit.py shadow` must match document height, font, color scheme and nontransparent face in light and dark at default and compact density without global CSS. Dropping the default scope must expose an empty --unit-scale-f.

## Implementation plan

### Step 1: Restore copied-kit restyling inputs
level: L2

#### Do
For #386 use recipeFiles() inside scripts/tokens.mjs readByRecipes(), retaining flatRings references. For #387 add the explicit optional `mkdir -p "$out/kit/icons" && cp -R kit/icons/phosphor "$out/kit/icons/"` step to SKILL.md Restyle from the skill root. Explain LICENSE and custom icons.source. Create scripts/verify-kit.py with temporary copies per #386, SKILLS_DIR set to the skills parent, and offline Chromium. Compare recipe reads against declarations before and after generation and measure styled roots. Use sibling derive.mjs with the copied config for changed geometry.

#### Verification
`python3 plugins/design/skills/ui-frameworks/scripts/verify-kit.py geometry` must pass the six combinations and detect the deleted declaration. `python3 plugins/design/skills/ui-frameworks/scripts/verify-kit.py icons` must pass both libraries and reject a missing SVG.

### Step 2: Document isolated theme and density scopes
level: L1

#### Do
For #388 add a rendering-only example to SKILL.md Create a kit. Link kit/styles/kit.css inside the shadow root or resolve imports before adopting sheets. Put .light or .dark and data-density=default on the outer wrapper and compact on a descendant. Explain why :root misses and why this example does not establish scripted behavior. Extend the fixture with separate document and shadow pages.

#### Verification
`python3 plugins/design/skills/ui-frameworks/scripts/verify-kit.py shadow` must match both themes and densities and reproduce the missing-base control.

### Step 3: Check real guide and sheet examples
level: L2

#### Do
For #385 link a new docs/specs/component-sheet.md from docs/specs/manifest.md. Add examples/component-sheet.mjs keyed by registry ID and target. Share one isolated Web Components button and checkbox composition between guide and sheet, using shipped modules and stub data. Measure before enlargement and derive labels from parts and tokens. Validate applicable parts, names and states against manifests and references/states.json. Document style-only, host-required and proposed rows. Extend the runner to mutate scratch examples and test hover, focus, momentary press, persistent selection and disabled behavior.

#### Verification
`python3 plugins/design/skills/ui-frameworks/scripts/verify-kit.py sheet` must prove Enter clicks only the button and Space toggles only the checkbox, reject all five defects, and prevent frozen or excluded rows from counting as live.

## Constraints
Use local Node, sibling skills and preinstalled Python Playwright with Chromium. Block external traffic and serve local modules through intercepted requests. Keep guide support optional, manifests unchanged and prebuilt kits small. No real app integration or new framework runtime is required.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: beeee515bd71
- Changed: see commits
- Commits: 95aa1fa T-1206: Keep copied UI kits and their examples aligned with shipped recipes; cce3d96 T-1206: record lane T-1206-t1206
- Check: 385 `verify-kit.py sheet` verifies separate Enter and Space actions, no disabled action, five mutatio...: pass
- Check: 386 `verify-kit.py geometry` preserves consumed properties, 28/32/36px heights and 14px type in all s...: pass
- Check: 387 `verify-kit.py icons` runs `icons.mjs` then `icons.mjs --check` with the licensed 15-file library...: pass
- Check: 388 `verify-kit.py shadow` matches document height, font, color scheme and nontransparent face in lig...: pass
- Follow-up: decide: plugins/design/skills/ui-frameworks/scripts/verify-kit.py:267-275... -> notes.md
- Follow-up: decide: plugins/design/skills/ui-frameworks/SKILL.md builder report: note... -> notes.md
