# Preset constants

Every constant a preset fixes, with the standard preset's value. The equations never change; a preset is these values (`PRESETS` in `scripts/derive.mjs`). **ladder** is standard on another unit, every other constant shared. **affine** gives most of them as lines in n with its reasons in `PRESETS.affine.reasons`; `scripts/derive.mjs --lines --preset affine` prints them.

| Constant | Meaning | standard |
|---|---|---|
| a_q, b_q | unit q = a_q·n + b_q (preset key `unit.a`, `unit.b`) | ½, −3 (q = 4px at 14); ladder ¾, −6.75 (q = 3.75px, h = 30 at 14) |
| I_δ | inset by density | 1 / 1.5 / 2 |
| g_c | control gutter | ½ |
| S | slot | 5 |
| soft, κ_s | radius at the soft anchor, and its κ | 3, ¾ |
| d_c, frame row | padding of menus, listboxes and segmented hosts (a number in q, g_c or m_c) and their item height (fit: h − 2d_c; m_c: S + 2m_c; h_o; h) | ¾, fit |
| card depths | card depth ladder | 0…9 |
| ℓ | level multipliers of I: composite, group, collection, panel (region band), page | ½, 1, 2, 2, 4 |
| flow | the gaps down a page section, in body sizes F: kicker, heading, paragraph, actions, note; section padding | 1, 1¼, 1¼, 2½, 1; 3¼ |
| icons | sm (tethered to the text size F), md, lg, full (= S) | F, 4, 4.5, 5 |
| type (m_t, k_t) | size F + m_t·q, line size + k_t·q | see `references/equations.md` |
| e.y, ρ, k_a, β, σ, θ | elevation: key offset, layer ratio, anchor layer, blur ratio, spread ratio, light angle | 1, 2, 2, 2, 0, 0° |
| L, λ, B_α | layers, alpha decay, alpha budget (light / dark) | 4, ¾, 0.19 / 0.45 |
| s | elevation levels: raised, popup, floating, modal | ½, 1, 1½, 2 |
| L_i, B_i | inset series (recesses): layers, budget; levels pressed, recessed, display | 2, 0.12 / 0.30; 1, 2, 3 |
| w, o | focus ring width and offset; w = max(minWidth, ½q), minWidth 2px; whole px when crisp | ½, ½ |
| T_hit | hit targets, pointer / touch (px) | 24 / 44 |
| b | border (px) | 1 |
| A_f, D_f, c_f, w̄ | font ascent, descent, cap height, average advance (em) | 0.969, 0.242, 0.727, 0.5 |
| fluid | n(W) endpoints, step, align | (360, 14) → (1440, 16), step 2 |
| units, dials | optional: a unit per stratum; default κ per stratum, card depth and density | dials: κ_card ½ |
| spacing | popover and dialog depth as ratios of d, nesting f | ¾, 1½, ½ |
| measure, aspects, avatars, ρ_s | characters per line, ratios, avatar ladder, icon stroke ratio | 45 / 66 / 75; 1:1 … 21:9; 4, 5, 6, 8, 10, 20; 3/32 |

## Affine's themes

**affine-square-dense** and **affine-editorial** are two of Affine's themes (`tokens/themes/` in affine-ui), built by `affineTheme(name, inputs)` from the theme inputs in `AFFINE_INPUTS`: the kit's own input names in camel case, each at its default. A theme names only what it moves, and every line of the affine preset that reads one is rebuilt, so the page margin, dialog padding and type roles follow as the kit's do. M is floored at the border, so each multiple of M carries that floor, and each multiple of H the line S + 2b under it. `scripts/kit-parity.test.mjs` holds each to the package's build of that theme (`references/affine-kit.<id>.json`, written by `node scripts/kit-fixture.mjs <package> --theme <id>`) at 10 to 22px in the three tiers.

| Input | Meaning | affine | square-dense | editorial |
|---|---|---|---|---|
| marginOffset | M = S − F + offset, never under b | −1 (M = F − 9) | −3 | |
| radiusSlope, radiusOffset | r = slope·F + offset, never under 0 | 1, −6 | 0, 0 | 0, 3 |
| surfaceShare, cornerFactor | a surface's corner share·H; a dialog's adds corner·M | ½, 1 | 0, 0 | 0, |
| rowGapFactor, fieldGapFactor, groupGapFactor | between controls side by side (×M, never under 4px), label to control (×M), between fields (×H) | 2, 1, ½ | 1, , | , , 1 |
| surfaceFactor, dialogFactor, regionFactor, pageFactor | card padding (×S), dialog padding (×H), sidebar padding (×S), page margin and the gap between surfaces (×H) | 1, 1, 1, 1 | ½, ½, ½, ½ | 1½, , , 1½ |
| titleStep, subheadingOffset, headingOffset, displayOffset, roleGap | title F + step; sub-heading and heading S + offset; display 2S + offset; least gap between roles from title up (display twice it) | 2, −2, 0, −10, 2 | | 4, 2, 6, 0, 4 |
| tiersContent, tiersBrand, tiersContentText, tiersBrandText | the space tiers' factors and text steps | 1½, 2, 2, 4 | | 2, 3, 4, |
| endCellShare, endEmptyShare | a button's icon end and empty end (×H) | 1, ½ | | , 1 |

Colour, material, faces and a label's case and tracking are the theme's too, but not lengths, so not here. The colour-only themes (Mauve and Violet, Sage and Teal) change no length; Soft and Roomy and Glass are not carried yet. Under affine-editorial, the four corner rows nested in its 3px corner (r_o, r_s, r_row and the hosted ring radius) bend at 10 and 11px: `--emit` writes them as clamp(r/2, max(r − M, M), r) through `var()` of the rows they read, so they hold at every n, and `scripts/check-emit-browser.mjs` checks the preset like the others.

## Linked profile

Select `--preset linked` for new linked work. With no profile request preserve the project's preset or use the CLI default `affine`. This profile has its own 20 spacing and type rows, separate from the full preset tables. See [equations §22](equations.md#22-linked-control-spacing-v1).

`LINKED_DEFAULTS` in `scripts/derive.mjs` uses 16px, 8 steps, standard layout, a 1px border and linked corners and ends. Save `{"profile":"linked","linked":{"heightSteps":10,"layoutFactor":1.25}}` and pass its path to `--preset`. `--linked` accepts a JSON object overriding individual saved settings. `--n` wins over `bodyPx`.

- `bodyPx` (positive), `heightSteps`, `layoutFactor` (choices in §22), `borderPx` (0, 1 or 2).
- `corner` (`linked`, `square`, `pill`), `radiusUnits` (linked corner only), `textPadding` (`linked` or `thirds`).
- `sidePaddingUnits` (linked text ends only), `iconPaddingUnits`, `partGapUnits` (nonnegative). `partGapBasis` uses `control` by default. Choose `step` to pin the part gap to text steps.

Run `node scripts/derive.mjs --preset linked --linked '{"heightSteps":10,"partGapUnits":3}' --json` for a 40px control with 10px padding and a 15px part gap. Replace `--json` with `--emit css --scope F` for rules on `:root, [data-scope]`. Put `data-scope` on each region or individual control changing `--control-height-steps`, `--layout-factor` or another multiplier. CSS substitutes variables where declared, so that element must re-declare dependent roles. Remove a local multiplier to inherit the parent again.
