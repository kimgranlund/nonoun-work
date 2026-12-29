---
name: ui-geometry
description: Derive or fit every length of a UI (heights, radii, type scale, grids, shadows) from one font size and unit; NOT colour (ui-colors). Also fits an existing project's components to a system, and tries a page narrow, low and with large text. NOT for paint (ui-materials), the showcase canvas (ui-showcase-bento), implementing components, typefaces or motion.
---

# UI geometry

Every length is a line a·n + b px. One input, the scope font size n in px, and four dials: density δ, curvature κ (one each for controls, frames, cards and panels), card depth d, and a preset. A unit preset makes each a multiple of one unit q, snapped to whole px by default (crisp); an exact preset gives each constant its own line and rounds nothing (› 21). Answer in symbols and multiples of q first, then px at n. The default preset is **affine**, exact (h = 4n − 26; q is 1px); held to `@affine-ui/tokens` 0.45.0 token for token in its three space tiers (› 21), with two of its themes as `affine-square-dense` and `affine-editorial`. The unit presets are **ladder** (q = ¾n − 6.75, h = 6n − 54) and **standard** (q = n/2 − 3, h = 32 at 14, alias `standard-32`), which the worked values in `references/equations.md` and the archetypes use. Every equation takes any preset's constants.

Contents: [Route](#route) · [Axioms](#axioms) · [Presets](#presets) · [Procedure](#procedure) · [Identities](#identities) · [Strata](#strata) · [Fitting a project](#fitting-a-project) · [Commands](#commands) · [Files](#files)

## Route

Read the row whose question is open. Paths are relative to this file.

| Question | Read | Load when |
|---|---|---|
| What is a length (h, r, a gap, a card corner) at n, density or κ? | `scripts/derive.mjs` (Procedure step 3), then `references/equations.md` at its section | Always for a number; read the section only to explain or extend it |
| What do a container's padding, gap and radius come to, inside out? | `node scripts/derive.mjs --containers`; `references/equations.md` › 19 | Laying out a card, menu, list, table, form, dialog or page |
| What does a symbol or term mean here? | `references/terms.json` | A symbol or word could be read two ways, or a sibling skill uses it |
| Which system does an existing project follow? | `references/fit.md` | Fitting, auditing or comparing a project's lengths |
| What must a showcase show, and at which lengths? | `references/showcase.md` | Asked for a showcase; the canvas, packing and checks belong to ui-showcase-bento |
| Which archetype is a preset or a page, or what are an archetype's dials? | `node scripts/derive.mjs --archetype <name>`; `references/archetypes.json`; `references/equations.md` › 20 | Asked for a named character (editorial, fashion, an instrument), or classifying a fitted project |
| Which archetype is a rendered page? | `node scripts/observe.mjs <url or file>` (needs Playwright), or run `scripts/observe.js` in the page and score it with `node scripts/archetypes.mjs observed.json`; `references/equations.md` › 20 | Asked what an existing page or kit reads as, or to compare a build with an archetype |
| Does a page hold when it is narrow or low, with text at 200 % or long labels? | `node scripts/conditions.mjs <url or file>` (needs Playwright); `references/conditions.md` | Before calling a page done, or asked where it breaks; it names the smallest failing size |
| Do two parts of a page fit each other: an inner corner in its outer one, two texts on one edge or baseline, equal heights, least distance and size? | `node scripts/neighbours.mjs <url or file>` (needs Playwright); `references/neighbours.md` | Each length is right by itself and the page still looks off |
| Does every size in use follow the project's own written rule, or which rule do its sizes suggest? | `node scripts/rule.mjs <lengths.json>`; `references/rule.md` | The project has its own formulas, or needs them written down |
| Which layout suits a control panel, an instrument or an operator dialog, before it is built? | `references/instrument-panels.md` | Comparing whole layouts as measured drawings; `node scripts/panel-layout.mjs` checks their sums and touch areas |
| How do I define another system? | Presets, below, `references/presets.md` and `PRESETS.standard` in `scripts/derive.mjs` | Writing a preset file |
| Which lengths are whole px unrounded, on which line? | `derive.mjs --whole`, `--lines`, `--emit css` (`--scope F` when elements set their own font size), `--preset affine`; `fit.mjs --lines`; `references/equations.md` › 21 | A system must not round |

## Axioms

1. **Line and unit.** F = n. A length is a line a·n + b: a multiple of q = a_q·n + b_q, or its own line in an exact preset. A nested scope with its own n′ restarts the whole system.
2. **Inset.** I_δ is one value per density. Density reaches spacing only through I.
3. **Control.** g_c is the fixed gutter, m_c = I − g_c the margin, S the slot, h = S + 2I the height.
4. **Frames.** A card's depth d moves `spacing.depthStep`·ΔI per density step (one q in standard: 3q, 4q, 5q), so cards grow with their contents; popover and dialog follow at ¾d and 1½d. A panel of controls is a card at d = 2I. A page section shares the page edge and pads only above and below. Segmented hosts and control frames (menu, listbox) both pad d_c = ¾q around items h − 2d_c, so one item plus its padding is exactly h.
5. **Curvature.** κ ∈ [0, 1] is set per dial: control, frame, card and panel (the `--kappa-*` flags). Layout has no curvature. Radii are concentric within a stratum, and the chain restarts at a stratum boundary.
6. **Spacing.** Every gap is a row of the gap table (`references/equations.md` › 7). The main ones: the full padding p (the depth d in a card) between groups, under a header and before actions, half of it (p/2) between blocks inside a group, the label inset 2I between form fields and table columns, I under a group caption, g_c under a field label and between parts that belong together, or 0 between joined parts. Three label levels, three gaps. Text sits at T = 2I from the edge of every control, menu, list and table, so text in a stack lines up.
7. **Floors.** Hit targets, the focus ring width (2px) and the reading measure are set in px and characters, not q. The geometry is checked against them, never scaled to fit them.
8. **Elevation.** A shadow is L layers in a geometric series. A level scales their lengths, never their alpha, so a higher level casts a wider halo, not a darker one. A recess takes the inset series, with its own L_i and B_i.
9. **Strata.** Controls, collections, containers and layout each own their constants. A stratum reads only the values its row of the Strata table names, all from strata below it, so each can be fitted, tuned or adopted alone.

## Presets

A preset fixes the constants; the equations never change. Every constant, with its meaning and the standard preset's value, is in `references/presets.md`.

An archetype is a profile, not a preset: the band its measured pages fall in, per observable (`references/archetypes.json`; `references/equations.md` › 20). A preset or a fitted page is scored by its distance outside the bands. Its `dials` give an n, a density and a κ inside the bands a preset can reach. Checked: "every archetype's dials hold the identities, land the control on whole px and put h/F inside its band".

To define another system, write a JSON file with any of the keys from `PRESETS.standard` in `scripts/derive.mjs`, plus `name`, `units`, `crisp`, `dials`, `popup`, `iconGap` or Affine's own keys (› 21); an Affine theme is `affineTheme(name, inputs)` (`references/presets.md`). Keys left out default to the standard preset. Any other key is refused with a "did you mean" (`validatePreset`; tested in `scripts/knowledge.test.mjs`).

## Procedure

1. Fix the preset, n, δ, κ for each stratum and d. The default is affine (`--preset ladder` or `standard` for the 30 and 32px unit systems; an `--archetype` starts from standard). Dial defaults: in the unit presets δ = default, κ = κ_s (½ for cards, so R = d + 2q) and d = 4; in affine r = n − 6 and d = S.
2. Compute q, I, m_c and h. Then compute the stratum that is asked for, from `references/equations.md`.
3. For a full table, run `node scripts/derive.mjs --n <n> --density <δ> --kappa <κ>`. Add `--kappa-<stratum>` (control, frame, card, panel) to split strata. Use `--card <d>`, `--width <px> --columns <N>` for a grid, `--preset <file.json>` for another system, `--archetype <name>` to start from an archetype's dials and print its bands, and `--json` for data. `--space product|content|brand` reads an affine space tier (n stays the product text size). `--viewport <px>` takes n from the fluid scale; `--dpr <x>` lists lengths off the device grid. For every container's padding, gap and radius run `--containers [--card 4 --nest 0.5]` (section 19; `--popover`/`--dialog` fix those depths). For shadows run `--elevation <level|s|all> [--layers 5] [--scheme dark]` (`inset-<level>` or `inset` for recesses). Its header lists every flag.
4. Check that the identities below hold. A value that breaks one is wrong.
5. Report a table with the columns symbol, expression, q, px. Flag any px that falls off the whole-pixel grid.

## Identities

- h = S + 2I. m_c + g_c = I. The inline height is h_o = h − 2m_c = S + 2g_c. Menu rows and segments are items of h − 2d_c (26 at 14px with d_c = ¾q), so one item padded d_c is h. Checked: `checkIdentities()` in "identities hold at every density", with a mutated table that must fail.
- Text sits at T = 2I in a control, a menu row (d_c + (T − d_c)), a list row and a table's edge cell. One left edge: headings, captions, loose text, shapes and unframed marks (checkbox, radio, switch) all start on the content edge. Text inside a shape sits at T; a field label sits at T over its control's value, and so does a group caption over shapes that hold text (a wrapper padded T, `references/equations.md` › 4b). Checked: "one left edge" and "menu and listbox text sits at T".
- An icon of size a sits I + (S − a)/2 from the control edge. A label sits 2I in, or 2I + S after a leading icon. Built without wrappers: padding 2I at a text edge and I at an icon edge, an S-square icon box, a gap I. Checked: "controls pad by edge". A native select's caret: one `--caret-inset` for the slot and `padding-inline-end` (› 4).
- r(0) = 0, r(κ_s) = soft, r(1) = h/2. r is continuous and monotonic. Checked: "curvature passes through square, soft and pill" and "curvature is continuous, monotonic and never above h/2".
- For a card at d > 0 and κ_card > 0, R − d = min(r(κ_card), soft) (at κ_card 0 the card is square, R = 0): 2q at the standard preset's κ_card ½, so every card's content corner is 2q. Checked: "standard cards default to κ ½".
- Nesting at f: depth (1 − f)·d, inset e = f·d. A corner nested e in: 0 at e = 0, else clamp(R/2, max(R − e, e), R). Checked: "nesting keeps the parent curve", "nested corners floor at half".
- No radius is negative or larger than half its box. Checked: "chains never go negative at square".
- Mixed corners stay at or under h/2, or CSS scales them all and a small one goes square (`references/equations.md` › 5; runs › 7).
- Grid: N·w + (N − 1)·G + 2M = W. Checked: "grid columns fill the width exactly".
- Grid for several counts: margin = gutter = g·u, u = W / (U + 2g); n columns when n divides U + g (`--field`, `references/equations.md` › 8). Checked: "every listed count fills the field in whole units".
- Focus ring outer radius = r + o + w, with w ≥ 2px. A border leaves R − b and d − b inside. Checked: `checkIdentities()`, "focus ring", "focus ring meets its px floor" and "borders eat padding and radius".
- A target never shrinks the box: expansion = max(0, (T_hit − h)/2). Checked: "hit targets".
- Ladder: crisp h = 6n − 54 at n 12, 13, 14, 15, 17 and 19 (18 … 60), h = S + 2I. Checked: "ladder: crisp h = 6n − 54", with standard at 14 as the negative control.
- Crisp: at every n, I and g_c snap to whole px and S to even px, and depths and gaps snap to whole px. Radii may land on half px at odd q. Set `crisp: false` for exact q. Checked: "crisp: at 16px every padding, gap and height is a whole px".
- Lines and exact presets (› 21). Checked: "affine: every source line is derived" and "wholeness: affine, with unit presets as negative controls".
- Elevation: blur_k = β·y_k. Σα_k = B_α at every level and every L. α falls with k, so the contact layer is the darkest. Layer k_a sits at e.y·s. Inset: the same with B_i, lengths on ¼q. Checked: the five "elevation" tests and "inset elevation".
- Gaps: inside a padded container no gap exceeds its largest padding. Checked: "no gap exceeds its container's padding".
- Popup width (`popup.steps`): whole steps of h up to steps·h (12h in affine), then an ellipsis. `iconGap: 'mark'`: a mark k·a.sm stands k·I off its label. Checked: "popup width" and "icon gap scales with the mark".

## Strata

Four strata, each with its own constants and κ, read as axiom 9 says. Checked: "a stratum's Reads column names every symbol it takes from another stratum". `unit` (F, q, type, b) is shared input. A preset may give a stratum its own unit in `units`.

| Stratum | Members | Owns | Reads | Concentric chain |
|---|---|---|---|---|
| 1 controls | button, input, select, chip, marks, icons | q, I, S, h, κ_control | — | r → r − m_c → r − I |
| 2 collections | listbox, menu, segmented, flush list, table, inset list, toolbar | items h − 2d_c (menus, segments) in a d_c = ¾q inset; rows h with an r outline (lists, tables); κ_frame | h, r(κ), T | r_f = min(r, soft) → item r_f − d_c |
| 3 containers | card, dialog (1½d), popover (¾d), panel (a card at 2I) | d by density, κ_card, nesting, elevation | r(κ), content edge | R = d + min(r(κ_card), soft) → R − f·d |
| 4 layout | page, grid, region, section | M = 4I, G = M/2, columns, breakpoints; the flow gaps and section padding, in F | I, F, minimum card width | — |

A control in a card reads κ_control, never the card's R. Two strata share one chain only when their κ are equal. `derive.mjs` tags every length with its stratum; `--stratum <name>` prints one.

## Fitting a project

Follow `references/fit.md`: collect lengths (`scripts/collect.js` in the page, or tokens), run `scripts/fit.mjs`, check the result, report per stratum with the before/after canvas. `derive.mjs --preset fitted.json` runs the fitted preset.

Check a token reference page for the fitted system against its stylesheet, not by its totals: every declared token has exactly one row in its source group, no row names an undeclared token, the shown value matches the token resolved in every theme, the copied text is exactly `var(--name)`, and a component said to use a token reads differently at two values of it. `ui-kit-inspector` has a script for this if it is installed; without it, report what you did not check.

## Commands

Run from this folder. Done means all five are green.

- `node --test`: the identities, calculator, fitter, terms and generated blocks.
- `node scripts/docs.mjs --check`: the generated tables in `references/` match their sources (`docs.mjs` rewrites them).
- `node scripts/terms.mjs --check`: every symbol and role the scripts emit has one entry in `references/terms.json`, and no doc uses a phrase it bans (`avoidExact`).
- `node scripts/check-emit-browser.mjs`: `--emit css` in Chrome equals `derive()` (skips without it).
- `node scripts/check-narrow-panel.mjs`: the narrow-panel rules (› 14) in Chrome, with negative controls (skips without it).

## Files

Paths are relative to this file's folder. Run the calculator by its full path from any folder.

- `references/equations.md`: every equation, sections 1 to 21, worked at n = 14 in the standard preset (19 container ladder, 20 archetypes, 21 lines and exact presets). `references/lines.md`: every row as a line.
- `references/fit.md`: the strata, the lengths.json roles (a generated table), how the unit and κ are inferred, the report template, the canvas, and compact controls on a fixed page grid.
- `references/terms.json`: this skill's symbols and words, one meaning each, and the sibling skills' uses.
- `scripts/derive.mjs`: the calculator and its presets, asserted by `scripts/derive.test.mjs`.
- `references/dimensions.json`: the nine dimensions pages vary along (six named), with each archetype's mean. `node scripts/dimensions.mjs observed.json` places a page on them; `scripts/dimensions.test.mjs` checks it.
- `references/archetypes.json`: the archetypes as profiles (family, stance, bands, signature, dials) and each observable's meaning. `scripts/archetypes.mjs` scores a preset or values on them; `scripts/archetypes.test.mjs` checks them.
- `scripts/observe.js`: the in-page observer (63 of 72 observables); `scripts/observe.mjs` runs it in Playwright, adds nine and ranks the archetypes; `scripts/observe.test.mjs` checks its names.
- `scripts/conditions.mjs`: tries pages under the difficult conditions of `references/conditions.md`, reading each through `scripts/conditions.js`; `scripts/conditions.test.mjs` checks the first, `scripts/check-conditions-browser.mjs` (needs Playwright) both on real pages.
- `scripts/neighbours.mjs`: checks named pairs of parts under the same conditions, or proposes pairs, reading through `scripts/neighbours.js`; tested in `scripts/neighbours.test.mjs` and the browser check above.
- `scripts/rule.mjs`: computes sizes again from `ui-geometry.rule.json`, or proposes that file (`scripts/rule.test.mjs`).
- `scripts/kit-parity.test.mjs`: affine against `references/affine-kit.json`, and each theme preset against `references/affine-kit.<theme>.json` (`scripts/kit-fixture.mjs`), by `scripts/kit-map.mjs`.
- `scripts/fit.mjs`: the fitter (report, fitted preset, before/after page; `ROLES`, the length roles); `scripts/collect.js` collects lengths in the page; `scripts/fit.test.mjs` tests the fitter, `scripts/check-fit-browser.mjs` (needs Playwright) both on rendered controls.
