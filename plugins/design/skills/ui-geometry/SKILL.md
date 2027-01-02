---
name: ui-geometry
description: Derive or fit every length of a UI (heights, radii, type scale, grids, shadows) from one font size and unit; NOT colour (ui-colors). Also fits an existing project's components to a system, and tries a page narrow, low and with large text. NOT for paint (ui-materials), the showcase canvas (ui-showcase-bento), implementing components, typefaces or motion.
---

# UI geometry

Every length is a line a·n + b px. One input, the scope font size n in px, and four dials: density δ, curvature κ (one each for controls, frames, cards and panels), card depth d, and a preset. A unit preset makes each a multiple of one unit q, snapped to whole px by default (crisp); an exact preset gives each constant its own line and rounds nothing (› 21). Answer in symbols and multiples of q first, then px at n. The default preset is **affine**, exact (h = 4n − 26; q is 1px); held to `@affine-ui/tokens` 0.45.0 token for token in its three space tiers (› 21), with two of its themes as `affine-square-dense` and `affine-editorial`. The unit presets are **ladder** (q = ¾n − 6.75, h = 6n − 54) and **standard** (q = n/2 − 3, h = 32 at 14, alias `standard-32`), which the worked values in `references/equations.md` and the archetypes use. Every equation takes any preset's constants.

Contents: [Route](#route) · [Axioms](#axioms) · [Presets](#presets) · [Procedure](#procedure) · [Identities](#identities) · [Strata](#strata) · [Fitting a project](#fitting-a-project) · [Commands](#commands) · [Files](#files)

## Route

Use Node.js 22 or newer. Run commands here, replacing placeholders in angle brackets.

Read the relevant row. Paths are relative to this file.

| Question | Read | Load when |
|---|---|---|
| What is a length (h, r, a gap, a card corner) at n, density or κ? | `scripts/derive.mjs` (Procedure step 3), then `references/equations.md` at its section | Always for a number; read the section only to explain or extend it |
| What do a container's padding, gap and radius come to, inside out? | `node scripts/derive.mjs --n <n> --containers`, then Procedure step 2 for button ends. See `references/equations.md` › 19 | Laying out a card, menu, list, table, form, dialog or page |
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
4. **Frames.** A card's depth d moves `spacing.depthStep`·ΔI per density step (one q in standard: 3q, 4q, 5q), so cards grow with their contents. Use the padding column for popovers and dialogs. Their ¾d and 1½d captions describe standard. Affine uses I and h (7q and 38q at 16px). A panel of controls is a card at d = 2I. A page section shares the page edge and pads only above and below. Segmented hosts and control frames (menu, listbox) both pad d_c (affine m_c, standard ¾q before snapping) around items h − 2d_c, so one item plus its padding is exactly h.
5. **Curvature.** κ ∈ [0, 1] is set per dial: control, frame, card and panel (the `--kappa-*` flags). Layout has no curvature. Radii are concentric within a stratum, and the chain restarts at a stratum boundary.
6. **Spacing.** Use the gap table (`references/equations.md` › 7). In a card use the full padding d between groups, under a header and before actions, d/2 between blocks in a group. Use 2I between table columns, I under a group caption, 0 between joined parts. Read the Form row for field and label gaps.
7. **Floors.** Hit targets, the focus ring width (2px) and the reading measure are set in px and characters, not q. The geometry is checked against them, never scaled to fit them.
8. **Elevation.** A shadow is L layers in a geometric series. A level scales their lengths, never their alpha, so a higher level casts a wider halo, not a darker one. A recess takes the inset series, with its own L_i and B_i.
9. **Strata.** Controls, collections, containers and layout each own their constants. A stratum reads only the values its row of the Strata table names, all from strata below it, so each can be fitted, tuned or adopted alone.

## Presets

For **linked control spacing**, keep a project's explicit choice. Select `node scripts/derive.mjs --preset linked --n 16 --json` for new linked work. The control unit follows nominal height and the layout unit follows type and layout spacing. Compare two heights and two layout settings before judging a fit. See [settings and local overrides](references/presets.md#linked-profile), [equations §22](references/equations.md#22-linked-control-spacing-v1) and [measurement roles](references/fit.md#declared-linked-measurements). The legacy identities below apply to the full presets.

A preset fixes the constants; the equations never change. Every constant, with its meaning and the standard preset's value, is in `references/presets.md`.

An archetype is a profile, not a preset: the band its measured pages fall in, per observable (`references/archetypes.json`; `references/equations.md` › 20). A preset or a fitted page is scored by its distance outside the bands. Its `dials` give an n, a density and a κ inside the bands a preset can reach. Checked: "every archetype's dials hold the identities, land the control on whole px and put h/F inside its band".

To define another system, write a JSON file with any of the keys from `PRESETS.standard` in `scripts/derive.mjs`, plus `name`, `units`, `crisp`, `dials`, `popup`, `iconGap` or Affine's own keys (› 21); an Affine theme is `affineTheme(name, inputs)` (`references/presets.md`). Keys left out default to the standard preset. Any other key is refused with a "did you mean" (`validatePreset`; tested in `scripts/knowledge.test.mjs`).

## Procedure

1. With just n, keep the defaults (affine, default density, κ = 0.75, d = S). At 16px run `node scripts/derive.mjs --n 16 --containers` (q = 1px). Button h = 38q, r = 10q, card d = 24q, R = 19q, table row h = 38q, cell control = 24q.
2. Omit `--containers` for q, I, m_c, h and button ends. At 16px the shared text edge T = 14q applies to inputs and table edges. Override it on both sides of a text-only affine button with the full table's `button end` = 19q (h/2). Affine ignores density changes. Ladder and standard default to κ_card = ½ and d = 4q at default density.
3. Full table: `node scripts/derive.mjs --n <n>` (px). Options: `--preset <name-or-file.json>`, `--density <δ>`, `--kappa <κ>` (all strata) or `--kappa-<stratum> <κ>` (control, frame, card, panel), `--card <d>` in q, `--width <px> --columns <N>` for a grid, `--json` for data. Affine `--space product|content|brand` keeps n as product text size. `--viewport <px>` sets n from the fluid scale. `--dpr <x>` flags off-grid lengths. Add `--containers` for padding, gaps and radii (› 19). Use `--elevation all` for shadows or `--elevation inset` for recesses. See the script header for other flags.
4. Check that the identities below hold. Use only identities for the chosen preset.
5. Report a table with the columns symbol, expression, q, px. Flag any px that falls off the whole-pixel grid.

## Identities

- h = S + 2I. m_c + g_c = I. The inline height is h_o = h − 2m_c = S + 2g_c. Menu rows and segments are items of h − 2d_c (standard: 26 at 14px with d_c = ¾q), so one item padded d_c is h. Checked: `checkIdentities()` in "identities hold at every density", with a mutated table that must fail.
- Text sits at T = 2I in a text field, a menu row (d_c + (T − d_c)), a list row and a table's edge cell. One left edge: headings, captions, loose text, shapes and unframed marks (checkbox, radio, switch) all start on the content edge. A field label sits at T over its control's value, and so does a group caption over shapes that hold text (a wrapper padded T, `references/equations.md` › 4b). Checked: "one left edge" and "menu and listbox text sits at T".
- Use `button end` for an empty button end and `end cell` for an icon or chevron when listed (› 3). Otherwise pad a text edge 2I and an icon edge I, with an S-square icon box and gap I. The glyph starts at I + (S − a)/2 and the label follows at 2I + S. Checked: "controls pad by edge". A native select uses `--caret-inset` for both slot and `padding-inline-end` (› 4).
- r(0) = 0, r(κ_s) = soft, r(1) = h/2. r is continuous and monotonic. Checked: "curvature passes through square, soft and pill" and "curvature is continuous, monotonic and never above h/2".
- Affine card R = h/2 regardless of d. For a concentric card (standard or ladder) at d > 0 and κ_card > 0, R − d = min(r(κ_card), soft) (at κ_card 0 the card is square, R = 0): 2q at the standard preset's κ_card ½, so its content corner is 2q. Checked: "standard cards default to κ ½".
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
| 2 collections | listbox, menu, segmented, flush list, table, inset list, toolbar | items h − 2d_c (menus, segments) in a d_c inset; rows h with an r outline (lists, tables); κ_frame | h, r(κ), T | r_f = min(r, soft) → item r_f − d_c |
| 3 containers | card, dialog, popover, panel (a card at 2I) | d by density, κ_card, nesting, elevation | h, I, r(κ), content edge | affine R = h/2, concentric cards as in Identities |
| 4 layout | page, grid, region, section | margin M, gutter G, columns, breakpoints; the flow gaps and section padding, in F | I, F, minimum card width | none |

A control in a card reads κ_control, never the card's R. Two strata share one chain only when their κ are equal. `derive.mjs` tags every length with its stratum; `--stratum <name>` prints one.

## Fitting a project

Follow `references/fit.md`: collect lengths (`scripts/collect.js` in the page, or tokens), run `scripts/fit.mjs`, check the result, report per stratum with the before/after canvas. `derive.mjs --preset fitted.json` runs the fitted preset.

Check a token reference page for the fitted system against its stylesheet, not by its totals: every declared token has exactly one row in its source group, no row names an undeclared token, the shown value matches the token resolved in every theme, the copied text is exactly `var(--name)`, and a component said to use a token reads differently at two values of it. `ui-kit-inspector` has a script for this if it is installed; without it, report what you did not check.

## Commands

After editing the skill, run all five checks here.

- `node --test`: the identities, calculator, fitter, terms and generated blocks.
- `node scripts/docs.mjs --check`: the generated tables in `references/` match their sources (`docs.mjs` rewrites them).
- `node scripts/terms.mjs --check`: every symbol and role the scripts emit has one entry in `references/terms.json`, and no doc uses a phrase it bans (`avoidExact`).
- `node scripts/check-emit-browser.mjs`: `--emit css` in Chrome equals `derive()` (skips without it).
- `node scripts/check-narrow-panel.mjs`: the narrow-panel rules (› 14) in Chrome, with negative controls (skips without it).

## Files

The calculator also works by full path.

- `references/equations.md`: every equation, sections 1 to 21, worked at n = 14 in the standard preset (19 container ladder, 20 archetypes, 21 lines and exact presets). `references/lines.md`: every row as a line.
- `references/fit.md`: the strata, the lengths.json roles (a generated table), how the unit and κ are inferred, the report template, the canvas, and compact controls on a fixed page grid.
- `references/terms.json`: this skill's symbols and words, one meaning each, and the sibling skills' uses.
- `scripts/derive.mjs`: the calculator and its presets, asserted by `scripts/derive.test.mjs`.

For page dimensions, archetype scoring, observation, page checks, kit parity or fitting, see
[the scripts, data and tests for each task](references/tools.md).
