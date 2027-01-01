#!/usr/bin/env node
// Generated copy of plugins/design/skills/ui-geometry/scripts/derive.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// UI geometry calculator. Self-contained: a preset holds every constant, the equations are generic.
//   node derive.mjs --n 16 --density loose --kappa 0.5 [--kappa-card 1] [--card 4] [--width 1280 --columns 12]
//                   [--preset affine (default) | ladder | standard | ./my-preset.json] [--json]
//   node derive.mjs --elevation popup|raised|floating|modal|all|<s> [--layers 5] [--scheme light|dark] [--n 14]
//   node derive.mjs --elevation inset-pressed|inset-recessed|inset-display|inset [--layers 3] [--scheme dark]   (the inset series for recesses)
//   node derive.mjs --viewport 1024 [--dpr 2]   (n from the fluid scale; lengths off the device grid are listed)
//   node derive.mjs --stratum controls|collections|containers|layout   (one stratum, with the shared unit)
//   node derive.mjs --space product|content|brand [--n 14]   (a space tier of affine: n is the product text size; with --emit, lines in the tier's own font size)
//   node derive.mjs --containers [--card 4 --popover 3 --dialog 6 --nest 0.5]   (padding, gap, radius for every container; popover and dialog default to ¾d and 1½d)
//   node derive.mjs --field 58 --gutter 2 --width 1440 [--dpr 2] [--max-columns 12]   (a grid for several column counts, in units u)
//   node derive.mjs --lines [--preset affine]   (adds each length's line a·n + b)
//   node derive.mjs --whole [--preset affine] [--from 10 --to 24]   (where each length is whole px with nothing snapped; exit 1 on a fractional row the preset does not name)
//   node derive.mjs --emit css|json [--preset affine]   (custom properties, each a line in the font size, with an exact em fallback)
//   node derive.mjs --emit css --scope F [--scope-selector ':root, [data-scope]']   (each line in var(--F), a registered length each scope sets to its 1em)
// Prints every length of a scope as a multiple of the unit q and in px. Every length is a line in n; --lines prints it.
// Under the default preset, affine, q is one px, so the q column and --card <d> are px; a caller that needs the earlier
// answers names its preset (--preset ladder).

import { readFileSync, realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

/** A preset is the whole parameter set. Every length in it is in q. */
export const PRESETS = {
  standard: {
    unit: { a: 0.5, b: -3, nMin: 12 },          // q = a·n + b px
    inset: { compact: 1, default: 1.5, loose: 2 }, // I by density
    gutter: 0.5,                                  // g_c, fixed
    slot: 5,                                      // S
    softAnchor: 0.75,                             // κ at which r = soft
    soft: 3,                                      // r at the soft anchor
    frameDepth: 0.75,                             // d_c, the padding of menus, listboxes and segmented hosts: a number in q, 'g_c' or 'm_c'
    frameRow: 'fit',                              // their items: 'fit' (h − 2d_c, so one item plus its padding is h), 'm_c' (S + 2m_c), 'h_o' (S + 2g_c) or 'h'
    cardDepths: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    nest: [0, 0.25, 0.5, 0.75, 1],
    levels: { composite: 0.5, group: 1, collection: 2, panel: 2, page: 4 },  // region band 2I, page margin M = 4I. page may also be { narrow, base, wide }: a margin that steps with the page's width
    marginSteps: [600, 1000],                     // px, not q: the page widths at which a stepped page margin changes from narrow to base and from base to wide
    rhythm: 'formula',                            // 'formula': a role's line is its own s_t + k_t·q; 'line': the body line is a vertical module, and lines, gaps, control boxes and rows are multiples of half of it
    cardRadius: 'concentric',                     // 'concentric': a padded card's corner is d + min(r(κ_card), soft); 'control': every card, nested card and panel takes r(κ_control); 'level' and 'surface': see equations.md › 21
    // The flow of a page, in F (the body size), not q: the gaps between a kicker, a heading, paragraphs, actions and a note, and a page section's padding above and below.
    flow: { kicker: 1, heading: 1.25, paragraph: 1.25, actions: 2.5, note: 1, section: 3.25 },
    levelGutterCap: 2,
    columnMin: 40,
    icons: { sm: 'F', md: 4, lg: 4.5, full: 5 },   // sm is tethered to the text size F = n; md and lg sit on the q ladder; full = S
    marks: { checkRadius: 1, switchWidth: 7, badgeDot: 2 },  // box = icon md; switch height = icon md
    tracks: { track: 1, meter: 2, sliderMin: 10 },
    widths: { tooltip: 60, popover: 80, dialog: 120, rail: 56, panel: 72, measure: 160 },
    viewportMargin: 4,
    elevation: {
      ey: 1,            // e.y: the key offset, in q, at level scale 1
      ratio: 2,         // ρ: each layer's offset is ρ times the one before
      anchor: 2,        // k_a: the layer whose offset is e.y·s
      blur: 2,          // β: blur = β · offset
      spread: 0,        // σ: spread = −σ · offset (tightens the penumbra under the surface)
      angle: 0,         // θ in degrees from vertical: x = y · tan θ
      layers: 4,        // L
      decay: 0.75,      // λ: each layer's alpha is λ times the one before
      budget: { light: 0.19, dark: 0.45 },  // B_α: the alphas sum to this, whatever the level
      levels: { raised: 0.5, popup: 1, floating: 1.5, modal: 2 },  // s
      // inset series for recesses: the same e.y, ρ, k_a, β, σ, θ and λ; its own L, budget B_i and levels (whole s keeps every length on ¼q)
      inset: { layers: 2, budget: { light: 0.12, dark: 0.3 }, levels: { pressed: 1, recessed: 2, display: 3 } },
    },
    focus: { width: 0.5, offset: 0.5, minWidth: 2 }, // ring w and offset o, in q; minWidth, in px, is w's floor (an accessibility floor, as T_hit)
    targets: { pointer: 24, touch: 44 },            // minimum hit target T_hit, in px (an accessibility floor, not a multiple of q)
    border: { width: 1 },                            // b, in device-independent px
    font: { ascent: 0.96875, descent: 0.2421875, cap: 0.727, charWidth: 0.5 },  // em fractions (Inter-like)
    fluid: { w1: 360, n1: 14, w2: 1440, n2: 16, step: 2 },  // n(W): linear, clamped, rounded to step (2 keeps q whole; 0 = continuous)
    measure: { min: 45, ideal: 66, max: 75 },        // characters per line
    aspects: { square: [1, 1], photo: [4, 3], classic: [3, 2], video: [16, 9], cinema: [21, 9] },
    avatars: { xs: 4, sm: 5, md: 6, lg: 8, xl: 10, xxl: 20 },  // a.md, S, h_o, h, 2S, 4S
    iconStroke: { ratio: 0.09375, min: 1 },          // stroke = max(min px, ratio · a): 1.5px at 16px
    spacing: { popoverRatio: 0.75, dialogRatio: 1.5, nest: 0.5, depthStep: 2 },  // depthStep: card depth moves 2·ΔI per density step (3q / 4q / 5q)  // popover and dialog depths as ratios of the card depth d (snapped to ½q), nest is f
    dials: { kappa: { card: 0.5 } },                  // default κ per stratum where it differs from κ_s: cards ½, so R = d + 2q
    type: {
      'display-lg': [12.5, 1], 'display-md': [8.5, 1], 'display-sm': [5.5, 1],
      'heading-lg': [4, 1.5], 'heading-md': [2.5, 1.5], 'heading-sm': [1.5, 1.5],
      'title-lg': [0.75, 1], 'title-md': [0.25, 1], 'title-sm': [0, 1],
      'body-lg': [0.5, 1.5], 'body-md': [0, 1.5], 'body-sm': [-0.25, 1.5],
      label: [-0.5, 1], 'kicker-lg': [0, 0.5], 'kicker-md': [-0.5, 0.5], 'kicker-sm': [-1, 0.5], code: [-0.25, 1.5],
    },
  },
}

// The ladder preset (the default answer from 2026-11-18 until affine took its place): the standard preset on the unit q = ¾n − 6.75, so h = 8q =
// 6n − 54: 30px controls at n 14 (24 at 13, 36 at 15, 48 at 17, 60 at 19), from a measured product kit's size
// ladder. Every other constant is the standard preset's; 'standard' keeps h = 32 at 14 (alias 'standard-32').
PRESETS.ladder = { ...PRESETS.standard, name: 'ladder', unit: { a: 0.75, b: -6.75, nMin: 12 } }
PRESETS['standard-32'] = PRESETS.standard
// The affine preset: an exact system. Every constant is a line in n with its own slope and offset, so no one unit q
// holds them (S = 2n − 8 and I = n − 9 share no factor); the unit is one px and nothing is rounded. The lines listed in
// `source` are a measured kit's own (Affine UI, a light-DOM component kit whose every length is a line in its scope's
// font size), first fitted at @affine-ui/tokens 0.43.0 with `fit.mjs --lines`; at 0.45.0 kit-parity.test.mjs holds every
// mapped token of the package to its row at 10 to 22px in its three space tiers. The rest are the nearest expression of
// the standard preset's rows in the same lines and are not that kit's.
// Density is not a dial here: a denser or looser region is a scope with another n, so the three insets are one line.
const ln = (a, b, more) => ({ a, b, ...more })
PRESETS.affine = {
  ...PRESETS.standard, name: 'affine', exact: true, crisp: false,
  unit: { a: 0, b: 1, nMin: 10 },
  slot: ln(2, -8),
  inset: { compact: ln(1, -9), default: ln(1, -9), loose: ln(1, -9) },
  gutter: 0,
  soft: ln(1, -6),
  frameDepth: 'm_c', frameRow: 'fit',
  cardRadius: 'surface',
  popup: { steps: 12 },
  iconGap: 'mark',
  cardDepths: [0, { name: 'inset', ...ln(1, -9) }, { name: 'text-edge', ...ln(2, -18) }, { name: 'slot', ...ln(2, -8) }, { name: 'control', ...ln(4, -26) }],
  levels: { composite: 0.5, group: 1, collection: 2, panel: ln(2, -8), page: ln(4, -26) },
  levelGutterCap: ln(2, -18),
  columnMin: ln(8, 48),
  flow: { kicker: 1, heading: 1, paragraph: 1, actions: 2, note: 1, section: 3 },
  icons: { sm: 'F', md: ln(1.5, -4), lg: ln(2, -8), full: ln(2, -8) },
  marks: { checkRadius: ln(0.375, -1), switchWidth: ln(3, -12), badgeDot: ln(1, -9), sizes: { corner: 0.25, switchInset: 4, rangeThumb: 0.5, rangeCut: 8, rangeParts: 3 } },
  tracks: { track: ln(0.5, -4, { min: 1 }), meter: ln(1, -8, { min: 2 }), sliderMin: ln(8, -42), thumbFloor: 2 },
  widths: { tooltip: ln(16, 16), popover: ln(24, -16), dialog: ln(32, 32), rail: ln(8, -42), panel: ln(16, 16), measure: ln(44, 0), header: ln(6, -34) },
  viewportMargin: ln(2, -8),
  focus: { width: 2, offset: 0, minWidth: 2 },
  avatars: { xs: ln(1.5, -4), sm: ln(2, -8), md: ln(3, -17), lg: ln(4, -26), xl: ln(4, -16), xxl: ln(8, -32) },
  spacing: { ...PRESETS.standard.spacing, fieldGap: ln(1, -9), popover: ln(1, -9), dialog: ln(4, -26), groupGap: ln(2, -13), rowGap: ln(2, -18, { min: 4 }), surfaceGap: ln(4, -26) },
  grid: { gutter: ln(2, -18), inset: ln(1, -9), columns: 12, compactFloor: 0.5 },
  // A button's two ends as shares of h (Affine D85): one that holds an icon or a chevron, and an empty one. A multiple of
  // 0.5 keeps either whole, since h is even.
  ends: { cell: 1, empty: 0.5 },
  dials: { cardDepth: ln(2, -8) },
  // Six roles, each at three columns: sm and lg are the whole scale read at text 2px smaller and larger (f = n ∓ 2), so
  // roles keep their order in every column. Label f − 2, body f, title f + 2, sub-heading S(f) − 2, heading S(f), display
  // 2·S(f) − 10, with S(f) = 2f − 8; every line one leading S − F = n − 8 above its size. typeOrder floors them (Affine).
  type: {
    'label-sm': [ln(1, -4, { min: 9 }), ln(1, -8)], 'label-md': [ln(1, -2, { min: 9 }), ln(1, -8)], 'label-lg': [ln(1, 0), ln(1, -8)],
    'body-sm': [ln(1, -2, { min: 9 }), ln(1, -8)], 'body-md': [ln(1, 0), ln(1, -8)], 'body-lg': [ln(1, 2), ln(1, -8)],
    'title-sm': [ln(1, 0), ln(1, -8)], 'title-md': [ln(1, 2), ln(1, -8)], 'title-lg': [ln(1, 4), ln(1, -8)],
    'subheading-sm': [ln(2, -14), ln(1, -8)], 'subheading-md': [ln(2, -10), ln(1, -8)], 'subheading-lg': [ln(2, -6), ln(1, -8)],
    'heading-sm': [ln(2, -12), ln(1, -8)], 'heading-md': [ln(2, -8), ln(1, -8)], 'heading-lg': [ln(2, -4), ln(1, -8)],
    'display-sm': [ln(4, -34), ln(1, -8)], 'display-md': [ln(4, -26), ln(1, -8)], 'display-lg': [ln(4, -18), ln(1, -8)],
    // Not the kit's roles: the skill's own, on the label scale.
    'kicker-lg': [ln(1, 0), ln(1, -8)], 'kicker-md': [ln(1, -2, { min: 9 }), ln(1, -8)], 'kicker-sm': [ln(1, -4, { min: 9 }), ln(1, -8)], code: [ln(1, -2, { min: 9 }), ln(1, -8)],
  },
  typeOrder: { roles: ['label', 'body', 'title', 'subheading', 'heading', 'display'], columns: ['sm', 'md', 'lg'], from: 'title', gap: 2, displayGap: 4, floor: 9 },
  // Affine's space tiers: a tier sets its text this much larger than product and multiplies the space at the page and
  // between sections (factor), and by half inside a surface or a dialog (never under 1); display is the one type role it
  // multiplies. Read through derive({ space }) or --space; product is the default.
  spaceTiers: { product: { text: 0, factor: 1 }, content: { text: 2, factor: 1.5 }, brand: { text: 4, factor: 2 } },
  // Why each input is what it is. A constant with no reason here is derived from these or inherited from standard.
  reasons: {
    slot: 'S = 2n − 8: the slot grows two px per px of text, and the offset makes the control inset zero at 10px text',
    inset: 'I = n − 9: S − n − 1, so h = S + 2I = 4n − 26; one line for every density, since a denser region is a scope with a smaller n',
    gutter: '0: a hosted control is the slot itself (h_o = S), and its corner is r set in by I: clamp(r/2, max(r − I, I), r), I from n 12',
    soft: 'r = n − 6 at the soft anchor: one px of radius per px of text, capped at a pill',
    cardRadius: "'surface': a card, popover or panel corner is h/2 and a dialog's h/2 + I, not with the padding (Affine D89); a nested card is one level in, r",
    frameDepth: "d_c = m_c = I, border included; inside the border it is d_c − b = n − 10, the kit's list padding (Affine D112: I = M − B)",
    spacing: 'the field gap I; fields sit h/2 apart (groupGap, Affine levels-group-gap); a button pads an empty end h/2 (buttonEnd, Affine D112), a text control keeps T = 2I; controls side by side sit 2I apart, never under 4px (rowGap, Affine control-row-gap); surfaces on a page sit h apart, the page margin (surfaceGap, Affine page-factor)',
    popup: 'a menu or listbox is a whole number of steps of h wide, at most 12h; past it an item ends in an ellipsis (Affine D59, D67): the one length the kit rounds',
    iconGap: "'mark': a mark k times the small icon stands k·I off its label, so an alert's 2·a.sm icon sits 2I off its text (Affine D116)",
    levels: 'the page margin M = h (4n − 26), a factor of the control height',
    focus: 'a 2px ring at no offset: the ring touches the control, so it needs no room of its own beyond its width',
    grid: 'twelve columns with no gap; what sits on them pads itself by the column inset, half the 2I gutter, so nothing needs a negative margin',
  },
  // The rows that are not whole px at every n, each accepted by name: the medium icon and mark (a blend, 1.5n − 4) with its halves and quarters, and half and quarter depths.
  fractional: ['controls.control.d', 'controls.icon.a.md-offset', 'controls.mark.choice-label', 'controls.mark.checkbox-radius', 'controls.mark.radio-dot', 'containers.frame.composite-inset', 'controls.icon.a.sm-offset', 'controls.icon.a.md', 'controls.mark.checkbox-box', 'controls.mark.radio-box', 'controls.mark.switch-thumb', 'controls.track.progress-slider-track', 'controls.track.slider-thumb', 'containers.frame.nest-f-0.25-depth', 'containers.frame.nest-f-0.75-depth', 'containers.gap.separate-rows-card-d',
    'controls.mark.mark-radius.sm', 'controls.mark.range-thumb.sm', 'controls.mark.range-track.sm', 'controls.mark.mark.md', 'controls.mark.mark-radius.md', 'controls.mark.switch-thumb.md', 'controls.mark.range-thumb.md', 'controls.mark.range-track.md', 'controls.mark.mark-radius.lg', 'controls.mark.range-track.lg'],
  // The rows a measured kit states as its own lines (row id → line). scripts/derive.test.mjs holds the calculator to them.
  source: {
    'controls.control.s': [2, -8], 'controls.control.i': [1, -9], 'controls.control.h': [4, -26], 'controls.control.h_o': [2, -8], 'controls.control.t': [2, -18],
    'controls.icon.a.sm': [1, 0], 'controls.icon.a.md': [1.5, -4], 'controls.icon.a.lg': [2, -8],
    // r_s: I from n 12 under the nested floor (Affine D167, decided 2026-12-11), as 0.45.0 ships it (--radius-nested).
    'controls.curvature.r': [1, -6], 'controls.curvature.r_s': [1, -9],
    'controls.mark.switch-track': [3, -12], 'controls.mark.switch-thumb': [1.5, -8], 'controls.mark.checkbox-radius': [0.375, -1],
    'controls.mark.mark.sm': [1, 0], 'controls.mark.mark.md': [1.5, -4], 'controls.mark.mark.lg': [2, -8],
    'controls.mark.mark-radius.sm': [0.25, 0], 'controls.mark.mark-radius.md': [0.375, -1], 'controls.mark.mark-radius.lg': [0.5, -2],
    'controls.mark.switch-track.sm': [2, -4], 'controls.mark.switch-track.md': [3, -12], 'controls.mark.switch-track.lg': [4, -20],
    'controls.mark.switch-thumb.sm': [1, -4], 'controls.mark.switch-thumb.md': [1.5, -8], 'controls.mark.switch-thumb.lg': [2, -12],
    'controls.mark.range-thumb.sm': [0.5, 0], 'controls.mark.range-thumb.md': [0.75, -2], 'controls.mark.range-thumb.lg': [1, -4],
    'controls.mark.range-track.sm': [1 / 3, -8 / 3], 'controls.mark.range-track.md': [0.5, -4], 'controls.mark.range-track.lg': [2 / 3, -16 / 3],
    'layout.width.header': [6, -34], 'layout.width.docking-width': [68, -36],
    'containers.curvature.r-card-slot': [2, -13], 'containers.curvature.r-dialog': [3, -22],
    // 0.43.0: list padding inside the border, a button's empty end, the gap between fields, popup steps, the large mark's gap, the page margin.
    'collections.border.d_c-inner-padding': [1, -10], 'controls.control.button-end': [2, -13], 'containers.gap.between-form-fields': [2, -13],
    'collections.width.popup-step': [4, -26], 'collections.width.popup-cap': [48, -312], 'controls.icon.mark-2-a.sm-label': [2, -18], 'layout.grid.m': [4, -26],
    // control row gap 2M with its 4px floor (a third entry is a floor in px), and the gap between surfaces H.
    'controls.gap.grouped': [2, -18, 4], 'layout.gap.card': [4, -26],
    'containers.frame.dialog-inset': [4, -26], 'containers.frame.page-inset': [4, -26], 'containers.frame.panel-inset': [2, -8],
    'containers.gap.label-control-control-help': [1, -9],
    'containers.width.rail': [8, -42], 'containers.width.panel': [16, 16], 'layout.width.measure': [44, 0],
    'layout.grid.g': [2, -18], 'layout.grid.column-inset': [1, -9],
    'unit.type.label-md': [1, -2], 'unit.type.body-md': [1, 0], 'unit.type.title-md': [1, 2], 'unit.type.subheading-md': [2, -10], 'unit.type.heading-md': [2, -8], 'unit.type.display-md': [4, -26],
    'unit.type.body-md-line': [2, -8], 'unit.type.leading': [1, -8],
  },
}

/**
 * Affine's theme inputs (tokens/themes in affine-ui, D75): the kit's own names in camel case, each at its default. A
 * theme names only what it moves; affineTheme() rebuilds every line of the affine preset that reads one, so a theme's
 * page margin, dialog padding or type roles follow from its inputs as the kit's do. Lengths in px, factors and shares
 * as multiples. Not geometry, so not here: colour, material, faces, a label's case and tracking.
 */
export const AFFINE_INPUTS = {
  marginOffset: -1, // M = S − F + marginOffset, never under the border
  radiusSlope: 1, radiusOffset: -6, // r = slope·F + offset, never under 0
  surfaceShare: 0.5, cornerFactor: 1, // a surface's corner share·H; a dialog's adds corner·M
  rowGapFactor: 2, fieldGapFactor: 1, groupGapFactor: 0.5, // ×M, ×M, ×H
  surfaceFactor: 1, dialogFactor: 1, regionFactor: 1, pageFactor: 1, // ×S, ×H, ×S, ×H
  titleStep: 2, subheadingOffset: -2, headingOffset: 0, displayOffset: -10, roleGap: 2, // title F + step; S + offsets; display 2S + offset
  tiersContent: 1.5, tiersBrand: 2, tiersContentText: 2, tiersBrandText: 4,
  endCellShare: 1, endEmptyShare: 0.5, // ×H
}

/**
 * An affine preset under theme inputs (AFFINE_INPUTS, any subset): every line that reads one, rebuilt. M is floored at
 * the border b = 1, so each multiple of M carries that floor and each multiple of H the line S + 2b under it (`over`).
 */
export function affineTheme(name, inputs = {}, why = {}) {
  const bad = Object.keys(inputs).filter((k) => !(k in AFFINE_INPUTS))
  if (bad.length) throw new Error(`${name}: unknown theme input${bad.length > 1 ? 's' : ''} ${bad.join(', ')}; known: ${Object.keys(AFFINE_INPUTS).join(', ')}`)
  const v = { ...AFFINE_INPUTS, ...inputs }, A = PRESETS.affine, m0 = v.marginOffset - 8
  const M = ln(1, m0, { min: 1 })
  const kM = (k, floor = k) => ln(k, k * m0, { min: floor })
  const kH = (k) => ln(4 * k, k * (2 * m0 - 8), { over: [ln(2 * k, -6 * k)] })
  const kS = (k) => ln(2 * k, -8 * k)
  const plusS = (L, k) => ({ ...L, a: L.a + 2 * k, b: L.b - 8 * k, ...(L.over ? { over: L.over.map((o) => ({ ...o, a: o.a + 2 * k, b: o.b - 8 * k })) } : {}) })
  const type = {}
  for (const [col, c] of [['sm', -2], ['md', 0], ['lg', 2]]) {
    const lead = ln(1, -8), f9 = c < 0 ? { min: 9 } : {}
    type[`label-${col}`] = [ln(1, c - 2, c <= 0 ? { min: 9 } : {}), lead]
    type[`body-${col}`] = [ln(1, c, f9), lead]
    type[`title-${col}`] = [ln(1, c + v.titleStep), lead]
    type[`subheading-${col}`] = [ln(2, 2 * c - 8 + v.subheadingOffset), lead]
    type[`heading-${col}`] = [ln(2, 2 * c - 8 + v.headingOffset), lead]
    type[`display-${col}`] = [ln(4, 4 * c - 16 + v.displayOffset), lead]
  }
  for (const id of ['kicker-lg', 'kicker-md', 'kicker-sm', 'code']) type[id] = A.type[id]
  return {
    ...A, name, inputs: v,
    inset: { compact: M, default: M, loose: M },
    soft: ln(v.radiusSlope, v.radiusOffset, { min: 0 }),
    surfaceRadius: { share: v.surfaceShare, corner: v.cornerFactor },
    cardDepths: [0, { name: 'inset', ...M }, { name: 'text-edge', ...kM(2) }, { name: 'slot', ...kS(1) }, { name: 'control', ...kH(1) }],
    levels: { ...A.levels, panel: kS(v.regionFactor), page: kH(v.pageFactor) },
    levelGutterCap: kM(2),
    widths: { ...A.widths, rail: plusS(kH(1), 2), header: plusS(kH(1), 1) },
    spacing: { ...A.spacing, fieldGap: kM(v.fieldGapFactor), popover: M, dialog: kH(v.dialogFactor), groupGap: kH(v.groupGapFactor), rowGap: kM(v.rowGapFactor, 4), surfaceGap: kH(v.pageFactor) },
    grid: { ...A.grid, gutter: kM(2), inset: M },
    dials: { ...A.dials, cardDepth: kS(v.surfaceFactor) },
    type, typeOrder: { ...A.typeOrder, gap: v.roleGap, displayGap: 2 * v.roleGap },
    spaceTiers: { product: { text: 0, factor: 1 }, content: { text: v.tiersContentText, factor: v.tiersContent }, brand: { text: v.tiersBrandText, factor: v.tiersBrand } },
    ends: { cell: v.endCellShare, empty: v.endEmptyShare },
    reasons: { ...why }, source: {},
  }
}

// Two of Affine's themes, as their theme files set them (affine-ui tokens/themes; the parity test holds each to the
// package's build of it). The colour-only themes change no length; Soft and Roomy and Glass are not carried yet.
PRESETS['affine-square-dense'] = affineTheme('affine-square-dense', {
  marginOffset: -3, radiusSlope: 0, radiusOffset: 0, surfaceShare: 0, cornerFactor: 0, rowGapFactor: 1,
  surfaceFactor: 0.5, dialogFactor: 0.5, regionFactor: 0.5, pageFactor: 0.5,
}, { theme: 'Square and Dense (D81, D92): square controls, cards and dialogs, M = F − 11, controls one margin apart, half the padding of a card, a dialog, a sidebar and the page' })
PRESETS['affine-editorial'] = affineTheme('affine-editorial', {
  radiusSlope: 0, radiusOffset: 3, surfaceShare: 0, titleStep: 4, subheadingOffset: 2, headingOffset: 6, displayOffset: 0, roleGap: 4,
  tiersContent: 2, tiersBrand: 3, tiersContentText: 4, groupGapFactor: 1, pageFactor: 1.5, surfaceFactor: 1.5, endEmptyShare: 1,
}, { theme: 'Editorial (D76, D81, D94): a 3px corner, square cards, the type roles pushed apart (title F + 4, heading S + 6, display 2S, 4px between roles), content and brand tiers of 2 and 3 with content text +4, a whole H between fields, 1.5H page margin, 1.5S card padding, a whole H at an empty button end' })

/** The preset an answer uses when none is named. */
export const DEFAULT_PRESET = 'affine'

// Linked spacing v1 describes controls separately from the four-stratum presets.
// peer-copies distributes this calculator unchanged to browsers and kits.
export const LINKED_DEFAULTS = Object.freeze({
  bodyPx: 16, heightSteps: 8, layoutFactor: 1, borderPx: 1, corner: 'linked', textPadding: 'linked',
  partGapBasis: 'control', partGapUnits: 2, sidePaddingUnits: 2, iconPaddingUnits: 2, radiusUnits: 1.5,
})
const LINKED_CHOICES = {
  heightSteps: [6, 7, 8, 9, 10, 12], layoutFactor: [0.75, 1, 1.25], borderPx: [0, 1, 2],
  corner: ['linked', 'square', 'pill'], textPadding: ['linked', 'thirds'], partGapBasis: ['control', 'step'],
}

export function linkedInputs(inputs = {}) {
  if (!inputs || typeof inputs !== 'object' || Array.isArray(inputs)) throw new Error('linked inputs must be an object')
  const values = { ...LINKED_DEFAULTS, ...inputs }
  for (const [key, value] of Object.entries(values)) {
    if (!Object.hasOwn(LINKED_DEFAULTS, key)) throw new Error(`unknown linked input "${key}"`)
    const choices = LINKED_CHOICES[key]
    if (choices) {
      if (!choices.includes(value)) throw new Error(`${key} must be one of ${choices.join(', ')}`)
    } else if (!Number.isFinite(value) || value < 0 || (key === 'bodyPx' && value === 0)) {
      throw new Error(`${key} must be finite and ${key === 'bodyPx' ? 'positive' : 'nonnegative'}`)
    }
  }
  return values
}

/** Each role has a measured length and a live CSS expression. Unitless line heights have a px probe. */
function linkedRows(inputs, font = '1em') {
  const p = linkedInputs(inputs), rows = []
  let stratum = 'unit'
  const add = (symbol, name, px, expr, css = `calc(${expr})`) => {
    if (!Number.isFinite(px)) throw new Error(`${symbol} exceeded the range of finite lengths`)
    const row = { profile: 'linked', id: `linked.${symbol}`, symbol, stratum, group: 'linked', name: '--' + name, px, expr, css }
    rows.push(row)
    return row
  }
  const scale = (key, name, base, factor, dial) =>
    add(key, name, base.px * factor, `var(${base.name}) * ${dial ? `var(--${dial}, ${factor})` : factor}`)
  const step = add('textStep', 'step', p.bodyPx / 4, `${font} / 4`)
  for (const [key, role, ratio] of [['labelLine', 'label-line', 1.25], ['bodyLine', 'body-line', 1.5]]) {
    add(key, role + '-height', p.bodyPx * ratio, `${font} * var(--${role}, ${ratio})`)
  }
  scale('iconSmall', 'icon-small', step, 4)
  const icon = scale('iconMedium', 'icon-medium', step, 5)
  scale('iconLarge', 'icon-large', step, 6)
  stratum = 'controls'
  const h = scale('controlHeight', 'control-height', step, p.heightSteps, 'control-height-steps')
  const unit = add('controlUnit', 'control-unit', h.px / 8, 'var(--control-height) / 8')
  const inset = add('mediumIconOuterInset', 'part-inset', (h.px - icon.px) / 2, '(var(--control-height) - var(--icon-medium)) / 2')
  add('mediumIconClearance', 'part-clearance', inset.px - p.borderPx, `var(--part-inset) - var(--control-border, ${p.borderPx}px)`)
  const radiusUnits = p.corner === 'square' ? 0 : p.corner === 'pill' ? 4 : p.radiusUnits
  const cap = `min(var(--control-height) / 2, var(--control-unit) * var(--control-radius-units, ${radiusUnits}))`
  const radius = add('controlRadius', 'control-radius', Math.min(h.px / 2, unit.px * radiusUnits), cap, cap)
  if (p.textPadding === 'thirds') add('textEnd', 'control-side-padding', (h.px + radius.px) / 3, '(var(--control-height) + var(--control-radius)) / 3')
  else scale('textEnd', 'control-side-padding', unit, p.sidePaddingUnits, 'control-side-padding-units')
  scale('iconEnd', 'control-icon-padding', unit, p.iconPaddingUnits, 'control-icon-padding-units')
  scale('partGap', 'control-part-gap', p.partGapBasis === 'step' ? step : unit, p.partGapUnits, 'control-part-gap-units')
  stratum = 'layout'
  const layout = scale('layoutUnit', 'layout-unit', step, p.layoutFactor, 'layout-factor')
  scale('controlGap', 'control-gap', layout, 2)
  scale('fieldLabelGap', 'field-label-gap', step, 1)
  scale('fieldGroupGap', 'field-group-gap', layout, 4)
  scale('cardInset', 'card-content-inset', layout, 6)
  scale('pageInset', 'page-content-inset', layout, 8)
  return rows.map((r) => ({ ...r, q: r.px / step.px }))
}

export function linkedGeometry(inputs = {}) {
  return Object.fromEntries(linkedRows(inputs).map(({ symbol, px }) => [symbol, px]))
}

function linkedOptions({ n, linked, scope, stratum }) {
  const inputs = linkedInputs(linked)
  if (n !== undefined) inputs.bodyPx = n
  const rows = linkedRows(inputs, scope ? `var(--${scope})` : '1em')
  const reserved = ['label-line', 'body-line', 'nested-height', 'control-border', 'control-height-steps', 'control-radius-units',
    'control-side-padding-units', 'control-icon-padding-units', 'control-part-gap-units', 'layout-factor']
  if (scope && (reserved.includes(scope) || rows.some((r) => r.name === '--' + scope))) throw new Error(`scope collides with --${scope}`)
  if (stratum && !['unit', 'controls', 'layout'].includes(stratum)) throw new Error('linked stratum must be unit, controls or layout')
  return stratum ? rows.filter((r) => r.stratum === stratum || r.stratum === 'unit') : rows
}

/** Re-declare the graph wherever inputs change. Register a length to bind 1em at the scope root. */
export function linkedCSS(options = {}) {
  const { linked, scope, scopeSelector = ':root, [data-scope]' } = options
  const rows = emit({ ...options, profile: 'linked' })
  const registration = scope ? `@property --${scope} { syntax: "<length>"; inherits: true; initial-value: 16px; }\n` : ''
  const font = scope ? `  --${scope}: 1em;\n` : ''
  return `/* linked spacing v1 */
${registration}${scopeSelector} {
${font}  --label-line: 1.25;
  --body-line: 1.5;
  --nested-height: calc(6 * var(--step));
  --control-border: ${linkedInputs(linked).borderPx}px;
${rows.map((r) => `  ${r.name}: ${r.css}; /* ${r.id} */`).join('\n')}
}`
}

/** The system for one preset. Every function returns q unless named px. */
export function system(P = PRESETS.standard) {
  const q = (n) => P.unit.a * n + P.unit.b
  const I = (dn) => P.inset[dn]
  const mc = (dn) => I(dn) - P.gutter
  const h = (dn) => P.slot + 2 * I(dn)
  const clamp01 = (k) => Math.min(1, Math.max(0, k))
  /** r(κ): (κ/κ_s)·soft on [0, κ_s], then soft → h/2 on [κ_s, 1]. */
  const radius = (kappa, dn) => {
    const k = clamp01(kappa), half = h(dn) / 2, soft = Math.min(P.soft, half), ks = P.softAnchor
    return k <= ks ? (k / ks) * soft : soft + ((k - ks) / (1 - ks)) * (half - soft)
  }
  const capped = (kappa, dn) => Math.min(radius(kappa, dn), P.soft)
  /** A child set in by e from a corner of radius r: 0 at e 0 (the container's clip draws the corner), else clamp(r/2, max(r − e, e), r), so it never falls below half its container's corner. */
  const inward = (r, e) => (e <= 0 ? 0 : Math.min(r, Math.max(r / 2, r - e, e)))
  /** R = d + min(r(κ), soft); 0 at κ 0, where a square child gives the card no arc to be concentric with. */
  const cardRadius = (d, kappa, dn) => (d === 0 || clamp01(kappa) === 0 ? radius(kappa, dn) : d + capped(kappa, dn))
  const nested = (d, R, f) => [(1 - f) * d, f === 0 ? 0 : inward(R, f * d)]
  /** Frame padding d_c: fixed when the preset gives a number, else m_c, the same inset as a segmented control's host. */
  const dc = (dn) => (typeof P.frameDepth === 'number' ? P.frameDepth : P.frameDepth === 'g_c' ? P.gutter : mc(dn))
  /** An item in a menu, listbox or segmented control: h − 2d_c ('fit', so one item padded d_c is exactly h), S + 2m_c, h_o = S + 2g_c, or a full control h. */
  const frameRow = (dn) => (P.frameRow === 'h' ? h(dn) : P.frameRow === 'h_o' ? P.slot + 2 * P.gutter : P.frameRow === 'm_c' ? P.slot + 2 * mc(dn) : h(dn) - 2 * dc(dn))
  /** A segmented host is h tall, so it pads what its items leave: (h − item)/2, which is d_c for 'fit' items. */
  const hostPad = (dn) => (h(dn) - frameRow(dn)) / 2
  const levelInset = (l, dn) => (l === 'page' ? pageLevel(P) : P.levels[l]) * I(dn)
  const levelGutter = (l, dn) => Math.min(P.levelGutterCap, levelInset(l, dn))
  return { P, q, I, mc, dc, frameRow, hostPad, h, radius, capped, inward, cardRadius, nested, levelInset, levelGutter }
}

/** Fluid scale: n(W) = clamp(min(n1, n2), n1 + (W − w1)·(n2 − n1)/(w2 − w1), max(n1, n2)). */
export function fluidN(W, preset = PRESETS.standard) {
  const f = { ...PRESETS.standard.fluid, ...preset.fluid }
  let n = f.n1 + ((W - f.w1) * (f.n2 - f.n1)) / (f.w2 - f.w1)
  n = Math.min(Math.max(n, Math.min(f.n1, f.n2)), Math.max(f.n1, f.n2))
  const a = f.align ?? 0
  return f.step ? Math.round((n - a) / f.step) * f.step + a : n
}

/** Pixel snapping: a px length lands on the device grid when px·dpr is a whole number. */
export const snap = (px, dpr = 1) => Math.round(px * dpr) / dpr
export const onGrid = (px, dpr = 1) => Math.abs(px * dpr - Math.round(px * dpr)) < 1e-6

/** Optical centring: how far the cap-height centre sits below the line-box centre, in em. 0 = centred. */
export const capOffset = ({ ascent, descent, cap }) => (ascent - descent - cap) / 2

/**
 * Elevation: a stack of L layers. Layer k (0 = contact … L−1 = far halo) at level scale s:
 *   y_k = e.y · s · ρ^(k − k_a),  blur_k = β·y_k,  spread_k = −σ·y_k,  x_k = y_k·tan θ   (lengths, in q)
 *   α_k = B · (1 − λ)·λ^k / (1 − λ^L)                                                   (alpha, independent of s)
 * The level scales the lengths, never the alpha: a higher surface casts a wider halo, not a darker one.
 * Level 'inset-<name>' (pressed, recessed, display) is the inset series for recesses: the same equations and constants,
 * with elevation.inset's layer count, budget B_i and levels.
 * Returns the layers and the composite alpha where all of them overlap, 1 − Π(1 − α_k).
 */
export function elevation({ preset = PRESETS.standard, level = 'popup', layers, scheme = 'light', round = false } = {}) {
  const D = { ...PRESETS.standard.elevation, ...preset.elevation }
  const inset = typeof level === 'string' && level.startsWith('inset-')
  const E = inset ? { ...D, ...PRESETS.standard.elevation.inset, ...preset.elevation?.inset } : D
  const s = typeof level === 'number' ? level : E.levels[inset ? level.slice(6) : level]
  if (!(s > 0)) throw new Error(`unknown elevation level ${level}`)
  const L = layers ?? E.layers, B = E.budget[scheme], lam = E.decay
  const tan = Math.tan((E.angle * Math.PI) / 180)
  const norm = lam === 1 ? 1 / L : (1 - lam) / (1 - lam ** L)
  const out = []
  for (let k = 0; k < L; k++) {
    const y = E.ey * s * E.ratio ** (k - E.anchor)
    let alpha = B * norm * lam ** k
    if (round) alpha = Math.round(alpha * 100) / 100
    out.push({ k, x: y * tan, y, blur: E.blur * y, spread: -E.spread * y, alpha })
  }
  const composite = 1 - out.reduce((p, l) => p * (1 - l.alpha), 1)
  return { level, s, scheme, inset, layers: out, composite }
}

/**
 * The four strata. Each owns its constants and reads only the values named in STRATUM_READS from the stratum below.
 * `unit` is not a stratum: F, q, the type scale and text metrics are shared inputs.
 */
export const STRATA = ['controls', 'collections', 'containers', 'layout']
export const STRATUM_READS = {
  controls: [],
  collections: ['h', 'r(κ) via κ_frame'],
  containers: ['r(κ) via κ_card', 'the content edge'],
  layout: ['minimum card width'],
}

/** q for a stratum: a preset may give a stratum its own unit in `units`; otherwise every stratum uses `unit`. */
export function stratumUnit(P, stratum, n) {
  const U = (P.units && P.units[stratum]) || P.unit
  return U.a * n + U.b
}

/** Round half to even, so 2.5 → 2 and 7.5 → 8. */
const roundEven = (x) => { const r = Math.round(x); return Math.abs((x % 1) - 0.5) < 1e-9 ? 2 * Math.round(x / 2) : r }

/**
 * A line in n: { a, b } is the length a·n + b px, with an optional floor `min` and cap `max` in px. It is the primitive
 * of the system: a multiple k of the unit q = a_q·n + b_q is the line k·a_q·n + k·b_q, and an exact preset (`exact:
 * true`, unit 0·n + 1, so q is one px) gives its constants as lines directly, each with its own slope and offset.
 */
export const isLine = (v) => v !== null && typeof v === 'object' && !Array.isArray(v) && typeof v.a === 'number' && typeof v.b === 'number'
/** A line's value at n, in px. */
export const lineAt = (v, n) => { let x = v.a * n + v.b; if (v.over) for (const o of v.over) x = Math.max(x, lineAt(o, n)); if (v.min !== undefined) x = Math.max(x, v.min); if (v.max !== undefined) x = Math.min(x, v.max); return x }

/** The preset keys whose values, or whose members' values, may be lines. `levels` and `type` are resolved apart. */
const LINE_KEYS = ['slot', 'gutter', 'soft', 'frameDepth', 'viewportMargin', 'columnMin', 'levelGutterCap']
const LINE_GROUPS = ['inset', 'icons', 'marks', 'tracks', 'widths', 'focus', 'avatars', 'grid', 'spacing']

/**
 * A preset with every line constant resolved at n to the number of q the equations take: line(n) / q(n). A level given
 * as a line is that length, so it resolves to the multiple of I it comes to at this n and density; a type role given as
 * [size line, leading line] resolves to its [m_t, k_t]. A preset with no line comes back unchanged.
 */
export function resolveLines(P0, n, density = 'default') {
  const u = P0.unit.a * n + P0.unit.b
  const any = (o) => o && typeof o === 'object' && Object.values(o).some((v) => isLine(v) || (Array.isArray(v) && v.some(isLine)))
  if (!(u > 0) || !(LINE_KEYS.some((k) => isLine(P0[k])) || [...LINE_GROUPS, 'levels', 'type'].some((k) => any(P0[k])) || (Array.isArray(P0.cardDepths) && P0.cardDepths.some(isLine)))) return P0
  const q = (v) => (isLine(v) ? lineAt(v, n) / u : v)
  const group = (o) => (o && typeof o === 'object' && Object.values(o).some(isLine) ? Object.fromEntries(Object.entries(o).map(([k, v]) => [k, q(v)])) : o)
  const P = { ...P0 }
  for (const k of LINE_KEYS) if (isLine(P[k])) P[k] = q(P[k])
  for (const k of LINE_GROUPS) if (P[k]) P[k] = group(P[k])
  if (P.levels && Object.values(P.levels).some(isLine)) { const I = P.inset[density] ?? P.inset.default; P.levels = Object.fromEntries(Object.entries(P.levels).map(([k, v]) => [k, isLine(v) ? lineAt(v, n) / u / I : v])) }
  if (P.type && Object.values(P.type).some((t) => t.some(isLine))) P.type = Object.fromEntries(Object.entries(P.type).map(([id, [m, k]]) => [id, [isLine(m) ? (lineAt(m, n) - n) / u : m, q(k)]]))
  if (P0.typeOrder) P.type = typeOrdered(P.type, P0.typeOrder, n, u)
  if (Array.isArray(P.cardDepths) && P.cardDepths.some(isLine)) { P.cardDepthNames = P.cardDepths.map((c, i) => (isLine(c) ? c.name ?? `l${i}` : String(c))); P.cardDepths = P.cardDepths.map(q) }
  return P
}

/**
 * A preset read in one of its space tiers (`spaceTiers`): the page margin and the gap between surfaces times the
 * factor, the card and dialog depths times the inner factor max(1, factor / 2), and each display role times the factor
 * before its floors. The tier's text step is the caller's: derive({ space }) adds it to n. Lines only; a preset with no
 * spaceTiers, or the product tier, comes back unchanged but for `spaceFactor`, which the section gap reads.
 */
export function applySpace(P, space = 'product') {
  const T = P.spaceTiers
  if (!T) { if (space !== 'product') throw new Error(`this preset has no space tiers; --space ${space} needs one that does (affine)`); return P }
  if (!T[space]) throw new Error(`space tier "${space}" is not one of ${Object.keys(T).join(', ')}`)
  const f = T[space].factor, inner = Math.max(1, f / 2), k = (l, x) => (isLine(l) && x !== 1 ? { ...l, a: l.a * x, b: l.b * x } : l)
  const sp = { ...P.spacing, surfaceGap: k(P.spacing?.surfaceGap, f), dialog: k(P.spacing?.dialog, inner) }
  const type = Object.fromEntries(Object.entries(P.type).map(([id, [m, kk]]) => [id, [id.startsWith('display') ? k(m, f) : m, kk]]))
  return { ...P, spaceFactor: f, sectionBase: P.dials?.cardDepth, spacing: sp, type, levels: { ...P.levels, page: k(P.levels.page, f) }, dials: { ...P.dials, cardDepth: k(P.dials?.cardDepth, inner) } }
}

/**
 * A type scale with its roles kept apart (`typeOrder`): in each column, from the `from` role up, a role is at least `gap`
 * px above the one below it (`displayGap` for the display), and no role is under `floor` px. Below 14px text the lines
 * alone would cross (heading 2n − 8 under sub-heading + 2 at 12px); this is the kit's max() on each role. T is
 * { id: [m, k] } in q at n; returns it with each m raised where a floor acts.
 */
export function typeOrdered(T, O, n, u) {
  const out = { ...T }, at = O.roles.indexOf(O.from)
  for (const col of O.columns) {
    let prev
    O.roles.forEach((role, i) => {
      const id = `${role}-${col}`
      if (!out[id]) throw new Error(`typeOrder: no type role ${id}`)
      let px = n + out[id][0] * u
      px = Math.max(px, O.floor ?? 0)
      if (i >= at && prev !== undefined) px = Math.max(px, prev + (role === 'display' ? O.displayGap : O.gap))
      out[id] = [(px - n) / u, out[id][1]]; prev = px
    })
  }
  return out
}

/**
 * A crisp preset at n: the insets I and the gutter g_c snap to whole px (round half to even) and the slot S to even px,
 * so every length built from them lands on the pixel grid even where q is odd (at 16px: S = 24, I = 8, g_c = 2, h = 40).
 * The focus ring's w and o snap to whole px too. Set `crisp: false` to keep exact q. Crisp or not, w has a px floor:
 * w = max(focus.minWidth, a·q).
 */
export function crisp(Praw, n, density = 'default') {
  const P0 = resolveLines(Praw, n, density)
  const u = P0.unit.a * n + P0.unit.b
  if (!(u > 0)) return P0
  // Tethered values resolve at n: an icon size of 'F' is the text size, n px.
  // The ring width is a px floor, read in the controls unit: w = max(minWidth, a·q). emit() reads the raw ring (RAW_RING).
  const F0 = { ...PRESETS.standard.focus, ...P0.focus }, uC = stratumUnit(P0, 'controls', n), raw = Praw[RAW_RING] === true
  const P = { ...P0, focus: { ...F0, width: raw ? F0.width : Math.max((F0.minWidth ?? 0) / uC, F0.width) }, icons: Object.fromEntries(Object.entries(P0.icons).map(([k, v]) => [k, v === 'F' ? n / u : v])) }
  if (P.crisp === false) return P
  // The ring rounds half up, as CSS round() does, so the --emit css form gives the same px.
  const snapC = (x) => (raw ? x : Math.round(x * uC) / uC)
  const snapQ = (x) => roundEven(x * u) / u
  // The slot snaps to an even px count, so an icon centres on whole px and h = S + 2I stays even (40 at 16px, not 41).
  const slot = (2 * roundEven((P.slot * u) / 2)) / u
  // Icon sizes snap to even px, so each glyph centres in the slot with a whole-px margin (S − a)/2.
  const even = (x) => (2 * roundEven((x * u) / 2)) / u
  const fd = typeof P.frameDepth === 'number' ? snapQ(P.frameDepth) : P.frameDepth
  const out = { ...P, frameDepth: fd, slot, icons: Object.fromEntries(Object.entries(P.icons).map(([k, v]) => [k, k === 'full' ? slot : P0.icons[k] === 'F' ? v : even(v)])), inset: Object.fromEntries(Object.entries(P.inset).map(([k, v]) => [k, snapQ(v)])), gutter: snapQ(P.gutter), focus: { ...P.focus, width: snapC(P.focus.width), offset: snapC(P.focus.offset) } }
  // emit() reads each snap: its value before and after, in px, and moves one by a nudge to see which rows it reaches.
  const probe = Praw[SNAP]
  if (probe) {
    const snap = (name, rawPx, step, set) => { probe.seen[name] = { raw: rawPx, px: set() * u, step }; const dx = probe.nudge?.[name]; if (dx) set(set() + dx / u) }
    snap('slot', P.slot * u, 2, (v) => (v === undefined ? out.slot : (out.slot = v)))
    for (const k of Object.keys(P.inset)) snap(`inset.${k}`, P.inset[k] * u, 1, (v) => (v === undefined ? out.inset[k] : (out.inset[k] = v)))
    snap('gutter', P.gutter * u, 1, (v) => (v === undefined ? out.gutter : (out.gutter = v)))
    if (typeof P.frameDepth === 'number') snap('frameDepth', P.frameDepth * u, 1, (v) => (v === undefined ? out.frameDepth : (out.frameDepth = v)))
    for (const k of Object.keys(P.icons)) if (k !== 'full' && P0.icons[k] !== 'F') snap(`icons.${k}`, P.icons[k] * u, 2, (v) => (v === undefined ? out.icons[k] : (out.icons[k] = v)))
    out.icons.full = out.slot
  }
  return out
}
/** A preset key, never in JSON: { nudge, seen } that crisp() and derive() fill with each snap they make, for emit(). */
const SNAP = Symbol('snap probe')

/** The line grid of a preset whose rhythm is 'line': the module L (the body line, or the running text's line under a `text` dial, to an even px that divides by 4), the half-line, and the three roundings. Px. */
export function lineGrid({ bodyLine }) {
  const e = Math.round(bodyLine / 2) * 2, L = e % 4 ? e + 2 : e, half = L / 2
  return { L, half, up: (v) => Math.ceil(v / half - 1e-6) * half, near: (v) => Math.max(half, Math.round(v / half) * half), heading: (size) => Math.round(size * 1.15) }
}

export function derive(options = {}) {
  if (options.profile === 'linked') return linkedOptions(options)
  if (options.linked !== undefined) throw new Error('linked inputs require the linked profile')
  if (options.profile !== undefined) {
    if (!Object.hasOwn(PRESETS, options.profile)) throw new Error(`unknown profile "${options.profile}"`)
    options = { ...options, preset: PRESETS[options.profile] }
  }
  const { density = 'default', kappa = {}, width, columns, cardDepth, stratum: only, text, space } = options
  let { preset = PRESETS.standard, n = 14 } = options
  // A space tier: its multipliers on the preset, its text step on n (n is the product text size, F the tier's).
  if (space !== undefined) { preset = applySpace(preset, space); n += preset.spaceTiers[space].text }
  const P = crisp(preset, n, density), X = system(P)
  // exact: nothing is rounded anywhere, so every length stays the line its constants give. `wholeness()` is the proof.
  const exact = P.exact === true
  // The card depth: the dial in q, or, where a preset's dial is a line, that length (its rows are then named card-d).
  const rawD = cardDepth ?? (isLine(preset.dials?.cardDepth) ? preset.dials.cardDepth : 4), dName = isLine(rawD) ? 'd' : rawD
  const ks = P.softAnchor
  const k = { control: ks, frame: ks, card: ks, panel: ks, ...P.dials?.kappa, ...kappa }
  const u = X.q(n), rows = []
  const uT = (t) => (t === 'unit' ? u : stratumUnit(P, t, n))
  let T = 'unit'
  /** A value of stratum `src`, expressed in the current stratum's q (identity when both share a unit). */
  const from = (src, v) => (v * uT(src)) / uT(T)
  // id: a stable key per row (stratum.group.symbol, slugged), unique in every run; `alias` keeps a symbol's earlier spelling.
  const add = (group, symbol, expr, inQ, count = false, alias) => rows.push({ id: rowId(T, group, symbol), stratum: T, group, symbol, ...(alias ? { alias } : {}), expr, q: inQ, px: count ? NaN : inQ * uT(T) })
  const i = X.I(density), d = isLine(rawD) ? lineAt(rawD, n) / stratumUnit(P, 'containers', n) : rawD, S = P.slot, gc = P.gutter, dc = X.dc(density)
  const dcExpr = typeof P.frameDepth === 'number' ? `${P.frameDepth}` : P.frameDepth === 'g_c' ? 'g_c' : 'm_c = I − g_c'

  // unit: shared inputs
  add('scale', 'F', 'n', n / u)
  add('scale', 'q', `${P.unit.a}·n ${P.unit.b < 0 ? '−' : '+'} ${Math.abs(P.unit.b)}`, 1)
  for (const t of STRATA) if (P.units && P.units[t]) add('scale', `q_${t}`, `${P.units[t].a}·n ${P.units[t].b < 0 ? '−' : '+'} ${Math.abs(P.units[t].b)} (own unit)`, uT(t) / u)
  for (const [id, [m, kk]] of Object.entries(P.type)) {
    add('type', id, `F + ${m}q`, n / u + m)
    add('type', `${id} line`, `size + ${kk}q`, n / u + m + kk)
  }
  if (P.typeOrder) add('type', 'leading', 'S − F: one leading above every role', P.type['body-md'][1])
  // rhythm 'line': one vertical module. Text lines, gaps, control boxes and rows are multiples of the half-line; a heading keeps its own line and its block is padded to the grid.
  if ((P.rhythm ?? 'formula') === 'line') {
    const size = (id) => n + P.type[id][0] * u, tr = text ? P.type[text.role] : null
    if (text && !tr) throw new Error(`text.role "${text.role}" is not a type role`)
    const bodyLine = text ? (text.line ?? 1.5) * size(text.role) : size('body-md') + P.type['body-md'][1] * u, g = lineGrid({ bodyLine }), hpx = (S + 2 * i) * uT('controls')
    add('rhythm', 'L', text ? `the ${text.role} line, to an even px that divides by 4` : 'the body-md line, to an even px that divides by 4', g.L / u)
    add('rhythm', 'half-line', 'L/2', g.half / u)
    for (const id of Object.keys(P.type)) { const z = size(id), module = id === (text?.role ?? 'body-md'), head = /^(display|heading)/.test(id) && !module, upv = g.up(z * 1.15), small = !module && !head && upv > 1.8 * z
      add('rhythm', `${id} line on the grid`, module ? 'L' : head ? '1.15 · size, to a px; the block is padded below to the next half-line' : small ? 'small text under a large module: 1.5 · size, to a px; the block is padded below to the next half-line' : 'the next half-line at or above 1.15 · size', (module ? g.L : head ? g.heading(z) : small ? Math.round(z * 1.5) : upv) / u) }
    add('rhythm', 'gap floor', 'a gap is rounded to the half-line and is never under one', g.half / u)
    add('rhythm', 'control box', 'the next half-line at or above h; the control is centred in it', g.up(hpx) / u)
    add('rhythm', 'row on the grid', 'the control box', g.up(hpx) / u)
    add('rhythm', 'inside a field group', 'none beyond the control boxes: (control box − h)/2 above and below each control', (g.up(hpx) - hpx) / 2 / u)
    add('rhythm', 'around a field group', 'L', g.L / u)
  }
  const b = ({ ...PRESETS.standard.border, ...P.border }).width / u
  add('border', 'b', `${b * u}px`, b)
  const fm = { ...PRESETS.standard.font, ...P.font }, Fq = n / u
  add('text', 'cap offset', '(ascent − descent − cap)/2 · F (+ = cap centre below line centre)', capOffset(fm) * Fq)
  add('text', 'label line box in S', 'S − (F + q): half-leading room in the slot', S - (Fq + 1))
  for (const [id, [m, kk]] of Object.entries(P.type)) {
    const lh = Fq + m + kk, rem = ((lh % 1) + 1) % 1
    if (rem > 1e-6) add('text', `${id} off the q grid by`, 'line height mod q', rem)
  }

  // Stratum 1, controls: buttons, inputs, menus' items, widgets, marks
  T = 'controls'
  add('control', 'I', 'by density', i)
  add('control', 'm_c', 'I − g_c', X.mc(density))
  add('control', 'g_c', `${gc}`, gc)
  add('control', 'S', `${S}`, S)
  add('control', 'h', 'S + 2I', X.h(density))
  add('control', 'h_o', 'S + 2g_c', S + 2 * gc)
  add('control', 'B', 'h + 2 (title bar)', X.h(density) + 2)
  add('control', 'T', '2I (text edge)', 2 * i)
  add('control', 'D', 'I/2 (composite edge)', i / 2)
  const spc = { ...PRESETS.standard.spacing, ...P.spacing }
  if (P.ends) {
    add('control', 'end cell', `${fmt(P.ends.cell)}h: a button's end that holds an icon or a chevron, before its borders`, P.ends.cell * X.h(density))
    add('control', 'button end', `${fmt(P.ends.empty)}h: a button's empty end; a text control's stays T`, P.ends.empty * X.h(density))
  } else if (spc.buttonEnd !== undefined) add('control', 'button end', "the preset's own line: a button's empty end; a text control's stays T", spc.buttonEnd)
  for (const [t, a] of Object.entries(P.icons)) {
    add('icon', `a.${t}`, `${a}`, a)
    add('icon', `a.${t} offset`, 'I + (S − a)/2', i + (S - a) / 2)
  }
  add('icon', 'label after icon', '2I + S', 2 * i + S)
  add('icon', 'padding at a text edge', 'T = 2I', 2 * i)
  add('icon', 'padding at an icon edge', 'I', i)
  add('icon', 'icon box ↔ label', 'I (flex gap; no wrapper, no collapsing margins)', i)
  // iconGap 'mark': a mark k times the small icon stands k·I off its label (k = 2: an alert's icon).
  if (P.iconGap === 'mark') { add('icon', 'mark 2·a.sm', '2·a.sm (an alert\'s icon)', 2 * P.icons.sm); add('icon', 'mark 2·a.sm ↔ label', 'k·I at k = 2: the gap scales with the mark', markGap(2, i)) }
  add('icon', 'icon-only', 'h × h', X.h(density))
  const st = { ...PRESETS.standard.iconStroke, ...P.iconStroke }
  for (const [t, a] of Object.entries(P.icons)) add('icon stroke', `a.${t}`, `max(${st.min}px, ${st.ratio}·a)`, Math.max(st.min / uT(T), st.ratio * a))

  const md = P.icons.md, mk = P.marks, tr = P.tracks
  add('mark', 'choice row', 'h; the mark is the visible edge and starts on the content edge', X.h(density))
  add('mark', 'choice label', 'a + I + (S − a)/2', md + i + (S - md) / 2)
  add('mark', 'checkbox box', 'a.md', md)
  add('mark', 'checkbox radius', `${mk.checkRadius}`, mk.checkRadius)
  add('mark', 'radio box', 'a.md, round', md)
  add('mark', 'radio dot', 'a.md / 2', md / 2)
  add('mark', 'switch track', `${mk.switchWidth} × a.md, round`, mk.switchWidth)
  // marks.sizes: the small controls at each icon size, each from the mark of its size alone: a corner as a share of the
  // mark, a switch two marks wide less an inset in borders with a thumb one mark less the same, a range handle as a
  // share of the mark and its track what a cut leaves of the mark, over a number of parts and never under a border.
  const ms = mk.sizes, bq = (b * u) / uT(T)
  add('mark', 'switch thumb', ms ? `a.md − ${ms.switchInset}b` : 'a.md − 2g_c', ms ? md - ms.switchInset * bq : md - 2 * gc)
  if (ms) for (const t of ['sm', 'md', 'lg']) { const a = P.icons[t]
    add('mark', `mark.${t}`, `a.${t}`, a)
    add('mark', `mark radius.${t}`, `${ms.corner}·a`, ms.corner * a)
    add('mark', `switch track.${t}`, `2a − ${ms.switchInset}b`, 2 * a - ms.switchInset * bq)
    add('mark', `switch thumb.${t}`, `a − ${ms.switchInset}b`, a - ms.switchInset * bq)
    add('mark', `range thumb.${t}`, `${ms.rangeThumb}·a`, ms.rangeThumb * a)
    add('mark', `range track.${t}`, `max((a − ${ms.rangeCut}px)/${ms.rangeParts}, b)`, Math.max((a - ms.rangeCut / uT(T)) / ms.rangeParts, bq)) }
  add('mark', 'badge', 'S', S)
  add('mark', 'badge dot', `${mk.badgeDot}`, mk.badgeDot)
  add('mark', 'separator', 'hairline, g_c above and below', gc)
  add('mark', 'tree indent', 'S per level', S)
  add('track', 'progress / slider track', `${tr.track}`, tr.track)
  add('track', 'meter track', `${tr.meter}`, tr.meter)
  add('track', 'slider hit area', 'S', S)
  add('track', 'slider thumb', 'a.md, round', md)
  add('track', 'slider minimum length', `${tr.sliderMin}`, tr.sliderMin)

  const r = X.radius(k.control, density)
  add('curvature', `r  κ=${k.control}`, 'r(κ)', r)
  add('curvature', 'r_o', 'r − m_c', X.inward(r, X.mc(density)))
  add('curvature', 'r_s', 'r − I', X.inward(r, i))
  add('border', 'control inner radius', 'r − b', Math.max(0, r - b * u / uT(T)))
  add('border', 'heavy rule', 'I', i)   // where a system has a second, heavy rule (a bar beside a note, under a header band), it is the inset wide; every other rule is b

  const F = { ...PRESETS.standard.focus, ...P.focus }
  const wRaw = { ...PRESETS.standard.focus, ...preset.focus }.width
  add('focus', 'ring width w', `max(${F.minWidth ?? 0}px, ${isLine(wRaw) ? lineText(wRaw) : wRaw})${P.crisp === false ? '' : ', to whole px'}`, F.width)
  add('focus', 'ring offset o', `${{ ...PRESETS.standard.focus, ...preset.focus }.offset}${P.crisp === false ? '' : ', to whole px'}`, F.offset)
  add('focus', 'ring outer radius', 'r + o + w', r + F.offset + F.width)
  add('focus', 'ring centre radius', 'r + o + w/2', r + F.offset + F.width / 2)
  add('focus', 'clearance needed', 'o + w (each side; ≤ the gap to a neighbour)', F.offset + F.width)
  add('focus', 'inset ring radius (hosted option)', 'r_o − w/2, drawn inside', Math.max(0, X.inward(r, X.mc(density)) - F.width / 2))

  const Tg = { ...PRESETS.standard.targets, ...P.targets }
  for (const [mode, Tpx] of Object.entries(Tg)) {
    const Tq = Tpx / uT(T)
    add('target', `T_hit ${mode}`, `${Tpx}px`, Tq, false, `T ${mode}`)
    add('target', `expansion of h (${mode})`, 'max(0, (T_hit − h)/2) each side', Math.max(0, (Tq - X.h(density)) / 2))
    add('target', `expansion of h_o (${mode})`, 'max(0, (T_hit − h_o)/2) each side', Math.max(0, (Tq - (S + 2 * gc)) / 2))
    add('target', `minimum I for h to meet T_hit (${mode})`, '(T_hit − S)/2', (Tq - S) / 2, false, `minimum I for h to meet T (${mode})`)
  }
  for (const [name, sz] of Object.entries(P.avatars ?? PRESETS.standard.avatars)) {
    add('media', `avatar ${name}`, `${sz}`, sz)
    add('media', `avatar ${name} radius`, `r(κ_control) at size ${sz}: min(r(κ)·size/h, size/2)`, Math.min(r * (sz / X.h(density)), sz / 2))
  }
  add('media', 'avatar in slot radius', 'r − I (concentric with the control)', X.inward(r, i))
  add('gap', 'joined', '0', 0)
  add('gap', 'seam', 'g_c each side', gc)
  add('gap', 'hosted', 'm_c', X.mc(density))
  add('gap', 'grouped', spc.rowGap === undefined ? `min(${P.levelGutterCap}, I)` : "the preset's own line: controls side by side", spc.rowGap ?? X.levelGutter('group', density))

  // Stratum 2, collections: listboxes, menus, segmented controls, lists, tables, toolbars. Reads h and r(κ) from controls.
  T = 'collections'
  const hC = from('controls', X.h(density))
  add('rows', 'row', 'h (read from controls)', hC)
  add('rows', 'cell inline padding', 'I', from('controls', i))
  add('rows', 'cell label', '≥ S, one line', from('controls', S))
  const rowExpr = P.frameRow === 'h' ? 'h' : P.frameRow === 'h_o' ? 'h_o = S + 2g_c' : P.frameRow === 'm_c' ? 'S + 2m_c' : 'h − 2d_c'
  add('rows', 'control in a table cell', `item ${rowExpr}, inset (h − item)/2`, from('controls', X.frameRow(density)))
  add('rows', 'edge cell of a flush table or list', 'the parent depth (d in a card, M on a page)', d)
  add('rows', 'segment, tab', 'the item height, inside an h-tall host', from('controls', X.frameRow(density)))
  add('rows', 'menu row', `${rowExpr} (one row + 2d_c = h)`, from('controls', X.frameRow(density)))
  add('frame', 'd_c', dcExpr, from('controls', dc))
  add('gap', 'popup offset from its trigger', 'd_c (the gap matches the padding inside the popup)', from('controls', dc))
  add('frame', 'host pad', '(h − item)/2', from('controls', X.hostPad(density)))
  add('border', 'd_c inner padding', 'd_c − b (inside the border)', from('controls', dc) - b * u / uT(T))
  if (P.tracks.thumbFloor !== undefined) add('track', 'slider thumb width', `max(d_c − b, ${P.tracks.thumbFloor}b): one width at every size, never under ${P.tracks.thumbFloor} borders`, Math.max(from('controls', dc) - b * u / uT(T), P.tracks.thumbFloor * b * u / uT(T)))
  const rf = Math.min(from('controls', X.radius(k.frame, density)), P.soft)
  add('curvature', `r_frame  κ=${k.frame}`, 'min(r(κ), soft)', rf)
  add('curvature', 'r_row', 'r_frame − d_c', X.inward(rf, from('controls', dc)))
  for (const w of ['tooltip', 'popover']) if (P.widths[w] !== undefined) add('width', w, `${P.widths[w]}`, P.widths[w])
  // popup: a menu or listbox is a whole number of steps of h wide, capped (popupWidth).
  if (P.popup) { add('width', 'popup step', 'h: a popup grows in whole steps of h', hC); add('width', 'popup cap', `${P.popup.steps}h: past it an item ends in an ellipsis`, P.popup.steps * hC) }

  // Stratum 3, containers: cards, dialogs, panels, sheets. Reads r(κ_card) from controls and the content edge.
  T = 'containers'
  const rc = Math.min(from('controls', X.radius(k.card, density)), P.soft)
  // cardRadius 'control': a card takes the control's corner whatever its padding, so one radius serves controls, tables and cards. A control inside is then not concentric with the corner.
  // cardRadius 'level': a radius steps by one inset per level out, whatever the padding: a nested control r − I (floored at r/2 by inward), a control r, a card r + I, a dialog r + 2I.
  // cardRadius 'surface': a card, popover or panel corner is h/2 and a dialog's h/2 + I, whatever the padding; a card inside a card is one level in, r.
  const surfR = P.cardRadius === 'surface', levelR = P.cardRadius === 'level' || surfR, flatR = (P.cardRadius ?? 'concentric') === 'control' || levelR
  const sr = P.surfaceRadius ?? { share: 0.5, corner: 1 }
  const rCtl = surfR ? sr.share * from('controls', X.h(density)) : from('controls', X.radius(k.control, density)) + (levelR ? from('controls', i) : 0)
  const cardR = (c) => (flatR ? rCtl : c === 0 || rc === 0 ? from('controls', X.radius(k.card, density)) : c + rc)
  const srText = `${sr.share === 0.5 ? 'h/2' : `${fmt(sr.share)}h`}`, flatExpr = surfR ? srText : levelR ? 'r(κ_control) + I' : 'r(κ_control)'
  P.cardDepths.forEach((c, ci) => add('curvature', `R card-${P.cardDepthNames?.[ci] ?? c}  κ=${flatR ? k.control : k.card}`, flatR ? flatExpr : c === 0 ? 'r(κ)' : rc === 0 ? '0 at κ 0' : 'd + min(r(κ), soft)', cardR(c)))
  if (levelR) add('curvature', `R dialog  κ=${k.control}`, surfR ? `${srText} + ${sr.corner === 1 ? '' : fmt(sr.corner)}I` : 'r(κ_control) + 2I', rCtl + (surfR ? sr.corner : 1) * from('controls', i))
  const R = cardR(d)
  for (const f of P.nest) {
    const [dd, rr] = X.nested(d, R, f)
    add('curvature', `nest f=${f} in card-${dName}`, flatR ? `${levelR ? 'r(κ_control): one level in' : 'r(κ_control)'}, 0 when flush` : 'R − f·d', flatR ? (f === 0 ? 0 : levelR ? from('controls', X.radius(k.control, density)) : rCtl) : rr)
    add('frame', `nest f=${f} depth`, '(1 − f)·d', dd)
  }
  // A panel of controls is a card at depth 2I.
  add('curvature', `R panel (card at 2I)  κ=${flatR ? k.control : k.card}`, flatR ? flatExpr : '2I + min(r(κ_card), soft)', flatR ? rCtl : from('controls', 2 * i) + rc)
  for (const [l, v] of Object.entries(P.levels)) add('frame', `${l} inset`, `${typeof v === 'number' ? v : pageLevel(P)}·I`, from('controls', X.levelInset(l, density)))
  // Card depth follows density: d_δ = d + depthStep·(I_δ − I_default). The gaps below use it.
  { const de = d + ({ ...PRESETS.standard.spacing, ...P.spacing }.depthStep) * (i - X.I('default'))
  if (Math.abs(de - d) > 1e-9) add('frame', `card-${dName} at ${density}`, 'd + depthStep·(I − I_default)', de) }
  // The dialog's depth as a row, so a kit can read it as a token: d_d = dialogRatio · the density's card depth, snapped
  // as containers() snaps it (whole px when crisp, else ½q). The same value as the "Dialog, sheet" line of --containers.
  { const sp = { ...PRESETS.standard.spacing, ...P.spacing }, snap = (x) => (exact ? x : P.crisp === false ? Math.round(x * 2) / 2 : roundEven(x * u) / u)
    add('frame', 'dialog inset', sp.dialog !== undefined ? 'd_d, the preset\'s own line' : `d_d = ${sp.dialogRatio}·d`, sp.dialog ?? snap(sp.dialogRatio * snap(d + sp.depthStep * (i - X.I('default'))))) }
  // Inside a container the gap is half its depth; a header (an unpainted title row) is spaced as any child, the full
  // depth below as above, so its text has d + I on both sides; only a painted, flush title band gives back the row's
  // inset I (optical). The gap before an action row is the full depth. Every gap snaps to ½q.
  // Three label levels, three gaps: groups in a card sit d apart, blocks inside a group d/2, a group caption I above its
  // content, a field label g_c above its control.
  add('gap', `groups in card-${dName}`, 'd', d)
  add('gap', `blocks in a group, card-${dName}`, 'd/2', d / 2)
  add('gap', 'group caption → content', 'I', i)
  add('gap', `header → content card-${dName}`, 'd', d)
  add('gap', `band → content card-${dName}`, 'max(0, d/2 − I)', Math.max(0, d / 2 - i))
  add('gap', `separate rows card-${dName}`, exact ? 'd/4' : 'd/4, snapped to ½q', exact ? d / 4 : Math.round(d / 2) / 2)
  add('gap', `before actions card-${dName}`, 'd', d)
  // Fields sit 2I apart, as table columns do; label and help text sit g_c from the control.
  add('gap', 'between form fields', spc.groupGap === undefined ? '2I (as table columns)' : "the preset's own line", spc.groupGap ?? 2 * i)
  { const fg = ({ ...PRESETS.standard.spacing, ...P.spacing }).fieldGap
    add('gap', 'label → control, control → help', fg === undefined ? 'g_c' : 'the field gap, the preset\'s own line', fg ?? from('controls', gc)) }
  // A field with its label, help and the actions that submit it alone is one group: g_c inside, the gap between groups around it (never under 3 g_c).
  add('gap', 'around a field group', 'max(d, 3g_c): the gap between groups', Math.max(d, 3 * from('controls', gc)))
  add('border', `card-${dName} inner padding`, 'd − b', d - b * u / uT(T))
  add('border', `card-${dName} inner radius`, 'R − b', Math.max(0, R - b * u / uT(T)))
  for (const w of ['dialog', 'panel', 'rail']) if (P.widths[w] !== undefined) add('width', w, `${P.widths[w]}`, P.widths[w])
  if (P.widths.panel !== undefined) add('width', 'collapse', '2 × panel: two panels side by side', 2 * P.widths.panel)
  const base = 40
  for (const [name, [aw, ah]] of Object.entries(P.aspects ?? PRESETS.standard.aspects)) add('media', `${name} ${aw}:${ah} height at w = ${base}`, `w · ${ah}/${aw}`, (base * ah) / aw)

  // Stratum 4, layout: pages, grids, regions. Reads the minimum card width.
  T = 'layout'
  // The page follows the container rule: the gutter between columns and cards is half the margin, snapped to ½q.
  // A stepped margin takes its level from the page width; the gutter stays half the base margin, so columns do not jump at a step.
  const lp = pageLevel(P, width), stepped = typeof P.levels.page !== 'number', M = lp * from('controls', i)
  // Under a probe, G reads I before its nudge: G has its own snap, so a nudge of I must not move it across a rounding.
  const iG = i - (P[SNAP]?.nudge?.[`inset.${density}`] ?? 0) / uT('controls')
  let G = pageGutter(P, from('controls', exact ? i : iG))
  if (P[SNAP] && P.grid?.gutter === undefined && !exact) {
    // G is M/2 snapped to ½q, half up: round(ℓ·I, q) / 2 in px, read by emit() from the snap of I.
    const pr = P[SNAP], uL = uT(T), dx = pr.nudge?.G ?? 0
    pr.seen.G = { of: `inset.${density}`, k: pageLevel(P), px: G * uL, step: uL }
    if (dx) G += dx / uL
  }
  add('grid', 'M', stepped ? `${lp}I (${width == null ? 'base' : `at ${width}px`}; ${P.levels.page.narrow}I under ${(P.marginSteps ?? PRESETS.standard.marginSteps)[0]}px, ${P.levels.page.wide}I from ${(P.marginSteps ?? PRESETS.standard.marginSteps)[1]}px)` : `${lp}I`, M)
  add('grid', 'G', P.grid?.gutter !== undefined ? 'the preset\'s own line' : exact ? 'M/2' : 'M/2, snapped to ½q', G)
  if (P.grid?.compactFloor !== undefined) add('grid', 'M compact', `max(G, ${fmt(P.grid.compactFloor)}S): a narrow page's edge, never under a focus ring's room; no tier multiplies it`, Math.max(G, P.grid.compactFloor * from('controls', S)))
  // A gutterless grid: the columns touch, and what is placed on them pads itself by the column inset (half the gutter).
  if (P.grid?.inset !== undefined) add('grid', 'column inset', 'G/2: what sits on a column pads itself; the columns have no gap', P.grid.inset)
  if (P.grid?.columns !== undefined) add('grid', 'columns', `${P.grid.columns}`, P.grid.columns, true)
  // Between columns: G, or nothing where the grid is gutterless and what sits on a column pads itself.
  const Gc = P.grid?.inset !== undefined ? 0 : G
  { const sg = ({ ...PRESETS.standard.spacing, ...P.spacing }).surfaceGap
    add('gap', 'card', sg === undefined ? 'G' : "the preset's own line: the gap between surfaces", sg ?? G) }
  if (P.spaceTiers) { const sb = P.sectionBase ?? preset.dials?.cardDepth, base = isLine(sb) ? lineAt(sb, n) / uT(T) : from('controls', S)
    add('gap', 'section', 'tier × the card depth before the tier (S): above a heading that starts a section of text', base * (P.spaceFactor ?? 1)) }
  // The flow of a page is spaced in body sizes, whole px when crisp: it does not move with density.
  { const fl = { ...PRESETS.standard.flow, ...P.flow }, uL = uT(T), pr = P[SNAP]
    const fq = (m, key) => {
      if (exact) return (m * n) / uL
      if (P.crisp === false) return Math.round(m * n / uL * 2) / 2
      const v = roundEven(m * n) / uL
      if (!pr) return v
      pr.seen[`flow.${key}`] = { raw: m * n, px: v * uL, step: 1 }
      return v + (pr.nudge?.[`flow.${key}`] ?? 0) / uL
    }
    for (const [name, key] of [['kicker to heading', 'kicker'], ['heading to text', 'heading'], ['paragraphs', 'paragraph'], ['text to actions', 'actions'], ['action to note', 'note']]) add('flow', name, `${fl[key]}·F`, fq(fl[key], key))
    add('flow', 'section padding', `${fl.section}·F above and below`, fq(fl.section, 'section')) }
  add('width', 'viewport margin', `${P.viewportMargin}`, P.viewportMargin)
  if (P.widths.measure !== undefined) add('width', 'measure', `${P.widths.measure}`, P.widths.measure)
  // A shell: a preset that gives a header height declares one, and the width at which its side panel docks beside the text follows.
  if (P.widths.header !== undefined) {
    add('width', 'header', `${P.widths.header}`, P.widths.header)
    if (P.widths.panel !== undefined && P.widths.measure !== undefined) add('width', 'docking width', 'panel + measure + 2M: under it the panel does not fit beside a full measure', from('containers', P.widths.panel) + P.widths.measure + 2 * M)
  }
  if (width && columns) {
    const W = width / uT(T)
    add('grid', `w  W=${width}px N=${columns}`, Gc ? '(W − 2M − (N−1)G)/N' : '(W − 2M)/N: the columns touch', (W - 2 * M - (columns - 1) * Gc) / columns)
    add('grid', 'N_max', Gc ? `⌊(W − 2M + G)/(${P.columnMin} + G)⌋` : `⌊(W − 2M)/${fmt(P.columnMin)}⌋`, Math.floor((W - 2 * M + Gc) / (P.columnMin + Gc)), true)
  }
  for (let kc = 1; kc <= 6; kc++) add('breakpoint', `${kc} column${kc > 1 ? 's' : ''}`, Gc ? `k·w_min + (k − 1)G + 2M, w_min ${P.columnMin}` : `k·w_min + 2M, w_min ${fmt(P.columnMin)}: the columns touch`, kc * P.columnMin + (kc - 1) * Gc + 2 * M)
  const Ms = { ...PRESETS.standard.measure, ...P.measure }
  for (const [kname, c] of Object.entries(Ms)) add('measure', `${kname} (${c} ch)`, 'c · charWidth · F', (c * fm.charWidth * n) / uT(T))

  return only ? rows.filter((x) => x.stratum === only || (only !== 'unit' && x.stratum === 'unit' && x.group === 'scale')) : rows
}

/**
 * The container spacing ladder: padding, gap, radius and height for every container, inside out.
 * Each cell is a list of { e: expression, q }. Every gap is half its container's padding, the full padding before
 * actions, g_c, 0, or the item inset; a page section's are the flow gaps, multiples of F. Card depth follows density; insets, gutter and gaps land on whole px (crisp).
 */
export function containers({ preset = PRESETS.standard, n = 14, density = 'default', kappa = {}, cardDepth: cardDepthArg, popoverDepth, dialogDepth, nest } = {}) {
  const P = crisp(preset, n, density), X = system(P), u = X.q(n), exact = P.exact === true
  const rawD = cardDepthArg ?? (isLine(preset.dials?.cardDepth) ? preset.dials.cardDepth : 4), cardDepth = isLine(rawD) ? lineAt(rawD, n) / u : rawD
  const sp = { ...PRESETS.standard.spacing, ...P.spacing }
  const half = (x) => Math.round(x * 2) / 2, f = nest ?? sp.nest
  // Lengths that are not built from I or g_c (depths, gaps) snap to whole px when crisp, else to ½q.
  const snap = (x) => (exact ? x : P.crisp === false ? half(x) : roundEven(x * u) / u)
  const ks = P.softAnchor, k = { control: ks, frame: ks, card: ks, panel: ks, ...P.dials?.kappa, ...kappa }
  const I = X.I(density), gc = P.gutter, mc = X.mc(density), S = P.slot, h = X.h(density), ho = S + 2 * gc, a = P.icons.md
  // Card depth moves with density, one q per step in the standard preset: d_δ = d + depthStep·(I_δ − I_default).
  const d = snap(cardDepth + sp.depthStep * (I - X.I('default')))
  const dp = popoverDepth ?? sp.popover ?? snap(sp.popoverRatio * d), dd = dialogDepth ?? sp.dialog ?? snap(sp.dialogRatio * d)
  const r = X.radius(k.control, density), ro = X.inward(r, mc)
  const dcq = X.dc(density), rf = Math.min(X.radius(k.frame, density), P.soft), rrow = X.inward(rf, dcq)
  const rk = Math.min(X.radius(k.card, density), P.soft), surfR = P.cardRadius === 'surface', levelR = P.cardRadius === 'level' || surfR
  const R = (x, lv = 1) => (surfR ? h / 2 + (lv - 1) * I : levelR ? r + lv * I : x === 0 || rk === 0 ? X.radius(k.card, density) : x + rk)
  const b = ({ ...PRESETS.standard.border, ...P.border }).width / u
  const layoutUnit = stratumUnit(P, 'layout', n)
  const pageGap = pageGutter(P, I * stratumUnit(P, 'controls', n) / layoutUnit) * layoutUnit / u
  const lvl = (l) => Math.min(P.levelGutterCap, l * I), L = P.levels
  const off = I + (S - a) / 2, nd = snap((1 - f) * d), nR = f === 0 ? 0 : levelR ? r : X.inward(R(d), d - nd)
  const c = (e, q) => ({ e, q })
  const fl = { ...PRESETS.standard.flow, ...P.flow }, flow = (m) => snap(m * n / u)   // a multiple of F, in q
  const row = (stratum, container, members, pad, gap, radius, height) => ({ stratum, container, members, pad, gap, radius, height })
  return [
    // No wrappers: padding follows what sits at each edge (text 2I, icon I); an icon owns an S-square box with its glyph a
    // centred, a margin of (S − a)/2; icon and label are I apart. Glyph at I + (S − a)/2, label after an icon at 2I + S.
    row('controls', 'Button, input, select', 'padding by edge: text 2I, icon I; icon box S; label is a bare text node', [c('block I', I), c('text edge T = 2I', 2 * I), c('icon edge I', I), ...(sp.buttonEnd === undefined ? [] : [c("a button's empty end, its own line", sp.buttonEnd)])], [c('icon box ↔ label I', I), c('glyph margin (S − a)/2', (S - a) / 2)], [c('r(κ)', r)], [c('h = S + 2I', h), c('icon box S', S)]),
    row('controls', 'Icon button', 'square control: icon edge on both sides; any icon size centres in the S box', [c('icon edge I', I)], [c('glyph margin (S − a)/2, a.md', (S - a) / 2), ...['sm', 'lg', 'full'].filter((t) => P.icons[t] !== undefined).map((t) => c(`a.${t}`, (S - P.icons[t]) / 2))], [c('r', r)], [c('h × h = I + S + I', h)]),
    // One left edge: an unframed choice row (checkbox, radio, switch) has no shape around it, so its mark is the visible edge
    // and starts on the content edge, with headings, captions and shapes. The label follows at I + (S − a)/2.
    row('controls', 'Choice row', 'checkbox, radio, switch: the mark is the visible edge and starts on the content edge', [c('to the mark: 0, on the content edge', 0), c('to a switch track: 0', 0)], [c('mark ↔ label I + (S − a)/2', I + (S - a) / 2)], [c('checkbox r_mark, radio round', P.marks.checkRadius)], [c('row h', h), c('mark a', a)]),
    row('controls', 'Inline control', 'chip, tag: standalone, shorter than a control', [c('g_c', gc), c('I', I)], [], [c('r_o = r − m_c', ro)], [c('h_o = S + 2g_c', ho)]),
    // A button inside an input (clear, reveal, a stepper, an addon) is an item in a host: it takes the item height and inset.
    row('controls', 'Hosted control', 'a button inside an input: an item in a host', [c('inset (h − item)/2 = d_c', X.hostPad(density))], [c('0, or g_c between two', 0)], [c('r − d_c', X.inward(r, X.hostPad(density)))], [c('item h − 2d_c', X.frameRow(density))]),
    row('controls', 'Control row', 'form actions, toolbar of separate buttons, the two halves of a split button', [c('0', 0)], [sp.rowGap === undefined ? c('min(cap, I)', lvl(1)) : c("the preset's own line", sp.rowGap)], [c('r each', r)], [c('h', h)]),
    row('controls', 'Joined controls', 'button group: one shape, shared edges, the ring drawn inside', [c('0', 0)], [c('0, shared edge', 0)], [c('r outside, 0 inside', r)], [c('h', h)]),
    // Segments and menu rows share the item height (h − 2d_c by default); the h-tall host pads what is left, (h − item)/2 = d_c.
    row('collections', 'Segmented control, tab list', 'a host of joined controls', [c('(h − item)/2 = d_c', X.hostPad(density))], [c('0', 0)], [c('host r', r), c('segment r − d_c', X.inward(r, X.hostPad(density)))], [c('host h', h), c('segment h − 2d_c', X.frameRow(density))]),
    row('collections', 'Listbox, menu, select popup', 'a frame of rows', [c(typeof P.frameDepth === 'number' ? 'd_c' : `d_c = ${P.frameDepth}`, dcq), c('rows inline: T − d_c (text at T)', 2 * I - dcq), c('inside the border d_c − b', dcq - b)], [c('rows 0', 0), c('separator g_c each side', gc), c('popup offset from its trigger d_c', dcq)], [c('r_f = min(r, soft)', rf), c('rows r_f − d_c', rrow)], [c(P.frameRow === 'h' ? 'rows h' : P.frameRow === 'h_o' ? 'rows h_o = S + 2g_c' : P.frameRow === 'm_c' ? 'rows S + 2m_c' : 'rows h − 2d_c', X.frameRow(density))]),
    // Lists and tables take the control radius r on their outline (rows clip to it) and use the control's insets: they share the content edge with buttons and inputs, and
    // their edge cells pad T = 2I, so cell text lines up with a button label above or below. Hairlines sit inside the row.
    row('collections', 'List, flush', 'rows with hairlines in an r-rounded outline; multi-line rows pad I above and below', [c('0, on the content edge', 0), c('text at T = 2I, as a button label', 2 * I)], [c('0, hairline inside the row', 0)], [c('outline r, as a button; rows clip', r)], [c('rows h', h)]),
    // A table row is a host: a control in a cell takes the item height and sits (h − item)/2 = d_c from the row edges.
    row('collections', 'Table', 'r-rounded outline; header and data rows; may run its own density', [c('0, on the content edge', 0), c('cells I each side', I), c('edge cells T = 2I, as a button label', 2 * I)], [c('columns 2I', 2 * I), c('rows 0, hairline inside the row', 0)], [c('outline r, as a button; rows clip', r)], [c('rows and header h', h), c(`control in a cell: item ${P.frameRow === 'h' ? 'h' : P.frameRow === 'h_o' ? 'h_o' : P.frameRow === 'm_c' ? 'S + 2m_c' : 'h − 2d_c'}`, X.frameRow(density)), c('its inset (h − item)/2 = d_c', X.hostPad(density))]),
    // An inset list (navigation, selectable list): an r-rounded outline, rows h tall (a button's height) in a d_c inset with a
    // concentric selection (r − d_c), and text at T = 2I from the list edge, where a button's label sits.
    row('collections', 'List, inset', 'navigation, selectable list: text at a button label inset', [c('d_c', dcq), c('items inline: T − d_c (text at T)', 2 * I - dcq)], [c('0, selection is a fill', 0)], [c('outline r', r), c('selection r − d_c', X.inward(r, dcq))], [c('rows h, as a button', h)]),
    // Fields sit 2I apart, the same gap as table columns (the control system's T); proximity groups each label with its control.
    // A field's control sits on the content edge like any control; its label and help text are inset T, over the value text.
    row('collections', 'Form', 'stacked fields: label, control, help text', [c('control on the content edge', 0), c('label and help at T, over the value', 2 * I)], [sp.groupGap === undefined ? c('between fields: 2I, as table columns', 2 * I) : c("between fields: the preset's own line", sp.groupGap), c(sp.fieldGap === undefined ? 'label → control g_c' : 'label → control: the field gap', sp.fieldGap ?? gc), c(sp.fieldGap === undefined ? 'control → help g_c' : 'control → help: the field gap', sp.fieldGap ?? gc)], [], [c('fields h', h)]),
    // Containers and layout share one rule: gap = depth / 2; under a header the full depth; under a painted band the gap gives back I; before actions it is the full depth.
    row('containers', 'Popover, tooltip', 'small floating card, d_p = ¾d', [c('d_p', dp)], [c('d_p / 2', snap(dp / 2))], [c(surfR ? 'h/2' : levelR ? 'r + I: one level out' : 'd_p + min(r, soft)', R(dp))], []),
    row('containers', 'Card', `header row h, its text on the content edge d (with captions, loose text and shapes); d = ${cardDepth}q at default, ${sp.depthStep}·ΔI per density step (depthStep); a panel of controls is a card at d = 2I`, [c('d', d)], [c('blocks in a group d / 2', snap(d / 2)), c('band → content max(0, d/2 − I)', snap(Math.max(0, d / 2 - I))), c('header → content d', d), c('rows d / 4', snap(d / 4)), c('before actions d', d), c('groups d', d), c('group caption → content I', I)], [c(surfR ? 'R = h/2' : levelR ? 'R = r + I: one level out' : 'R = d + min(r, soft)', R(d))], [c('title row h', h)]),
    row('containers', 'Nested card, well', `a card inside a card, f = ${f}`, [c('(1 − f)·d', nd)], [c('(1 − f)·d / 2', snap(nd / 2))], [c(levelR ? 'r: one level in' : 'R − f·d', nR)], []),
    row('containers', 'Dialog, sheet', 'modal card, d_d = 1½d', [c('d_d', dd)], [c('band → body max(0, d_d/2 − I)', snap(Math.max(0, dd / 2 - I))), c('header → body d_d', dd), c('body blocks d_d / 2', snap(dd / 2)), c('before actions d_d', dd)], [c(surfR ? 'h/2 + I' : levelR ? 'r + 2I: two levels out' : 'd_d + min(r, soft)', R(dd, 2))], [c('title row h', h)]),
    row('layout', 'Region', 'sidebar, toolbar band', [c(`${L.panel}·I`, L.panel * I)], [c(`${L.panel}·I / 2`, snap(L.panel * I / 2))], [c('0', 0)], []),
    // A page section shares the page's edge: it pads only above and below, so content never sits 2M in.
    row('layout', 'Page section', 'headings, text and actions in the flow of a page, spaced in F; shares the page edge', [c(`${fl.section}·F block`, flow(fl.section)), c('0 inline', 0)], [c(`flow: kicker → heading ${fl.kicker}·F`, flow(fl.kicker)), c(`flow: heading → text ${fl.heading}·F`, flow(fl.heading)), c(`flow: paragraphs ${fl.paragraph}·F`, flow(fl.paragraph)), c(`flow: text → actions ${fl.actions}·F`, flow(fl.actions)), c(`flow: action → note ${fl.note}·F`, flow(fl.note))], [c('0', 0)], []),
    row('layout', 'Page', 'grid of columns', [c(`M = ${pageLevel(P)}·I`, pageLevel(P) * I)], [P.grid?.gutter === undefined ? c('G = M / 2', pageGap) : c("G: the preset's own line", pageGap), ...(sp.surfaceGap === undefined ? [] : [c("between surfaces: the preset's own line", sp.surfaceGap)])], [c('0', 0)], []),
  ]
}

/**
 * A floating surface's width: its content, capped by its maximum, never narrower than the control that opens and fills it
 * (`anchor`, 0 when there is none), and in any case no wider than the viewport less a margin each side (all in one unit).
 */
export const floatingWidth = ({ content, max, W, margin, anchor = 0 }) => Math.max(0, Math.min(Math.max(anchor, Math.min(content, max)), W - 2 * margin))

/**
 * A popup's width under a preset's `popup` rule: its content in whole steps of the step (h), at least one, and at most
 * `steps` of them, past which an item ends in an ellipsis. Every width it returns is a whole multiple of the step.
 */
export const popupWidth = ({ content, step, steps }) => Math.min(Math.max(1, Math.ceil(content / step - 1e-9)), steps) * step

/** The gap from a mark to its label under iconGap 'mark': a mark k times the small icon stands k times the icon gap I off it. */
export const markGap = (k, I) => k * I

/** A floating surface's height: its content, capped by the viewport's height less a margin each side. Taller content scrolls inside. */
export const floatingHeight = ({ content, H, margin }) => Math.max(0, Math.min(content, H - 2 * margin))

/**
 * A grid for several column counts (equations.md › 8): a field of U units, a gutter and a margin of g units each, so the
 * page is U + 2g units and u = W / (U + 2g), snapped to the device grid (section 12). n columns fill the field in whole
 * units when n divides U + g; each is (U − (n − 1)·g) / n units. Lists every such n up to maxColumns with a column of at
 * least one unit.
 */
export function multiGrid({ field: U, gutter: g, width: W, dpr = 1, maxColumns = 12 }) {
  if (![U, g, W].every((x) => Number.isInteger(x) && x > 0)) throw new Error('--field, --gutter and --width must be whole numbers above 0')
  const exact = W / (U + 2 * g), u = snap(exact, dpr), counts = []
  for (let n = 1; n <= maxColumns; n++) {
    const units = (U - (n - 1) * g) / n
    if ((U + g) % n === 0 && units >= 1) counts.push({ n, units, px: units * u })
  }
  return { U, g, W, dpr, exact, u, margin: g * u, gutter: g * u, field: U * u, page: (U + 2 * g) * u, counts }
}

/**
 * The faults of a multiGrid() result: a listed count whose columns are not whole units or do not fill the field, and a
 * whole count up to the largest listed one that is missing. derive.test.mjs keeps a mutated grid as a negative control.
 */
export function multiGridFaults({ U, g, counts }) {
  const out = [], listed = new Set(counts.map((c) => c.n)), top = Math.max(0, ...listed)
  for (const { n, units } of counts) if (!Number.isInteger(units) || units < 1 || n * units + (n - 1) * g !== U) out.push(`n = ${n}: ${units} units does not fill a field of ${U} in whole units`)
  for (let n = 1; n <= top; n++) if (!listed.has(n) && (U + g) % n === 0 && (U - (n - 1) * g) / n >= 1) out.push(`n = ${n} divides U + g = ${U + g} but is not listed`)
  return out
}

/**
 * The control and collection identities, checked on derive() rows. Returns the names of those that fail, so a mutated
 * table must report them (derive.test.mjs keeps one as a negative control).
 */
export function checkIdentities(rows) {
  const v = (id) => rows.find((r) => r.id === id)?.q
  const near = (a, b) => a !== undefined && b !== undefined && Math.abs(a - b) < 1e-9
  const c = (id) => v('controls.control.' + id)
  const checks = {
    'h = S + 2I': near(c('h'), c('s') + 2 * c('i')),
    'm_c + g_c = I': near(c('m_c') + c('g_c'), c('i')),
    'h_o = S + 2g_c': near(c('h_o'), c('s') + 2 * c('g_c')),
    'T = 2I': near(c('t'), 2 * c('i')),
    'item + 2d_c = h': near(v('collections.rows.menu-row') + 2 * v('collections.frame.d_c'), v('collections.rows.row')),
    'ring outer radius = r + o + w': near(v('controls.focus.ring-outer-radius'), v('controls.curvature.r') + v('controls.focus.ring-offset-o') + v('controls.focus.ring-width-w')),
  }
  return Object.entries(checks).filter(([, ok]) => !ok).map(([k]) => k)
}

/**
 * Every row of derive() with the line it follows: { a, b } where px = a·n + b at n, n + 2 and n + 4, else null (a floor,
 * a cap, a snap or a curvature bend makes it piecewise there). Sampled, not symbolic, so it holds for any preset.
 */
export function lines(o = {}) {
  const n = o.n ?? (o.profile === 'linked' ? o.linked?.bodyPx ?? LINKED_DEFAULTS.bodyPx : 14), at = (k) => new Map(derive({ ...o, n: n + k }).map((r) => [r.id, r.px]))
  const p2 = at(2), p4 = at(4)
  return derive({ ...o, n }).map((r) => {
    const y0 = r.px, y2 = p2.get(r.id), y4 = p4.get(r.id)
    if ([y0, y2, y4].some((y) => y === undefined || Number.isNaN(y)) || Math.abs(y4 - y2 - (y2 - y0)) > 1e-9) return { ...r, line: null }
    const a = (y2 - y0) / 2, clean = ratio
    return { ...r, line: { a: clean(a), b: clean(y0 - a * n) } }
  })
}

/** x as the nearest ratio k / d with d up to 256 when it is one to 1e-7 (a third stays a third), else to 1e-9. */
export const ratio = (x) => { for (let d = 1; d <= 256; d++) { const k = Math.round(x * d); if (Math.abs(x * d - k) < 1e-7) return k / d } return Math.round(x * 1e9) / 1e9 }

/** A line as text: 4n − 26, 1.5n − 4, 3, n. */
export const lineText = (l) => (l === null ? 'not a line here' : l.a === 0 ? fmt(l.b) : `${l.a < 0 ? '−' : ''}${Math.abs(l.a) === 1 ? '' : fmt(Math.abs(l.a))}n${l.b === 0 ? '' : ` ${l.b < 0 ? '−' : '+'} ${fmt(Math.abs(l.b))}`}`)

/** The groups whose lengths must land on whole px. Text metrics, strokes, media ratios, targets and the measure are not held to it. */
export const WHOLE_GROUPS = ['control', 'icon', 'mark', 'track', 'curvature', 'frame', 'gap', 'rows', 'grid', 'width', 'focus', 'type', 'flow', 'breakpoint']
/** The groups --emit writes: the whole-px groups, the scale, and the border rows (a kit reads its inset inside the border, M − B). */
export const EMIT_GROUPS = ['scale', 'border', ...WHOLE_GROUPS]

/**
 * Where each length is a whole number of px, with nothing snapped: derive() runs with the preset's rounding off (crisp
 * false) at every whole n from `from` to `to`. Returns, per row that is ever fractional, the n at which it is whole and a
 * verdict: 'even n', 'odd n', 'never', or the list. `halfStep` are the rows whole at every even n (a line with a half
 * slope), `fractional` the rest. A preset names the rows it accepts in its `fractional` list: `unnamed` are those it does
 * not name, a fault, and `stale` the names that are whole after all.
 */
export function wholeness({ preset = PRESETS.standard, from, to = 24, ...o } = {}) {
  const P = { ...preset, crisp: false }, lo = from ?? preset.unit.nMin ?? 12, seen = new Map()
  const whole = (px) => Math.abs(px - Math.round(px)) < 1e-9
  for (let n = lo; n <= to; n++) for (const r of derive({ ...o, preset: P, n })) {
    if (Number.isNaN(r.px) || !WHOLE_GROUPS.includes(r.group)) continue
    if (!seen.has(r.id)) seen.set(r.id, { id: r.id, symbol: r.symbol, wholeAt: [], fractionalAt: [] })
    seen.get(r.id)[whole(r.px) ? 'wholeAt' : 'fractionalAt'].push(n)
  }
  const rows = [...seen.values()].filter((r) => r.fractionalAt.length).map((r) => ({ ...r, verdict: !r.wholeAt.length ? 'never' : r.wholeAt.every((n) => n % 2 === 0) && r.fractionalAt.every((n) => n % 2) ? 'even n' : r.wholeAt.every((n) => n % 2) && r.fractionalAt.every((n) => n % 2 === 0) ? 'odd n' : `n = ${r.wholeAt.join(', ')}` }))
  // A preset names the rows it accepts as not whole at every n (`fractional`); any other is a fault.
  const named = new Set(preset.fractional ?? [])
  return { from: lo, to, checked: seen.size, halfStep: rows.filter((r) => r.verdict === 'even n'), fractional: rows.filter((r) => r.verdict !== 'even n'), unnamed: rows.filter((r) => !named.has(r.id)), stale: [...named].filter((id) => !rows.some((r) => r.id === id)) }
}

/**
 * What a kit reads: one entry per row that is a line, with its custom property, the declaration that computes it from
 * the font size of the element that uses it (1em, left unresolved in an unregistered property), and its fallback at n = 16 as an exact ratio in em (never truncated digits).
 * With o.scope = 'F' each declaration reads var(--F) in place of 1em: a registered length the scope sets to its own 1em (scopeCss).
 */
export function emit(o = {}) {
  if (o.profile !== undefined && o.profile !== 'linked') {
    if (!Object.hasOwn(PRESETS, o.profile)) throw new Error(`unknown profile "${o.profile}"`)
    o = { ...o, preset: PRESETS[o.profile], profile: undefined }
  }
  // A space tier is written in its own font size: a tier scope sets 1em to its F, so the tier's multipliers apply and
  // its text step does not (n here is that F).
  if (o.space !== undefined) o = { ...o, preset: applySpace(o.preset ?? PRESETS.standard, o.space), space: undefined }
  if (o.scope !== undefined && !/^[a-zA-Z_][\w-]*$/.test(o.scope)) throw new Error('--scope is a custom property name without its leading --, such as F')
  if (o.profile === 'linked') {
    if (o.stratum) throw new Error('emit the full linked profile so every CSS dependency is present')
    return lines(o).map((row) => ({ ...row, text: row.expr, fallback: row.px + 'px' }))
  }
  const u = o.scope ? `var(--${o.scope})` : '1em'
  // lines() keeps a slope to 1e-9, so a third is 0.333333333: a ratio is found to 1e-6 and written exact.
  const frac = (x) => { for (let d = 1; d <= 256; d++) if (Math.abs(x * d - Math.round(x * d)) < 1e-6) return d === 1 ? `${Math.round(x)}` : `calc(${Math.round(x * d)} / ${d})`; return null }
  const out = [], names = new Set(), ring = specialEmit(o, u), at16 = ring ? new Map(derive({ ...o, n: 16 }).map((r) => [r.id, r.px])) : null
  const span = bounds(o), byN = new Map(span.map((n) => [n, new Map(derive({ ...o, n }).map((r) => [r.id, r.px]))]))
  let snaps
  for (const r of lines(o)) {
    const rg = ring?.[r.id]
    if ((!r.line && !rg) || Number.isNaN(r.px) || !EMIT_GROUPS.includes(r.group)) continue
    // A line held by a floor or a cap at some n is written as max()/min()/clamp() around it; a length built on snapped
    // constants as its line plus each snap in CSS round() (snapEmit). A row that neither gives at every n from unit.nMin
    // to 24 is written, when it is a nested corner, through the rows it reads (nestEmit), else keeps its line, marked
    // approximate with the n where it is off.
    const samples = span.map((n) => [n, byN.get(n).get(r.id)])
    const fl = rg ? null : bound(r.line, samples, (n) => derive({ ...o, n }).find((x) => x.id === r.id)?.px)
    const sn = rg || fl ? null : (snaps ??= snapEmit(o, span, u))(r.id)
    const ne = rg || fl || sn ? null : nestEmit(r.id, byN)
    const off = rg || fl || sn || ne ? null : samples.filter(([n, y]) => Math.abs(lineAt(r.line, n) - y) > 1e-6).map(([n]) => n)
    const name = `--${r.id.replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}`
    if (names.has(name) || name === `--${o.scope}`) throw new Error(`emit: two rows would share the name ${name}`)
    names.add(name)
    // The fallback is the line at 16, the px there (the line runs through n 14, 16 and 18); a line with no exact ratio is not emitted.
    const em = rg ? at16.get(r.id) / 16 : (r.line.a * 16 + r.line.b) / 16, ratio = frac(em)
    if (ratio === null) continue
    const approximate = off ? `derive() is off this line at n ${off.join(', ')}` : undefined
    out.push({ id: r.id, name, line: rg || sn || ne || fl?.lo || fl?.hi ? null : r.line, text: rg ? rg.text : fl ? fl.text : sn ? sn.text : ne ? ne.text : `approximate: ${approximate}; ${lineText(r.line)}`, px: r.px, css: rg ? rg.css : fl ? fl.css(u) : sn ? sn.css : ne ? ne.css : css(r.line, u), ...(approximate ? { approximate } : {}), fallback: em === 0 ? '0em' : `${ratio}${ratio.startsWith('calc') ? '' : 'em'}`.replace(/^calc\((.+)\)$/, 'calc($1 * 1em)') })
  }
  // A nested corner reads its rows through var(), so each of them must be emitted too.
  for (const e of out) for (const m of e.css.matchAll(/var\((--[\w-]+)\)/g)) if (NEST_ROWS.some(([id]) => id === e.id) && m[1] !== `--${o.scope}` && !names.has(m[1])) throw new Error(`emit: ${e.name} reads ${m[1]}, which is not emitted`)
  // A preset with the six-role scale (affine) has no single label role, yet kit components still read --unit-type-label
  // and its line: each stays as an alias of label-md, the role the old label was (f − 2 at md), placed right after it.
  // `alias` names the row it reads, so a check that resolves names to derive() rows reads that one.
  const at = out.findIndex((e) => e.id === 'unit.type.label-md-line')
  if (at >= 0 && !out.some((e) => e.id === 'unit.type.label')) {
    const al = (id, to) => { const t = out.find((e) => e.id === to); return { ...t, id, name: `--${id.replace(/\./g, '-')}`, line: null, alias: to, css: `var(--${to.replace(/\./g, '-')})`, text: `${to.split('.').pop()}, under the name kit components read` } }
    out.splice(at + 1, 0, al('unit.type.label', 'unit.type.label-md'), al('unit.type.label-line', 'unit.type.label-md-line'))
  }
  return out
}

/** x rounded to a multiple of s, half to even as crisp() rounds (CSS round() goes half up): the half-up result, less s at a tie where it is an odd multiple. */
const evenCss = (x, s) => {
  const y = `round(nearest, ${x}, ${s})`, t = `(${x} - round(down, ${x}, ${s}))`
  return `calc(${y} - min(${s} - clamp(0px, max(${t} - ${s} / 2, ${s} / 2 - ${t}) * 1000000, ${s}), mod(${y}, 2 * ${s})))`
}

/**
 * The rows built on snapped constants (the slot, the insets, g_c, d_c, the icons, the page gutter G, the flow), as CSS.
 * derive() runs under a probe (SNAP) at each n, once as is and once per snap with that snap nudged, so each row reads as
 * its rest plus k times each snap; the rest is a line in n. Where the k change with n (a corner that bends from one
 * inset to another), the row is the max() or min() of its pieces. Returns id → { css, text } or null.
 */
function snapEmit(o, span, u) {
  const preset = o.preset ?? PRESETS.standard, dx = 1 / 64, clean = (x) => Math.round(x * 1e6) / 1e6
  const at = (n, nudge) => { const pr = { nudge, seen: {} }; return { px: new Map(derive({ ...o, n, preset: { ...preset, [SNAP]: pr } }).map((r) => [r.id, r.px])), seen: pr.seen } }
  const B = new Map(span.map((n) => [n, at(n, {})])), names = [...new Set(span.flatMap((n) => Object.keys(B.get(n).seen)))]
  if (!names.length) return () => null
  const N = new Map(span.map((n) => [n, Object.fromEntries(names.map((s) => [s, at(n, { [s]: dx }).px]))]))
  const fit = (pts) => { if (pts.length === 1) return { a: 0, b: clean(pts[0][1]) }; const [[n0, y0], [n1, y1]] = [pts[0], pts.at(-1)], a = (y1 - y0) / (n1 - n0), l = { a: clean(a), b: clean(y0 - a * n0) }; return pts.every(([n, y]) => Math.abs(l.a * n + l.b - y) < 1e-6) ? l : null }
  // Each snap in CSS: a line rounded half to even to its step, or G, round(ℓ·I, q) / 2 half up.
  const src = {}
  for (const s of names) {
    const seen = span.map((n) => [n, B.get(n).seen[s]])
    if (seen.some(([, v]) => !v)) { src[s] = null; continue }
    if (s !== 'G') { const L = fit(seen.map(([n, v]) => [n, v.raw])), st = new Set(seen.map(([, v]) => v.step)); src[s] = L && st.size === 1 ? evenCss(css(L, u), `${[...st][0]}px`) : null; continue }
    const q = fit(seen.map(([n, v]) => [n, v.step])), k = new Set(seen.map(([, v]) => v.k)), of = new Set(seen.map(([, v]) => v.of))
    src[s] = q && k.size === 1 && of.size === 1 ? `calc(round(nearest, ${num([...k][0])} * ${src[[...of][0]] ?? 'none'}, ${css(q, u)}) / 2)` : null
    if (src[s]?.includes('none')) src[s] = null
  }
  const label = { slot: 'S', gutter: 'g_c', frameDepth: 'd_c', G: 'G' }, sym = (s) => label[s] ?? s.replace(/^inset\./, 'I_').replace(/^icons\./, 'a_').replace(/^flow\./, 'F·')
  return (id) => {
    const per = span.map((n) => {
      const b = B.get(n), y = b.px.get(id), k = Object.fromEntries(names.map((s) => [s, clean((N.get(n)[s].get(id) - y) / dx)]).filter(([, v]) => v !== 0))
      return { n, y, k, rest: y - Object.entries(k).reduce((t, [s, v]) => t + v * b.seen[s].px, 0) }
    })
    if (per.every((p) => !Object.keys(p.k).length) || per.some((p) => Number.isNaN(p.y))) return null
    const groups = new Map()
    for (const p of per) { const key = JSON.stringify(Object.entries(p.k).sort()); if (!groups.has(key)) groups.set(key, { k: p.k, pts: [] }); groups.get(key).pts.push([p.n, p.rest]) }
    const forms = [...groups.values()].map((g) => ({ k: g.k, rest: fit(g.pts) }))
    if (forms.some((f) => !f.rest || Object.keys(f.k).some((s) => !src[s]))) return null
    const val = (f, n) => f.rest.a * n + f.rest.b + Object.entries(f.k).reduce((t, [s, v]) => t + v * B.get(n).seen[s].px, 0)
    const pick = forms.length === 1 ? 'one' : ['max', 'min'].find((m) => per.every((p) => Math.abs(Math[m](...forms.map((f) => val(f, p.n))) - p.y) < 1e-6))
    if (!pick || (pick === 'one' && !per.every((p) => Math.abs(val(forms[0], p.n) - p.y) < 1e-6))) return null
    // A product such as 2 * round(…) is valid only inside a math function, so a lone scaled snap is wrapped in calc().
    const term = (f) => { const t = [...(f.rest.a || f.rest.b ? [css(f.rest, u)] : []), ...Object.entries(f.k).map(([s, v]) => (v === 1 ? src[s] : `${num(v)} * ${src[s]}`))]; const scaled = !(f.rest.a || f.rest.b) && Object.values(f.k)[0] !== 1; return t.length === 1 && !scaled ? t[0] : `calc(${t.join(' + ')})` }
    const word = (f) => [...(f.rest.a || f.rest.b ? [lineText(f.rest)] : []), ...Object.entries(f.k).map(([s, v]) => `${v === 1 ? '' : fmt(v)}${sym(s)}`)].join(' + ')
    const snapsIn = [...new Set(forms.flatMap((f) => Object.keys(f.k)))].map(sym)
    return { css: pick === 'one' ? term(forms[0]) : `${pick}(${forms.map(term).join(', ')})`, text: `${pick === 'one' ? word(forms[0]) : `${pick}(${forms.map(word).join(', ')})`}; ${snapsIn.join(', ')} ${snapsIn.length > 1 ? 'each ' : ''}snapped as derive() snaps it` }
  }
}

/** The whole n emit() checks each row at: unit.nMin (12 when a preset names none) to 24, and n itself when it lies outside. */
const bounds = (o) => { const P = o.preset ?? PRESETS.standard, lo = Math.min(P.unit.nMin ?? 12, o.n ?? 24), hi = Math.max(24, o.n ?? 24); return Array.from({ length: hi - lo + 1 }, (_, i) => lo + i) }

/**
 * A row's line L with the floor and the cap it meets at the sampled n ([n, px] pairs): each a line fitted through the
 * samples where px is above L (the floor) or below it (the cap). When one whole n departs, px(n ± ½) gives the second
 * point, so a floor that is itself a line (n − 1 under a 2n − 12 leading) is not taken for a constant. Returns
 * { lo, hi, at(n), css(u), text } when max(lo, min(L, hi)) gives every sample, else null.
 */
function bound(L, samples, px) {
  const on = (l, n) => l.a * n + l.b, eps = 1e-9, clean = (x) => Math.round(x * 1e9) / 1e9
  const fit = (pts) => { if (!pts.length) return undefined; if (pts.length === 1) return { a: 0, b: clean(pts[0][1]) }; const [[n0, y0], [n1, y1]] = [pts[0], pts.at(-1)], a = (y1 - y0) / (n1 - n0); return { a: clean(a), b: clean(y0 - a * n0) } }
  const side = (s) => { const d = (n, y) => s * (y - on(L, n)) > eps, pts = samples.filter(([n, y]) => d(n, y)); if (pts.length !== 1) return pts
    const more = [pts[0][0] - 0.5, pts[0][0] + 0.5].map((n) => [n, px(n)]).filter(([n, y]) => typeof y === 'number' && d(n, y)); samples.push(...more); return [...pts, ...more].sort((p, q) => p[0] - q[0]) }
  const lo = fit(side(1)), hi = fit(side(-1))
  const at = (n) => { let x = on(L, n); if (lo) x = Math.max(x, on(lo, n)); if (hi) x = Math.min(x, on(hi, n)); return x }
  if (!samples.every(([n, y]) => Math.abs(at(n) - y) < 1e-6)) return null
  const css1 = (u) => (lo && hi ? `clamp(${css(lo, u)}, ${css(L, u)}, ${css(hi, u)})` : lo ? `max(${css(lo, u)}, ${css(L, u)})` : hi ? `min(${css(hi, u)}, ${css(L, u)})` : css(L, u))
  const text = lo && hi ? `clamp(${lineText(lo)}, ${lineText(L)}, ${lineText(hi)})` : lo ? `max(${lineText(lo)}, ${lineText(L)})` : hi ? `min(${lineText(hi)}, ${lineText(L)})` : lineText(L)
  return { lo, hi, at, css: css1, text }
}

/**
 * The nested corners emit() writes through the rows they read, [id, r, e, w]: inward(r, e) = clamp(r/2, max(r − e, e), r),
 * less w/2 and floored at 0 for a ring drawn inside. Used only for a row no line, floor, cap or snap gives (the 3px corner
 * of affine-editorial, whose inward step bends at 10 and 11px).
 */
const NEST_ROWS = [
  ['controls.curvature.r_o', 'controls.curvature.r', 'controls.control.m_c'],
  ['controls.curvature.r_s', 'controls.curvature.r', 'controls.control.i'],
  ['controls.focus.inset-ring-radius-hosted-option', 'controls.curvature.r', 'controls.control.m_c', 'controls.focus.ring-width-w'],
  ['collections.curvature.r_row', 'collections.curvature.r_frame', 'collections.frame.d_c'],
]

/** A NEST_ROWS row as CSS that reads r, e (and w) through var(): { css, text } when it gives derive() px at every sampled n (e above 0), else null. */
function nestEmit(id, byN) {
  const spec = NEST_ROWS.find(([x]) => x === id)
  if (!spec) return null
  const [, rId, eId, wId] = spec, v = (x) => `var(--${x.replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')})`, sym = (x) => ({ i: 'I', 'ring-width-w': 'w' })[x.split('.').pop()] ?? x.split('.').pop()
  const value = (m) => { const r = m.get(rId), e = m.get(eId), x = Math.min(r, Math.max(r / 2, r - e, e)); return wId ? Math.max(0, x - m.get(wId) / 2) : x }
  if (![...byN.values()].every((m) => m.get(eId) > 0 && Math.abs(value(m) - m.get(id)) < 1e-6)) return null
  const [R, E] = [v(rId), v(eId)], cl = `clamp(${R} / 2, max(${R} - ${E}, ${E}), ${R})`
  const [r, e] = [sym(rId), sym(eId)], word = `clamp(${r}/2, max(${r} − ${e}, ${e}), ${r})`
  return wId ? { css: `max(0px, ${cl} - ${v(wId)} / 2)`, text: `max(0, ${word} − ${sym(wId)}/2), read through ${r}, ${e} and ${sym(wId)}` } : { css: cl, text: `${word}, read through ${r} and ${e}` }
}

/** A preset key, never in JSON: crisp() leaves the focus ring without its floor and its snap, so emit() can read its lines. */
const RAW_RING = Symbol('raw ring')
/** The focus rows emit() writes as their raw line around w and o: [id, the share of w, the share of o]. */
const RING_ROWS = [['controls.focus.ring-width-w', 1, 0], ['controls.focus.ring-offset-o', 0, 1], ['controls.focus.ring-outer-radius', 1, 1], ['controls.focus.ring-centre-radius', 0.5, 1], ['controls.focus.clearance-needed', 1, 1]]

/**
 * The focus rows as CSS, keyed by row id: w = max(minWidth, its line) and, when crisp, w and o each round(…, 1px); a row
 * built on them is its raw line less its share of w and o, plus that share of the CSS w and o. Null when the raw ring is
 * not a line, or the ring needs neither floor nor snap (affine: w = 2 at every n), so its rows stay plain lines.
 */
function ringEmit(o, u = '1em') {
  const preset = o.preset ?? PRESETS.standard, F = { ...PRESETS.standard.focus, ...preset.focus }, crispOn = preset.crisp !== false
  const raw = new Map(lines({ ...o, preset: { ...preset, [RAW_RING]: true } }).map((r) => [r.id, r.line]))
  const Lw = raw.get(RING_ROWS[0][0]), Lo = raw.get(RING_ROWS[1][0]), min = F.minWidth ?? 0
  if (!Lw || !Lo || (!crispOn && Lw.a === 0 && Lw.b >= min)) return null
  const rnd = (x) => (crispOn ? `round(${x}, 1px)` : x)
  const W = rnd(min ? `max(${fmt(min)}px, ${css(Lw, u)})` : css(Lw, u)), O = rnd(css(Lo, u))
  const wText = `w = max(${fmt(min)}, ${lineText(Lw)})`, oText = `o = ${lineText(Lo)}`
  const out = {}
  for (const [id, kw, ko] of RING_ROWS) {
    const L = raw.get(id); if (!L) continue
    const rest = { a: L.a - kw * Lw.a - ko * Lo.a, b: L.b - kw * Lw.b - ko * Lo.b }, clean = (x) => Math.round(x * 1e9) / 1e9
    rest.a = clean(rest.a); rest.b = clean(rest.b)
    const terms = [...(rest.a || rest.b ? [css(rest, u)] : []), ...(kw ? [kw === 1 ? W : `${fmt(kw)} * ${W}`] : []), ...(ko ? [ko === 1 ? O : `${fmt(ko)} * ${O}`] : [])]
    out[id] = { css: terms.length === 1 ? terms[0] : `calc(${terms.join(' + ')})`, text: `${rest.a || rest.b ? `${lineText(rest)} + ` : ''}${[kw && `${kw === 1 ? '' : fmt(kw)}w`, ko && 'o'].filter(Boolean).join(' + ')}; ${kw ? wText : ''}${kw && ko ? ', ' : ''}${ko ? oText : ''}${crispOn ? `, ${kw && ko ? 'each ' : ''}to whole px` : ''}` }
  }
  return out
}
/** The rows emit() writes in their own form: the focus ring (ringEmit) and an ordered type scale (typeEmit). */
function specialEmit(o, u) {
  const all = { ...(ringEmit(o, u) ?? {}), ...(typeEmit(o, u) ?? {}) }
  return Object.keys(all).length ? all : null
}

/**
 * An ordered type scale (`typeOrder`) as CSS, keyed by row id: each role is the max() of the floor, its own line and,
 * from the `from` role up, the role below it plus the gap, read through that role's custom property, as the kit writes
 * it; each line is its role plus --unit-type-leading. Null when the preset has no typeOrder or a role is not a line.
 */
function typeEmit(o, u = '1em') {
  const P = o.preset ?? PRESETS.standard, O = P.typeOrder
  if (!O) return null
  const v = (id) => `var(--unit-type-${id})`, out = {}, at = O.roles.indexOf(O.from)
  for (const col of O.columns) {
    let prev
    for (const [i, role] of O.roles.entries()) {
      const id = `${role}-${col}`, m = P.type[id]?.[0]
      if (!isLine(m)) return null
      const L = { a: m.a, b: m.b }, g = role === 'display' ? O.displayGap : O.gap, up = i >= at && prev
      const parts = [`${fmt(O.floor)}px`, css(L, u), ...(up ? [`calc(${v(prev)} + ${fmt(g)}px)`] : [])]
      out[`unit.type.${id}`] = { css: `max(${parts.join(', ')})`, text: `max(${fmt(O.floor)}, ${lineText(L)}${up ? `, ${prev} + ${fmt(g)}` : ''})` }
      out[`unit.type.${id}-line`] = { css: `calc(${v(id)} + ${v('leading')})`, text: `${id} + leading` }
      prev = id
    }
  }
  return out
}

/**
 * --emit css --scope F: --F registered as a <length>, so each scope's computed --F is its own font size in px, set on
 * the scope selector with every line beside it, so a nested scope re-derives from its own n and an element with
 * another font size inside a scope reads the scope's lengths.
 */
function scopeCss(E, o) {
  const F = `--${o.scope}`, sel = o.scopeSelector ?? ':root, [data-scope]'
  return `/* ${o.preset.name ?? 'preset'}: every length as a line in ${F}, a registered length each scope (${sel}) sets to its own font size, so an element with another font size inside it reads the scope's lengths. */\n@property ${F} { syntax: "<length>"; inherits: true; initial-value: 16px; }\n${sel} {\n  ${F}: 1em;\n${E.map((e) => `  ${e.name}: ${e.css}; /* ${e.text} */`).join('\n')}\n}`
}
// Exact, not fmt's three decimals: a slope such as 1.5625 is written whole, and one that does not terminate, such as a
// third, as its ratio in parentheses, never truncated digits.
const num = (x) => {
  for (let d = 1; d <= 256; d++) {
    const k = Math.round(x * d)
    if (Math.abs(x * d - k) >= 1e-6) continue
    let e = d; while (e % 2 === 0) e /= 2; while (e % 5 === 0) e /= 5
    return e === 1 ? String(Math.round((k / d) * 1e9) / 1e9) : `(${k} / ${d})`
  }
  return String(Math.round(x * 1e9) / 1e9)
}
const px = (x) => { const t = num(x); return t.startsWith('(') ? `${t} * 1px` : `${t}px` }
const css = ({ a, b }, u = '1em') => (a === 0 ? (num(b).startsWith('(') ? `calc(${px(b)})` : px(b)) : `calc(${num(a)} * ${u}${b === 0 ? '' : ` ${b < 0 ? '-' : '+'} ${px(Math.abs(b))}`})`)

/** A row's stable id: stratum.group.symbol, lower-case, with runs of other characters as one hyphen. */
export const rowId = (stratum, group, symbol) => [stratum, group, symbol].map((x) => String(x).toLowerCase().replace(/κ=[0-9.]+/g, '').replace(/[^a-z0-9_.+]+/g, '-').replace(/^-|-$/g, '')).join('.')

// In layout units, half the base margin snaps to half a unit unless the preset is exact.
function pageGutter(P, inset) {
  const margin = pageLevel(P) * inset
  return P.grid?.gutter ?? (P.exact ? margin : Math.round(margin)) / 2
}

/** The page level ℓ_page at a page width: a number, or the narrow, base or wide step of { narrow, base, wide } (base when no width is given). */
export function pageLevel(P, W) {
  const p = P.levels.page; if (typeof p === 'number') return p
  const [a, b] = P.marginSteps ?? PRESETS.standard.marginSteps
  return W == null ? p.base : W < a ? p.narrow : W < b ? p.base : p.wide
}

/** Keys a preset may carry besides those of PRESETS.standard. */
export const PRESET_EXTRA_KEYS = ['name', 'units', 'crisp', 'dials', '$comment', 'exact', 'grid', 'reasons', 'source', 'fractional', 'popup', 'iconGap', 'typeOrder', 'spaceTiers', 'ends', 'surfaceRadius', 'inputs']

/** Refuse a preset key the calculator does not read, so a typo never falls back to the standard preset unnoticed. */
export function validatePreset(p, where = 'preset') {
  const known = new Set([...Object.keys(PRESETS.standard), ...PRESET_EXTRA_KEYS])
  const near = (k) => [...known].map((x) => [x, lev(k.toLowerCase(), x.toLowerCase())]).sort((a, b) => a[1] - b[1])[0]
  const bad = Object.keys(p).filter((k) => !known.has(k))
  const pg = p.levels?.page, st = p.marginSteps
  if (pg !== undefined && typeof pg !== 'number' && !isLine(pg) && !(pg && ['narrow', 'base', 'wide'].every((k) => typeof pg[k] === 'number') && Object.keys(pg).length === 3)) throw new Error(`${where}: levels.page is a number, or { narrow, base, wide } with a number each`)
  if (st !== undefined && !(Array.isArray(st) && st.length === 2 && st.every((x) => typeof x === 'number') && st[0] < st[1])) throw new Error(`${where}: marginSteps is two page widths in px, the smaller first`)
  if (p.cardRadius !== undefined && !['concentric', 'control', 'level', 'surface'].includes(p.cardRadius)) throw new Error(`${where}: cardRadius is 'concentric', 'control', 'level' or 'surface'`)
  if (p.popup !== undefined && !(Number.isInteger(p.popup?.steps) && p.popup.steps > 0 && Object.keys(p.popup).length === 1)) throw new Error(`${where}: popup is { steps }, a whole number of steps of h above 0`)
  if (p.iconGap !== undefined && !['fixed', 'mark'].includes(p.iconGap)) throw new Error(`${where}: iconGap is 'fixed' or 'mark'`)
  if (p.rhythm !== undefined && !['formula', 'line'].includes(p.rhythm)) throw new Error(`${where}: rhythm is 'formula' or 'line'`)
  if (bad.length) throw new Error(`${where}: unknown key${bad.length > 1 ? 's' : ''} ${bad.map((k) => { const [x, dist] = near(k); return `"${k}"${dist <= 3 ? ` (did you mean "${x}"?)` : ''}` }).join(', ')}. Known keys: ${[...known].join(', ')}`)
  return p
}
const lev = (a, b) => { const m = Array.from({ length: a.length + 1 }, (_, i) => [i, ...new Array(b.length).fill(0)]); for (let j = 1; j <= b.length; j++) m[0][j] = j; for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) m[i][j] = Math.min(m[i - 1][j] + 1, m[i][j - 1] + 1, m[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); return m[a.length][b.length] }

function loadPreset(name) {
  if (name === 'linked') return { profile: 'linked' }
  if (!name || Object.hasOwn(PRESETS, name)) return PRESETS[name ?? DEFAULT_PRESET]
  let text
  try { text = readFileSync(name, 'utf8') } catch (e) {
    if (e.code !== 'ENOENT') throw e
    const names = [...Object.keys(PRESETS), 'linked'], [near, dist] = names.map((x) => [x, lev(name.toLowerCase(), x.toLowerCase())]).sort((a, b) => a[1] - b[1])[0]
    console.error(`unknown preset "${name}": use one of ${names.join(', ')} or a path to a preset JSON${dist <= 3 ? ` (did you mean "${near}"?)` : ''}`)
    process.exit(2)
  }
  const project = JSON.parse(text)
  if (Object.keys(project).length === 1 && Object.hasOwn(PRESETS, project.preset)) return PRESETS[project.preset]
  if (project.profile === 'linked') {
    if (Object.keys(project).some((k) => !['profile', 'linked'].includes(k))) throw new Error('a linked preset contains profile and linked')
    return { profile: 'linked', linked: linkedInputs(project.linked) }
  }
  return { ...PRESETS.standard, ...validatePreset(project, name) }
}

/** An archetype's dials, read here so parse stays synchronous; scripts/archetypes.mjs holds the rest. */
function archetypeDials(name) {
  const A = JSON.parse(readFileSync(new URL('../references/archetypes.json', import.meta.url), 'utf8')).archetypes
  if (!A[name]) throw new Error(`archetype "${name}" is not in references/archetypes.json. Known: ${Object.keys(A).join(', ')}`)
  return A[name].dials
}

function parse(argv) {
  // The four groups were tiers until they became strata: tier now names a space tier (product, content, brand), so
  // --tier is refused rather than read in the old sense.
  if (argv.includes('--tier')) { console.error('--tier is now --stratum (controls, collections, containers or layout); a tier is a space tier'); process.exit(2) }
  const get = (key) => { const at = argv.indexOf(`--${key}`); return at < 0 ? undefined : argv[at + 1] }
  if (argv.includes('--preset') && (!get('preset') || get('preset').startsWith('--'))) throw new Error('--preset needs a name or file')
  // An archetype's dials were measured and tuned on the standard preset, so it starts there unless a preset is named.
  let preset = loadPreset(get('preset') ?? (get('archetype') ? 'standard' : undefined))
  if (preset.profile === 'linked') {
    const keys = ['preset', 'linked', 'n', 'json', 'lines', 'emit', 'scope', 'scope-selector', 'stratum']
    for (const arg of argv.filter((x) => x.startsWith('--'))) {
      const k = arg.slice(2)
      if (!keys.includes(k)) throw new Error(`${arg} does not apply to linked spacing`)
      if (!['lines', 'json'].includes(k) && (!get(k) || get(k).startsWith('--'))) throw new Error(`${arg} needs a value`)
    }
    const extra = JSON.parse(get('linked') ?? '{}')
    linkedInputs(extra)
    const linked = linkedInputs({ ...preset.linked, ...extra, ...(get('n') ? { bodyPx: Number(get('n')) } : {}) })
    return { profile: 'linked', linked, n: linked.bodyPx, lines: argv.includes('--lines'), json: argv.includes('--json'),
      emit: get('emit'), scope: get('scope'), scopeSelector: get('scope-selector'), stratum: get('stratum') }
  }
  if (argv.includes('--linked')) throw new Error('--linked requires --preset linked')
  // An archetype brings its constants and dial defaults (references/archetypes.json); flags still override them.
  const arch = get('archetype') ? archetypeDials(get('archetype')) : undefined
  if (arch) preset = { ...preset, ...(arch.constants ?? {}), dials: { ...(preset.dials ?? {}), density: arch.density, kappa: { ...arch.kappa } } }
  // A preset may carry default dials (`dials`: kappa per stratum, cardDepth, density); flags override them.
  const D = preset.dials ?? {}
  const base = get('kappa') === undefined ? undefined : Number(get('kappa'))
  const kappa = Object.fromEntries(['control', 'frame', 'card', 'panel'].map((t) => [t, get(`kappa-${t}`) !== undefined ? Number(get(`kappa-${t}`)) : base ?? D.kappa?.[t] ?? preset.softAnchor]))
  const viewport = get('viewport') && Number(get('viewport'))
  return {
    preset, viewport, dpr: Number(get('dpr') ?? 1),
    archetype: get('archetype'), n: get('n') !== undefined ? Number(get('n')) : viewport ? fluidN(viewport, preset) : arch?.n ?? 14, density: get('density') ?? D.density ?? 'default', kappa,
    width: get('width') && Number(get('width')), columns: get('columns') && Number(get('columns')),
    cardDepth: get('card') !== undefined ? Number(get('card')) : isLine(D.cardDepth) ? undefined : D.cardDepth ?? 4, json: argv.includes('--json'), stratum: get('stratum'), space: get('space'),
    elevation: get('elevation'), layers: get('layers') && Number(get('layers')), scheme: get('scheme') ?? 'light',
    containers: argv.includes('--containers'),
    lines: argv.includes('--lines'), whole: argv.includes('--whole'), emit: get('emit'), scope: get('scope'), scopeSelector: get('scope-selector'), from: get('from') && Number(get('from')), to: get('to') && Number(get('to')),
    field: get('field') && Number(get('field')), gutter: get('gutter') && Number(get('gutter')), maxColumns: Number(get('max-columns') ?? 12),
    popoverDepth: get('popover') && Number(get('popover')), dialogDepth: get('dialog') && Number(get('dialog')), nest: get('nest') && Number(get('nest')),
  }
}

function printElevation(o) {
  const E = { ...PRESETS.standard.elevation, ...o.preset.elevation }
  const names = o.elevation === 'all' ? Object.keys(E.levels) : o.elevation === 'inset' ? Object.keys(E.inset.levels).map((l) => `inset-${l}`) : [isNaN(Number(o.elevation)) ? o.elevation : Number(o.elevation)]
  const u = system(o.preset).q(o.n)
  const all = names.map((level) => elevation({ preset: o.preset, level, layers: o.layers, scheme: o.scheme }))
  if (o.json) return console.log(JSON.stringify(all, null, 2))
  for (const e of all) {
    console.log(`## elevation ${e.level} (s = ${e.s}, ${e.layers.length} layers, ${e.scheme})\n\n| k | x | y | blur | spread | alpha | y px | blur px |\n|---|---|---|---|---|---|---|---|`)
    for (const l of e.layers) console.log(`| ${l.k} | ${fmt(l.x)}q | ${fmt(l.y)}q | ${fmt(l.blur)}q | ${fmt(l.spread)}q | ${fmt(l.alpha * 100)}% | ${fmt(l.y * u)} | ${fmt(l.blur * u)} |`)
    console.log(`\ncomposite alpha at contact: ${fmt(e.composite * 100)}%\n`)
  }
}

function printMultiGrid(o) {
  const m = multiGrid({ field: o.field, gutter: o.gutter, width: o.width, dpr: o.dpr, maxColumns: o.maxColumns })
  if (o.json) return console.log(JSON.stringify(m, null, 2))
  console.log(`## grid for several column counts: U = ${m.U}, g = ${m.g}, W = ${m.W}px\n`)
  console.log(`page U + 2g = ${m.U + 2 * m.g} units  u = W / ${m.U + 2 * m.g} = ${fmt(m.exact)}px, snapped at ${m.dpr}x: ${fmt(m.u)}px`)
  console.log(`margin = gutter = g·u = ${fmt(m.margin)}px  field U·u = ${fmt(m.field)}px  page ${fmt(m.page)}px${m.page !== m.W ? ` (${fmt(m.W - m.page)}px of W left over)` : ''}\n`)
  console.log(`| n | column (units) | column (px) | span check |\n|---|---|---|---|`)
  for (const c of m.counts) console.log(`| ${c.n} | ${c.units} | ${fmt(c.px)} | ${c.n}·${c.units} + ${c.n - 1}·${m.g} = ${c.n * c.units + (c.n - 1) * m.g} |`)
  const faults = multiGridFaults(m)
  console.log(`\nn divides U + g = ${m.U + m.g}, up to ${o.maxColumns} columns.${faults.length ? ` Faults: ${faults.join('; ')}` : ''}`)
}

function printContainers(o) {
  const u = system(o.preset).q(o.n), all = containers(o)
  if (o.json) return console.log(JSON.stringify(all.map((r) => ({ ...r, px: u })), null, 2))
  const cell = (xs) => (xs.length ? xs.map((x) => `${x.e} = ${fmt(x.q)}q = ${fmt(x.q * u)}px`).join('<br>') : '—')
  console.log(`n = ${fmt(o.n)}px  q = ${fmt(u)}px  density ${o.density}  card d ${o.cardDepth === undefined ? 'the preset\'s line' : `${o.cardDepth}q`}  κ ${JSON.stringify(o.kappa)}\n`)
  for (const t of STRATA) {
    console.log(`## ${t}\n\n| container | padding | gap | radius | height |\n|---|---|---|---|---|`)
    for (const r of all.filter((x) => x.stratum === t)) console.log(`| ${r.container} (${r.members}) | ${cell(r.pad)} | ${cell(r.gap)} | ${cell(r.radius)} | ${cell(r.height)} |`)
    console.log('')
  }
}

const fmt = (x) => (Number.isNaN(x) ? '—' : String(Math.round(x * 1000) / 1000))

/** True when a non-default density was asked of a preset whose inset is one line: density then changes nothing. */
const densityIsScope = (o) => o.density !== 'default' && new Set(Object.values(o.preset.inset).map((v) => JSON.stringify(v))).size === 1

// Generated by scripts/test_node_limits.mjs --write
if (Number(process.versions.node.split('.')[0]) < 22) {
  console.error('Node.js 22 or newer required. Found ' + process.version + '. Upgrade Node.js and retry.')
  process.exit(1)
}
const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } }

// Async so the archetype report can import archetypes.mjs, which imports this module, after this module has loaded.
if (isMain()) (async () => {
  const o = parse(process.argv.slice(2))
  if (o.profile === 'linked') {
    if (o.emit === 'css') return console.log(linkedCSS(o))
    if (o.emit && o.emit !== 'json') throw new Error('--emit is css or json')
    const rows = o.emit ? emit(o) : o.lines ? lines(o) : derive(o)
    if (o.json || o.emit) return console.log(JSON.stringify(rows, null, 2))
    console.log(`linked spacing v1 at ${o.n}px (q = one text step)\n`)
    for (const r of rows) console.log(`${r.name}: ${r.px}px (${r.expr})${o.lines ? ' ' + lineText(r.line) : ''}`)
    return
  }
  if (!(o.density in o.preset.inset)) throw new Error(`density must be one of ${Object.keys(o.preset.inset).join(', ')}`)
  if (o.n < o.preset.unit.nMin) console.error(`warning: n = ${o.n} is under the preset's ${o.preset.unit.nMin}px minimum`)
  if (densityIsScope(o)) console.error(`note: --density ${o.density} has no effect under the ${o.preset.name ?? 'preset'} preset: its inset is one line for every density, so a denser or looser region is a scope with another n (--n)`)
  if (o.field || o.gutter) return printMultiGrid(o)
  if (o.whole) {
    const w = wholeness({ ...o, to: o.to ?? 24 })
    if (o.json) console.log(JSON.stringify(w, null, 2))
    else {
      const tag = (r) => (w.unnamed.includes(r) ? 'UNNAMED' : 'named  ')
      console.log(`whole px with nothing snapped, n = ${w.from} to ${w.to}, ${w.checked} lengths: ${w.checked - w.fractional.length - w.halfStep.length} whole at every n, ${w.halfStep.length} at even n only, ${w.fractional.length} at fewer; ${w.unnamed.length} the preset does not name\n`)
      for (const r of [...w.fractional, ...w.halfStep]) console.log(`${tag(r)}  ${r.id}  whole at ${r.verdict}`)
      for (const id of w.stale) console.log(`STALE    ${id}  is named but whole at every n`)
    }
    return process.exit(w.unnamed.length || w.stale.length ? 1 : 0)
  }
  if (o.emit) {
    const E = emit(o)
    if (o.emit === 'json') return console.log(JSON.stringify(E.map((row) => ({ ...row, profile: o.preset.name ?? 'standard' })), null, 2))
    if (o.emit !== 'css') throw new Error('--emit is css or json')
    if (o.scope) return console.log(scopeCss(E, o))
    return console.log(`/* ${o.preset.name ?? 'preset'}: every length as a line in the font size. An unregistered custom property keeps 1em unresolved, so each line is read at the font size of the element that uses it: a scope is any element with its own font size. */\n:root {\n${E.map((e) => `  ${e.name}: ${e.css}; /* ${e.text}; fallback ${e.fallback} */`).join('\n')}\n}`)
  }
  const profile = o.preset.name ?? 'standard'
  const rows = (o.lines ? lines(o) : derive(o)).map((r) => ({ ...r, profile }))
  if (o.containers) printContainers(o)
  else if (o.elevation) printElevation(o)
  else if (o.json) console.log(JSON.stringify(rows, null, 2))
  else {
    console.log(`profile ${profile}  n = ${fmt(o.n)}px${o.viewport ? ` (fluid at W = ${o.viewport}px)` : ''}  q = ${fmt(system(o.preset).q(o.n))}px  density ${o.density}${densityIsScope(o) ? ' (no effect: a scope with another n)' : ''}  κ ${JSON.stringify(o.kappa)}  dpr ${o.dpr}\n`)
    const off = rows.filter((r) => !Number.isNaN(r.px) && !onGrid(r.px, o.dpr) && !['type', 'text', 'measure', 'icon stroke'].includes(r.group))
    if (off.length) console.log(`off the ${o.dpr}x device grid (snap to ${1 / o.dpr}px), ${off.length} lengths: ${off.slice(0, 12).map((r) => `${r.symbol} ${fmt(r.px)}→${fmt(snap(r.px, o.dpr))}`).join('; ')}${off.length > 12 ? `; and ${off.length - 12} more (--json for all)` : ''}\n`)
    if (o.archetype) console.log((await import('./archetypes.mjs')).archetypeReport(o.archetype, o))
    for (const t of ['unit', ...STRATA]) {
      const inStratum = rows.filter((x) => x.stratum === t)
      if (!inStratum.length) continue
      console.log(`# ${t}${STRATUM_READS[t]?.length ? `  (reads from below: ${STRATUM_READS[t].join(', ')})` : ''}\n`)
      for (const g of [...new Set(inStratum.map((r) => r.group))]) {
        console.log(`## ${t} › ${g}\n\n| symbol | expression | q | px |${o.lines ? ' line |' : ''}\n|---|---|---|---|${o.lines ? '---|' : ''}`)
        for (const r of inStratum.filter((x) => x.group === g)) console.log(`| ${r.symbol} | ${r.expr} | ${fmt(r.q)} | ${fmt(r.px)} |${o.lines ? ` ${Number.isNaN(r.px) ? '—' : lineText(r.line)} |` : ''}`)
        console.log('')
      }
    }
  }
})().catch((e) => { console.error(e.message); process.exit(1) })
