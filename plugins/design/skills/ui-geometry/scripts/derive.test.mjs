// node --test derive.test.mjs
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { PRESETS, DEFAULT_PRESET, derive, system, validatePreset, multiGrid, multiGridFaults } from './derive.mjs'

const P = PRESETS.standard
const { q, I, mc, h, radius, cardRadius, nested } = system(P)
const densities = Object.keys(P.inset)
const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} ≠ ${b}`)

test('standard: q is 4px at 14, 5px at 16; h is 28/32/36 at 14', () => {
  close(q(14), 4); close(q(16), 5)
  assert.deepEqual(densities.map((d) => h(d) * q(14)), [28, 32, 36])
})

test('ladder: crisp h = 6n − 54 at 12, 13, 14, 15, 17 and 19; identities hold; standard-32 is standard', () => {
  assert.equal(PRESETS['standard-32'], PRESETS.standard)
  for (const n of [12, 13, 14, 15, 17, 19]) {
    const px = (s) => derive({ preset: PRESETS.ladder, n }).find((r) => r.symbol === s).px
    assert.equal(px('h'), 6 * n - 54, `h at ${n}`)
    assert.equal(px('h'), px('S') + 2 * px('I'), `h = S + 2I at ${n}`)
  }
  // A negative control: the standard preset is not on the ladder at 14.
  assert.notEqual(derive({ preset: PRESETS.standard, n: 14 }).find((r) => r.symbol === 'h').px, 30)
})

test('identities hold at every density', () => {
  for (const d of densities) {
    close(h(d), P.slot + 2 * I(d))
    close(mc(d) + P.gutter, I(d))
    close(h(d) - 2 * mc(d), P.slot + 2 * P.gutter)
    close(P.icons.full, P.slot)
  }
})

test('curvature passes through square, soft and pill', () => {
  for (const d of densities) {
    close(radius(0, d), 0)
    close(radius(P.softAnchor, d), P.soft)
    close(radius(1, d), h(d) / 2)
  }
})

test('curvature is continuous, monotonic and never above h/2', () => {
  for (const d of densities) {
    let prev = -1
    for (let k = 0; k <= 1.0001; k += 0.01) {
      const r = radius(k, d)
      assert.ok(r >= prev - 1e-12 && r <= h(d) / 2 + 1e-12)
      if (prev >= 0) assert.ok(r - prev < 0.2, 'jump')
      prev = r
    }
  }
})

test('a card at inset 1 is concentric with a control: R − d = r while r ≤ soft', () => {
  for (const d of densities) for (const c of P.cardDepths.slice(1)) for (const k of [0.1, 0.3, P.softAnchor]) close(cardRadius(c, k, d) - c, radius(k, d))
})

test('a card at curvature 0 is square at every depth, and its nested cards with it', () => {
  for (const d of densities) for (const c of P.cardDepths) close(cardRadius(c, 0, d), 0)
  close(nested(4, cardRadius(4, 0, 'default'), 0.5)[1], 0)
})

test("cardRadius 'control' gives every card, nested card and panel the control's corner; the default is unchanged; another value is refused", () => {
  const cur = (o) => Object.fromEntries(derive(o).filter((r) => r.stratum === 'containers' && r.group === 'curvature').map((r) => [r.id, r.px]))
  for (const density of densities) for (const kc of [0.25, 0.5, 1]) {
    const kappa = { control: kc, frame: kc, card: 0.5, panel: kc }, r = derive({ density, kappa }).find((x) => x.id === 'controls.curvature.r').px
    const flat = cur({ preset: { ...P, cardRadius: 'control' }, density, kappa })
    for (const [id, px] of Object.entries(flat)) close(px, /nest-f-0-in/.test(id) ? 0 : r)
    assert.deepEqual(cur({ preset: { ...P, cardRadius: 'concentric' }, density, kappa }), cur({ density, kappa }))
  }
  // Negative control: under the default a padded card is larger than the control's corner, so the assertion above can fail.
  assert.ok(cur({})['containers.curvature.r-card-4'] > derive().find((x) => x.id === 'controls.curvature.r').px)
  assert.throws(() => validatePreset({ cardRadius: 'round' }), /cardRadius is 'concentric', 'control', 'level' or 'surface'/); assert.doesNotThrow(() => validatePreset({ cardRadius: 'control' }))
})

test('deeper cards stay soft under pill; depth 0 takes the control corner', () => {
  close(cardRadius(4, 1, 'default'), 4 + P.soft)
  close(cardRadius(0, 1, 'loose'), h('loose') / 2)
})

test('nesting keeps the parent curve and the depth sums to d', () => {
  const R = cardRadius(4, P.softAnchor, 'default')
  for (const f of [0.25, 0.5, 0.75, 1]) { const [dd, rr] = nested(4, R, f); close(dd + f * 4, 4); close(rr, Math.min(R, Math.max(R / 2, R - f * 4, f * 4))) }
  assert.deepEqual(nested(4, R, 0), [4, 0])
})

// A nested corner floors at half its container's (issue #132): r_child = 0 at inset 0, else clamp(R/2, max(R − e, e), R).
const floorFaults = (inward) => {
  const out = []
  for (const R of [1, 2, 3, 4, 6, 8, 12, 13, 16, 24, 40]) for (const e of [0.25, 0.5, 1, 2, 3, 4, 5, 6, 8, 12, 13, 16, 24, 40, 80]) {
    const c = inward(R, e); if (c < R / 2 - 1e-9 || c > R + 1e-9) out.push(`R ${R}, inset ${e}: ${c}`)
  }
  return out
}
const nestedRowFaults = (preset, n) => {
  const px = new Map(derive({ preset, n }).map((r) => [r.id, r.px])), out = []
  const pairs = [['controls.curvature.r', 'controls.curvature.r_o'], ['controls.curvature.r', 'controls.curvature.r_s'], ['collections.curvature.r_frame', 'collections.curvature.r_row']]
  for (const id of px.keys()) { const m = id.match(/^containers\.curvature\.nest-f-([0-9.]+)-in-card-(.+)$/); if (m && +m[1] > 0 && px.has(`containers.curvature.r-card-${m[2]}`)) pairs.push([`containers.curvature.r-card-${m[2]}`, id]) }
  for (const [parent, child] of pairs) { const R = px.get(parent), c = px.get(child); if (c < R / 2 - 1e-9 || c > R + 1e-9) out.push(`${preset.name ?? ''} n ${n} ${child} ${c} under ${parent} ${R}`) }
  return out
}

test("nested corners floor at half: R/2 ≤ r_child ≤ R at every inset > 0, 0 at inset 0", () => {
  for (const preset of Object.values(PRESETS)) {
    const X = system(preset)
    assert.deepEqual(floorFaults(X.inward), [])
    for (const R of [4, 8, 16]) close(X.inward(R, 0), 0)
    for (const n of [10, 14, 22]) assert.deepEqual(nestedRowFaults(preset, n), [])
  }
  // negative control: the old rule, max(0, r − e), falls under the floor
  assert.ok(floorFaults((r, e) => Math.max(0, r - e)).length > 0)
})

test('chains never go negative at square', () => {
  for (const r of derive({ kappa: { control: 0, frame: 0, card: 0, panel: 0 } }).filter((x) => x.group === 'curvature')) assert.ok(r.q >= 0)
})

test('grid columns fill the width exactly', () => {
  const rows = derive({ n: 14, width: 1280, columns: 12 })
  const w = rows.find((r) => r.symbol.startsWith('w ')).q
  const M = rows.find((r) => r.symbol === 'M').q, G = rows.find((r) => r.symbol === 'G').q
  close(12 * w + 11 * G + 2 * M, 1280 / q(14))
})

test('every listed count fills the field in whole units', () => {
  const m = multiGrid({ field: 58, gutter: 2, width: 1440 })
  assert.deepEqual(m.counts.map((c) => c.n), [1, 2, 3, 4, 5, 6, 10, 12])
  assert.deepEqual(m.counts.map((c) => c.units), [58, 28, 18, 13, 10, 8, 4, 3])
  assert.deepEqual(multiGridFaults(m), [])
  for (const c of m.counts) close(c.n * c.px + (c.n - 1) * m.gutter, m.field)
  assert.equal(multiGrid({ field: 58, gutter: 2, width: 1456 }).u, 23, 'at 1x, whole px'); assert.equal(m.u, 23); assert.equal(m.margin, m.gutter); assert.equal(m.margin, 46)
  assert.equal(multiGrid({ field: 58, gutter: 2, width: 1456, dpr: 2 }).u, 23.5, 'u snaps to the device grid')
  assert.deepEqual(multiGrid({ field: 57, gutter: 2, width: 1440 }).counts.map((c) => c.n), [1], 'negative control: U + g = 59 is prime')
  assert.equal(multiGridFaults({ ...m, counts: [...m.counts, { n: 7, units: 52 / 7, px: 0 }] }).length, 1, 'negative control: 7 columns fall between units')
  assert.equal(multiGridFaults({ ...m, counts: m.counts.filter((c) => c.n !== 5) }).length, 1, 'negative control: a whole count left out')
})

test('marks, tracks and widths derive from the preset (standard at 14px)', () => {
  const px = (s) => derive().find((r) => r.symbol === s).px
  assert.equal(px('checkbox box'), 16)
  assert.equal(px('radio dot'), 8)
  assert.equal(px('switch thumb'), 12)
  assert.equal(px('progress / slider track'), 4)
  assert.equal(px('meter track'), 8)
  assert.equal(px('row'), 32)
  assert.equal(px('tree indent'), 20)
  assert.equal(px('dialog'), 480)
  assert.equal(px('popover'), 320)
  assert.ok(px('switch thumb') < px('switch track'))
})

test('a custom preset changes the system and keeps the identities', () => {
  const custom = { ...P, unit: { a: 0.25, b: 0, nMin: 8 }, slot: 6, inset: { compact: 1, default: 2, loose: 3 }, soft: 4, softAnchor: 0.5 }
  const X = system(custom)
  close(X.q(16), 4)
  close(X.h('default'), 10)
  close(X.radius(0.5, 'default'), 4)
  close(X.radius(1, 'default'), 5)
  assert.notDeepEqual(derive({ preset: custom }), derive())
})

import { elevation } from './derive.mjs'

test('elevation: standard popup is ¼, ½, 1, 2 q, each blurred twice its offset; far blur = 4q', () => {
  const e = elevation({ level: 'popup' })
  assert.deepEqual(e.layers.map((l) => l.y), [0.25, 0.5, 1, 2])
  for (const l of e.layers) close(l.blur, 2 * l.y)
  close(e.layers.at(-1).blur, 4)
})

test('elevation: standard alphas round to 7, 5, 4, 3% in light and sum to the budget', () => {
  const e = elevation({ level: 'popup' })
  assert.deepEqual(elevation({ level: 'popup', round: true }).layers.map((l) => Math.round(l.alpha * 100)), [7, 5, 4, 3])
  close(e.layers.reduce((a, l) => a + l.alpha, 0), 0.19)
  close(elevation({ level: 'popup', scheme: 'dark' }).layers.reduce((a, l) => a + l.alpha, 0), 0.45)
})

test('elevation: a level scales the lengths, never the alpha', () => {
  const pop = elevation({ level: 'popup' }), modal = elevation({ level: 'modal' })
  modal.layers.forEach((l, k) => { close(l.y, 2 * pop.layers[k].y); close(l.alpha, pop.layers[k].alpha) })
  close(modal.composite, pop.composite)
  assert.deepEqual(elevation({ level: 'raised' }).layers.map((l) => l.y), [0.125, 0.25, 0.5, 1])
})

test('elevation: five layers add a halo at 4q, keep the budget, and fade monotonically', () => {
  const e = elevation({ level: 'popup', layers: 5 })
  assert.deepEqual(e.layers.map((l) => l.y), [0.25, 0.5, 1, 2, 4])
  close(e.layers.reduce((a, l) => a + l.alpha, 0), 0.19)
  for (let k = 1; k < 5; k++) assert.ok(e.layers[k].alpha < e.layers[k - 1].alpha)
  assert.ok(e.composite < 0.19 && e.composite > 0.17)
})

// Faults of an inset series against its rules; [] when it holds. The negative control below feeds it a broken copy.
function insetFaults(e, beta, budget) {
  const f = [], ls = e.layers
  for (const l of ls) {
    if (Math.abs(l.blur - beta * l.y) > 1e-9) f.push(`k${l.k}: blur ${l.blur} ≠ β·y`)
    for (const len of [l.x, l.y, l.blur, l.spread]) if (Math.abs(4 * len - Math.round(4 * len)) > 1e-9) f.push(`k${l.k}: ${len} is not a multiple of ¼q`)
  }
  for (let k = 1; k < ls.length; k++) if (!(ls[k].alpha < ls[k - 1].alpha)) f.push(`k${k}: alpha does not fall`)
  const sum = ls.reduce((a, l) => a + l.alpha, 0)
  if (Math.abs(sum - budget) > 1e-9) f.push(`Σα ${sum} ≠ ${budget}`)
  return f
}

test('inset elevation: blur = β·y, alpha falls, Σα = the inset budget at every level and every L, lengths multiples of ¼q', () => {
  for (const [name, preset] of Object.entries(PRESETS)) {
    const E = { ...P.elevation, ...preset.elevation }, I = { ...P.elevation.inset, ...preset.elevation?.inset }
    for (const level of Object.keys(I.levels)) for (const scheme of ['light', 'dark']) for (let L = 1; L <= 6; L++) {
      const e = elevation({ preset, level: `inset-${level}`, layers: L, scheme })
      assert.equal(e.layers.length, L)
      assert.deepEqual(insetFaults(e, E.blur, I.budget[scheme]), [], `${name} inset-${level} L${L} ${scheme}`)
    }
  }
  const pressed = elevation({ level: 'inset-pressed' }), recessed = elevation({ level: 'inset-recessed' })
  assert.deepEqual(pressed.layers.map((l) => [l.y, l.blur]), [[0.25, 0.5], [0.5, 1]])
  assert.deepEqual(recessed.layers.map((l) => [l.y, l.blur]), [[0.5, 1], [1, 2]])
  recessed.layers.forEach((l, k) => close(l.alpha, pressed.layers[k].alpha))
  assert.throws(() => elevation({ level: 'inset-popup' }), /unknown elevation level/)
  // negative control: a copy with one alpha raised breaks the budget and the fall
  const bad = { ...recessed, layers: recessed.layers.map((l) => ({ ...l })) }
  bad.layers[1].alpha += 0.05
  assert.ok(insetFaults(bad, P.elevation.blur, P.elevation.inset.budget.light).length >= 2)
})

test('elevation: a continuous level and a light angle', () => {
  const custom = { ...P, elevation: { ...P.elevation, angle: 45, spread: 0.25 } }
  const e = elevation({ preset: custom, level: 1.25 })
  for (const l of e.layers) { close(l.x, l.y); close(l.spread, -0.25 * l.y) }
  close(e.layers[2].y, 1.25)
})

import { fluidN, snap, onGrid, capOffset } from './derive.mjs'
const val = (rows, sym) => rows.find((r) => r.symbol === sym || r.alias === sym)

test('focus ring: its outer corner is concentric, r + o + w', () => {
  const rows = derive()
  close(val(rows, 'ring outer radius').q, 3 + 0.5 + 0.5)
  close(val(rows, 'ring outer radius').px, 16)
  assert.ok(val(rows, 'clearance needed').q <= mc('default') + 1e-9 + 0.5 * 2, 'ring fits the grouped gap')
})

/**
 * The ring's faults at every whole n from unit.nMin to 24: w under 2px in the preset as given or in its unsnapped copy
 * (crisp false), and under crisp, a w or o that is not whole px.
 */
const ringFaults = (preset) => {
  const out = [], whole = (x) => Math.abs(x - Math.round(x)) < 1e-9
  for (let n = preset.unit.nMin; n <= 24; n++) for (const p of [preset, { ...preset, crisp: false }]) {
    const rows = derive({ preset: p, n }), w = val(rows, 'ring width w').px, o = val(rows, 'ring offset o').px
    if (w < 2 - 1e-9) out.push(`${n}: w ${w}px under 2px${p === preset ? '' : ' unsnapped'}`)
    if (p === preset && p.crisp !== false && !(whole(w) && whole(o))) out.push(`${n}: w ${w}px, o ${o}px not whole under crisp`)
  }
  return out
}

test('focus ring meets its px floor', () => {
  for (const [name, p] of Object.entries(PRESETS)) assert.deepEqual(ringFaults(p), [], name)
  // A negative control: with no floor, the ladder ring is under 2px at n 12 and 14.
  const bad = ringFaults({ ...PRESETS.ladder, focus: { ...PRESETS.ladder.focus, minWidth: 0 } })
  for (const n of [12, 14]) assert.ok(bad.some((f) => f.startsWith(`${n}: w`)), `minWidth 0 passes at n ${n}: ${bad.join('; ')}`)
})

test('--emit css keeps the focus ring rows: w as max(2px, its line), w and o to whole px under crisp, equal to derive() at every n', () => {
  const ids = ['controls.focus.ring-width-w', 'controls.focus.ring-offset-o', 'controls.focus.ring-outer-radius', 'controls.focus.ring-centre-radius', 'controls.focus.clearance-needed']
  // Reads a declaration at font size n: lengths in px, 1em = n, calc/max/round(…, 1px) as CSS computes them (round half up).
  const at = (css, n) => Function('R', `return ${css.replace(/1em/g, String(n)).replace(/(\d)px/g, '$1').replace(/calc\(/g, '(').replace(/max\(/g, 'Math.max(').replace(/round\(/g, 'R(')}`)((x, s) => Math.round(x / s) * s)
  for (const preset of [PRESETS.ladder, PRESETS.standard]) {
    const E = new Map(emit({ preset }).map((e) => [e.id, e]))
    for (const id of ids) {
      assert.ok(E.has(id), `${preset.name ?? 'standard'} emit drops ${id}`)
      for (let n = preset.unit.nMin; n <= 24; n++) close(at(E.get(id).css, n), derive({ preset, n }).find((r) => r.id === id).px)
    }
  }
  const w = emit({ preset: PRESETS.ladder }).find((e) => e.id === ids[0]).css
  assert.match(w, /^round\(max\(2px, /)
  assert.equal(at(w, 12), 2, 'ladder w at n 12 holds the floor (its line gives 1.125)')
  // negative control: without the floor, the same line is under 2px at n 12
  assert.ok(at(w.replace('max(2px, ', 'max(0px, '), 12) < 2)
})

/** A declaration read at font size n as CSS computes it: px lengths, 1em = n, calc, max, min, clamp, mod and round([nearest | down | up,] x, step), nearest half up. */
const cssAt = (css, n, env = {}) => {
  css = css.replace(/var\((--(?!F\))[\w-]+)\)/g, (_, name) => { if (env[name] === undefined) throw new Error(`no ${name} in the emitted set`); return `(${cssAt(env[name], n, env)})` })
  const R = (m, x, s) => { if (typeof m === 'number') [m, x, s] = ['nearest', m, x]; return (m === 'down' ? Math.floor(x / s + 1e-9) : m === 'up' ? Math.ceil(x / s - 1e-9) : Math.floor(x / s + 0.5 + 1e-9)) * s }
  const js = css.replace(/var\(--F\)|1em/g, String(n)).replace(/(\d)px/g, '$1').replace(/calc\(/g, '(').replace(/max\(/g, 'Math.max(').replace(/min\(/g, 'Math.min(').replace(/clamp\(/g, 'C(').replace(/round\(/g, 'R(').replace(/mod\(/g, 'MOD(')
  return Function('R', 'MOD', 'C', 'nearest', 'down', 'up', `return ${js}`)(R, (a, b) => ((a % b) + b) % b, (lo, v, hi) => Math.max(lo, Math.min(v, hi)), 'nearest', 'down', 'up')
}
/** Where emitted declarations differ from derive() px at a whole n from unit.nMin to 24: [] when every one holds. */
const emitFaults = (preset, E) => {
  const out = []
  for (let n = preset.unit.nMin; n <= 24; n++) {
    const px = new Map(derive({ preset, n }).map((r) => [r.id, r.px]))
    const env = Object.fromEntries(E.map((e) => [e.name, e.css]))
    for (const e of E) { const v = cssAt(e.css, n, env); if (!(Math.abs(v - px.get(e.alias ?? e.id)) < 1e-9)) out.push(`${e.id} at n ${n}: ${e.css} gives ${v}, derive() ${px.get(e.alias ?? e.id)}`) }
  }
  return out
}
/**
 * The ids --emit had before it kept floors and snaps: each row that is a line through n 14, 16 and 18 in an emitted
 * group, with an exact em fallback at 16. Returns those E leaves out, so a fix that drops a row fails.
 */
const emitLosses = (preset, E) => {
  const ids = new Set(E.map((e) => e.id)), exact = (x) => [...Array(256).keys()].some((d) => Math.abs(x * (d + 1) - Math.round(x * (d + 1))) < 1e-9)
  return lines({ preset }).filter((r) => r.line && !Number.isNaN(r.px) && (r.group === 'scale' || WHOLE_GROUPS.includes(r.group)) && exact((r.line.a * 16 + r.line.b) / 16) && !ids.has(r.id)).map((r) => r.id)
}

test('--emit css keeps every row, floor, cap and snap: each custom property equals derive() px at every n from unit.nMin to 24', () => {
  for (const name of ['standard', 'ladder', 'affine', 'affine-editorial']) {
    const E = emit({ preset: PRESETS[name] })
    assert.ok(E.length > 50, `${name} emits ${E.length} properties`)
    assert.deepEqual(emitLosses(PRESETS[name], E), [], `${name} drops a property`)
    assert.deepEqual(E.filter((e) => e.approximate).map((e) => e.id), [], `${name} has an approximate property`)
    assert.deepEqual(emitFaults(PRESETS[name], E), [], name)
    // a bare product (2 * round(…)) is no length where var() lands it; cssAt reads it, a browser does not (T-1036)
    assert.deepEqual(E.filter((e) => /^[\d.]+ \* /.test(e.css)).map((e) => e.id), [], `${name} has a product outside calc()`)
  }
  // the affine control row gap is max(4px, 2n − 18): written with its floor, it holds 4px at n 10
  const E = emit({ preset: PRESETS.affine }), gap = E.find((e) => e.id === 'controls.gap.grouped')
  assert.match(gap.css, /^max\(4px, /)
  // negative control: a copy whose row gap drops its floor fails at n 10
  const bad = E.map((e) => (e === gap ? { ...e, css: e.css.replace(/^max\(4px, (.+)\)$/, '$1') } : e))
  assert.notEqual(bad.find((e) => e.id === gap.id).css, gap.css)
  assert.ok(emitFaults(PRESETS.affine, bad).some((f) => f.startsWith('controls.gap.grouped at n 10:')), 'a row gap without its floor passes')
  // editorial's nested corners are clamp(r/2, max(r − e, e), r) through var(): r_s is 2px at n 10, under the 3px corner
  const ED = emit({ preset: PRESETS['affine-editorial'] }), rs = ED.find((e) => e.id === 'controls.curvature.r_s')
  assert.match(rs.css, /^clamp\(var\(--controls-curvature-r\) \/ 2, /)
  // negative control: the constant 3px line it kept before is off at n 10 and 11
  assert.deepEqual(emitFaults(PRESETS['affine-editorial'], ED.map((e) => (e === rs ? { ...e, css: '3px' } : e))).map((f) => f.split(':')[0]), ['controls.curvature.r_s at n 10', 'controls.curvature.r_s at n 11'])
  // the ladder inset I snaps half to even (4.5px at n 13 is 4): written with round(), it holds at the tie
  const L = emit({ preset: PRESETS.ladder }), I = L.find((e) => e.id === 'controls.control.i')
  assert.match(I.css, /round\(nearest, /)
  assert.equal(cssAt(I.css, 13), 4)
  // negative controls: the bare line is off at n 13, half-up rounding is off at the tie, and a copy without I is a loss
  assert.ok(emitFaults(PRESETS.ladder, L.map((e) => (e === I ? { ...e, css: 'calc(1.125 * 1em - 10.125px)' } : e))).some((f) => f.startsWith('controls.control.i at n 13:')), 'the bare line passes')
  assert.ok(emitFaults(PRESETS.ladder, L.map((e) => (e === I ? { ...e, css: 'round(nearest, calc(1.125 * 1em - 10.125px), 1px)' } : e))).some((f) => f.startsWith('controls.control.i at n 13:')), 'half-up rounding passes')
  assert.deepEqual(emitLosses(PRESETS.ladder, L.filter((e) => e !== I)), ['controls.control.i'])
})

test('hit targets: 32px controls meet 24px pointer targets; touch needs 6px each side', () => {
  const rows = derive()
  close(val(rows, 'expansion of h (pointer)').px, 0)
  close(val(rows, 'expansion of h (touch)').px, 6)
  close(val(rows, 'expansion of h_o (touch)').px, 10)
  close(val(rows, 'minimum I for h to meet T (touch)').px, 12)
})

test('borders eat padding and radius', () => {
  const rows = derive({ cardDepth: 4 })
  close(val(rows, 'card-4 inner padding').px, 15)
  close(val(rows, 'card-4 inner radius').px, 23)  // R = d + min(r(κ_card = ½), soft) = 16 + 8
  close(val(rows, 'control inner radius').px, 11)
})

test('pixel snapping: whole q at even n, half px at 2x', () => {
  assert.ok(onGrid(q(14) * 1.5) && onGrid(q(16) * 0.5, 2) && !onGrid(q(15) * 1, 1))
  close(snap(4.615, 1), 5); close(snap(2.3, 2), 2.5)
})

test('text: Inter-like metrics centre the cap height in the line box', () => {
  assert.ok(Math.abs(capOffset(P.font)) < 0.005)
  close(val(derive(), 'label line box in S').q, 0.5)
})

test('fluid scale: clamps at both ends and rounds to whole q', () => {
  close(fluidN(320), 14); close(fluidN(2000), 16)
  close(fluidN(1024), 16); close(fluidN(600), 14)
  for (const W of [360, 700, 900, 1100, 1440]) assert.ok(Number.isInteger(q(fluidN(W))))
  close(fluidN(900, { ...P, fluid: { ...P.fluid, step: 0 } }), 15)
})

test('measure, media, avatars and icon stroke', () => {
  const rows = derive()
  close(val(rows, 'ideal (66 ch)').px, 66 * 0.5 * 14)
  close(val(rows, 'video 16:9 height at w = 40').q, 22.5)
  close(val(rows, 'avatar lg radius').q, 3)                     // an h-sized avatar takes the control radius
  close(val(derive({ kappa: { control: 1 } }), 'avatar xxl radius').q, 10)  // pill: half its size
  const strokes = rows.filter((r) => r.group === 'icon stroke').map((r) => r.px)
  close(strokes[1], 1.5)
  for (let k = 1; k < strokes.length; k++) assert.ok(strokes[k] > strokes[k - 1])
})

test('breakpoints: k columns fit exactly at their breakpoint', () => {
  const rows = derive(), bp = val(rows, '3 columns').q
  close(bp, 3 * 40 + 2 * 3 + 2 * 6)  // M = 4I = 6q, G = M/2 = 3q
})

test('crisp steps: n ≡ 2 mod 4 makes half-q lengths whole; n ≡ 6 mod 8 makes quarter-q lengths whole too', () => {
  const groups = ['control', 'icon', 'curvature', 'gap']
  const offAt = (n, keep) => derive({ n }).filter((r) => groups.includes(r.group) && keep(r.q) && !onGrid(r.px)).map((r) => r.symbol)
  const isHalf = (x) => Math.abs(x * 2 - Math.round(x * 2)) < 1e-9
  for (const n of [14, 18, 22, 26]) assert.deepEqual(offAt(n, isHalf), [], `half-q at n = ${n}`)
  for (const n of [14, 22, 30]) assert.deepEqual(offAt(n, () => true), [], `all at n = ${n}`)
  const crisp = { ...P, fluid: { w1: 360, n1: 14, w2: 1920, n2: 22, step: 8, align: 6 } }
  assert.deepEqual([360, 1000, 1300, 1920].map((W) => fluidN(W, crisp)), [14, 14, 22, 22])
})

test('container ladder: standard defaults at 14 and its identities at every density', async () => {
  const { containers } = await import('./derive.mjs')
  const px = (rows, name, col, i = 0) => rows.find((r) => r.container === name)[col][i].q * 4
  const A = containers({ n: 14 })
  assert.deepEqual([px(A, 'Button, input, select', 'pad', 1), px(A, 'Segmented control, tab list', 'pad'), px(A, 'Listbox, menu, select popup', 'radius', 1),
    px(A, 'Card', 'radius'), px(A, 'Dialog, sheet', 'radius'), px(A, 'Page', 'pad'), px(A, 'Page', 'gap')], [12, 3, 9, 24, 32, 24, 12])
  for (const density of Object.keys(P.inset)) for (const kv of [0, 0.4, 0.75, 1]) {
    const rows = containers({ n: 14, density, kappa: { control: kv, frame: kv, card: kv }, cardDepth: 5 })
    const g = (name, col, i = 0) => rows.find((r) => r.container === name)[col][i].q
    close(g('Segmented control, tab list', 'radius', 1), Math.max(0, g('Segmented control, tab list', 'radius') - g('Segmented control, tab list', 'pad')))
    close(g('Segmented control, tab list', 'height', 1), g('Segmented control, tab list', 'height') - 2 * g('Segmented control, tab list', 'pad'))
    close(g('Listbox, menu, select popup', 'radius', 1), Math.max(0, g('Listbox, menu, select popup', 'radius') - g('Listbox, menu, select popup', 'pad')))
    close(g('Nested card, well', 'pad') * 2, g('Card', 'pad'))
    { const rk = Math.min(radius(kv, density), P.soft); close(g('Card', 'radius'), rk === 0 ? 0 : g('Card', 'pad') + rk) }   // square at κ 0
    assert.equal(rows.length, 20)
  }
})

test('the Page row prints the gutter of layout › grid, by its own line where the preset has one (T-1316)', async () => {
  const { containers } = await import('./derive.mjs')
  const page = (preset, n) => { const u = system(preset).q(n), g = containers({ preset, n }).find((r) => r.container === 'Page').gap[0]; return { why: g.e, px: g.q * u, u } }
  const grid = (preset, n) => derive({ preset, n }).find((r) => r.id === 'layout.grid.g').px
  const own = ['affine', 'affine-square-dense', 'affine-editorial']
  // No line of its own: the row keeps M/2 snapped to half a layout unit, at 10, 14 and 22.
  const half = { standard: [6, 12, 24], ladder: [1.875, 11.25, 29.25], 'standard-32': [6, 12, 24] }
  assert.deepEqual([...own, ...Object.keys(half)].sort(), Object.keys(PRESETS).sort(), 'a new preset needs its case here')
  for (const name of own) for (const n of [10, 14, 22]) {
    const row = page(PRESETS[name], n)
    assert.equal(row.why, "G: the preset's own line", `${name} at ${n}`)
    assert.equal(row.px, grid(PRESETS[name], n), `${name} at ${n}`)
  }
  for (const [name, px] of Object.entries(half)) [10, 14, 22].forEach((n, i) => {
    const row = page(PRESETS[name], n)
    assert.equal(row.why, 'G = M / 2', `${name} at ${n}`)
    close(row.px, px[i])
    close(row.px, grid(PRESETS[name], n))
  })
  for (const preset of Object.values(PRESETS)) for (const density of Object.keys(preset.inset)) {
    for (let n = preset.unit.nMin; n <= 24; n++) {
      const opts = { preset, n, density }
      const page = containers(opts).find((r) => r.container === 'Page')
      close(page.gap[0].q * system(preset).q(n), derive(opts).find((r) => r.id === 'layout.grid.g').px)
    }
  }
  // A gutter of 0 is a line of its own; a grid that names no gutter is not.
  assert.deepEqual([page({ ...P, grid: { gutter: 0 } }, 14).why, page({ ...P, grid: { gutter: 0 } }, 14).px], ["G: the preset's own line", 0])
  assert.deepEqual([page({ ...P, grid: { columns: 12 } }, 14).why, page({ ...P, grid: { columns: 12 } }, 14).px], ['G = M / 2', 12])
})

test('standard cards default to κ ½: R − d = 2q, while controls keep κ_s', () => {
  const at = (rows, sym) => rows.find((r) => r.symbol.startsWith(sym))
  const rows = derive({ n: 14, cardDepth: 4 })
  close(at(rows, 'R card-4 ').q - 4, 2); close(at(rows, 'r  κ').q, 3)
  const own = derive({ n: 14, cardDepth: 4, kappa: { card: 0.75 } })
  close(at(own, 'R card-4 ').q, 7)
})

test('gap rule: inside every container the gap is half its padding, before actions the full padding, all on whole px', async () => {
  const { containers } = await import('./derive.mjs')
  for (const density of Object.keys(P.inset)) for (const d of [2, 3, 4, 5, 6, 8]) {
    const rows = containers({ n: 14, density, cardDepth: d })
    for (const r of rows.filter((x) => x.stratum === 'containers' || x.stratum === 'layout')) {
      const p = r.pad[0].q
      for (const g of r.gap) {
        assert.ok(Math.abs(g.q * 4 - Math.round(g.q * 4)) < 1e-9, `${r.container} ${g.e} = ${g.q * 4}px is off the pixel grid`)
        if (/before actions|header →/.test(g.e)) close(g.q, p)
        else if (/band →/.test(g.e)) assert.ok(g.q <= Math.round(p) / 2 + 1e-9)
        else if (!/rows d \/ 4|groups d|caption|^flow:/.test(g.e)) assert.ok(Math.abs(g.q - p / 2) <= 0.25 + 1e-9, `${r.container} ${g.e}: ${g.q} vs ${p}/2`)
      }
    }
    const pop = rows.find((x) => x.container.startsWith('Popover')).pad[0].q, dlg = rows.find((x) => x.container.startsWith('Dialog')).pad[0].q
    const card = rows.find((x) => x.container === 'Card').pad[0].q
    close(pop * 4, Math.round(0.75 * card * 4)); close(dlg * 4, Math.round(1.5 * card * 4))
  }
})

test('menu rows fit the frame: h − 2d_c with d_c = ¾q, so one row plus its padding is exactly h, at every density', async () => {
  const { containers } = await import('./derive.mjs')
  const px = (dn) => containers({ n: 14, density: dn }).find((r) => r.container.startsWith('Listbox')).height[0].q * 4
  assert.deepEqual(Object.keys(P.inset).map(px), [22, 26, 30])
  for (const density of Object.keys(P.inset)) for (const kv of [0, 0.4, 0.75, 1]) {
    const rows = containers({ n: 14, density, kappa: { control: kv, frame: kv } })
    const menu = rows.find((r) => r.container.startsWith('Listbox')), btn = rows.find((r) => r.container.startsWith('Button'))
    close(menu.height[0].q + 2 * menu.pad[0].q, btn.height[0].q)
    close(menu.pad[0].q, 0.75)
    close(menu.radius[1].q, Math.max(0, menu.radius[0].q - 0.75))
  }
})

test('segments and menu rows share the item height h − 2d_c; both hosts pad d_c = ¾q and stay concentric', async () => {
  const { containers } = await import('./derive.mjs')
  for (const density of Object.keys(P.inset)) for (const kv of [0, 0.4, 0.75, 1]) {
    const rows = containers({ n: 14, density, kappa: { control: kv, frame: kv } })
    const seg = rows.find((r) => r.container.startsWith('Segmented')), menu = rows.find((r) => r.container.startsWith('Listbox'))
    close(seg.height[1].q, menu.height[0].q); close(seg.pad[0].q, 0.75); close(seg.height[1].q + 2 * seg.pad[0].q, seg.height[0].q)
    close(seg.radius[1].q, Math.max(0, seg.radius[0].q - seg.pad[0].q))
  }
})

test('tables host cell controls at item height; tables and lists take the button radius and its label inset; inset list selections are concentric', async () => {
  const { containers } = await import('./derive.mjs')
  for (const density of Object.keys(P.inset)) for (const d of [3, 4, 6]) {
    const rows = containers({ n: 14, density, cardDepth: d })
    const g = (name) => rows.find((r) => r.container === name)
    const t = g('Table'), flush = g('List, flush'), inset = g('List, inset'), menu = g('Listbox, menu, select popup'), btn = g('Button, input, select')
    close(t.height[1].q + 2 * t.height[2].q, t.height[0].q)
    close(t.height[0].q, h(density)); close(flush.height[0].q, h(density))
    // Edge text sits at T = 2I, where a button's label sits, so a table above a button lines up.
    close(t.pad[2].q, btn.pad[1].q); close(flush.pad[1].q, btn.pad[1].q)
    close(t.radius[0].q, btn.radius[0].q); close(flush.radius[0].q, btn.radius[0].q)
    close(inset.height[0].q, btn.height[0].q); close(inset.pad[0].q, menu.pad[0].q); close(inset.radius[0].q, btn.radius[0].q); close(inset.radius[1].q, Math.max(0, btn.radius[0].q - inset.pad[0].q))
    close(inset.pad[0].q + inset.pad[1].q, btn.pad[1].q)
  }
})

test('form fields sit 2I apart, the same as table columns; labels and help text sit g_c from the control', async () => {
  const { containers } = await import('./derive.mjs')
  for (const density of Object.keys(P.inset)) {
    const rows = containers({ n: 14, density })
    const form = rows.find((r) => r.container === 'Form'), table = rows.find((r) => r.container === 'Table')
    close(form.gap[0].q, table.gap[0].q)
    close(form.gap[1].q, P.gutter); close(form.gap[2].q, P.gutter)
    assert.ok(form.gap[0].q >= 2 * form.gap[1].q, 'fields at least twice as far apart as label and control')
  }
  assert.equal(containers({ n: 14 }).find((r) => r.container === 'Form').gap[0].q * 4, 12)
})

test('the dialog depth is a row: 18, 24 and 30px at n = 14, equal to the Dialog, sheet line of --containers', async () => {
  const { derive, containers } = await import('./derive.mjs')
  const want = { compact: 18, default: 24, loose: 30 }
  for (const [density, px] of Object.entries(want)) {
    const row = derive({ n: 14, density }).find((r) => r.id === 'containers.frame.dialog-inset')
    assert.ok(row, `no containers.frame.dialog-inset row at ${density}`)
    assert.equal(row.px, px)
    // negative control: the page inset, which a kit read before this row existed, is a different length off the default density
    const page = derive({ n: 14, density }).find((r) => r.id === 'containers.frame.page-inset').px
    if (density !== 'default') assert.notEqual(page, px)
    const line = containers({ n: 14, density }).find((r) => r.container === 'Dialog, sheet')
    assert.equal(line.pad[0].q, row.q, `--containers gives another dialog depth at ${density}`)
  }
})

test('card depth follows density, one q per step; the band gap holds at 2px; a header has d below as above', async () => {
  const { containers } = await import('./derive.mjs')
  const card = (density) => containers({ n: 14, density }).find((r) => r.container === 'Card')
  const gap = (density, re) => card(density).gap.find((g) => re.test(g.e)).q * 4
  assert.deepEqual(['compact', 'default', 'loose'].map((x) => card(x).pad[0].q * 4), [12, 16, 20])
  assert.deepEqual(['compact', 'default', 'loose'].map((x) => gap(x, /^band →/)), [2, 2, 2])
  assert.deepEqual(['compact', 'default', 'loose'].map((x) => gap(x, /^header →/)), [12, 16, 20])
})

test('crisp: at 16px every padding, gap and height is a whole px, and h = 40', async () => {
  const { containers } = await import('./derive.mjs')
  for (const density of Object.keys(P.inset)) {
    const rows = containers({ n: 16, density })
    for (const r of rows) for (const col of ['pad', 'gap', 'height']) for (const x of r[col]) assert.ok(Math.abs(x.q * 5 - Math.round(x.q * 5)) < 1e-9, `${density} ${r.container} ${x.e} = ${x.q * 5}px`)
  }
  close(containers({ n: 16 }).find((r) => r.container.startsWith('Button')).height[0].q * 5, 40)
})

test('the flow of a page is spaced in body sizes: the same at every density, text to actions twice the paragraph gap, sections 6½F apart', async () => {
  const { containers, derive: dv } = await import('./derive.mjs')
  for (const n of [14, 16, 18, 20]) {
    const at = (density) => containers({ n, density }).find((r) => r.container === 'Page section')
    const sec = at('default'), g = (re) => sec.gap.find((x) => re.test(x.e)).q, px = (v) => v * system(P).q(n)
    for (const d of densities) assert.deepEqual(at(d).gap.map((x) => x.q), sec.gap.map((x) => x.q), `n ${n} ${d}: flow gaps move with density`)
    close(px(g(/paragraphs/)), Math.round(1.25 * n) - (Math.abs((1.25 * n) % 1 - 0.5) < 1e-9 && Math.round(1.25 * n) % 2 ? 1 : 0))   // whole px, ties to even
    close(px(g(/kicker/)), n); close(px(g(/action → note/)), n)
    assert.ok(Math.abs(px(g(/text → actions/)) - 2 * px(g(/paragraphs/))) <= 1, 'text to actions is twice the paragraph gap, to the pixel')
    assert.ok(Math.abs(2 * px(sec.pad[0].q) - 6.5 * n) <= 1)
    assert.ok(g(/text → actions/) < sec.pad[0].q, 'no flow gap exceeds the section padding')
    const rows = dv({ n }), row = (id) => rows.find((r) => r.id === 'layout.flow.' + id)
    close(row('paragraphs').px, px(g(/paragraphs/))); close(row('section-padding').px, px(sec.pad[0].q))
  }
  // Negative control: the card keeps the gap rule; its gaps do move with density.
  assert.notDeepEqual(containers({ n: 14, density: 'compact' }).find((r) => r.container === 'Card').pad[0].q, containers({ n: 14, density: 'loose' }).find((r) => r.container === 'Card').pad[0].q)
})

test('a page section shares the page edge: no inline padding', async () => {
  const { containers } = await import('./derive.mjs')
  const sec = containers({ n: 14 }).find((r) => r.container === 'Page section')
  close(sec.pad[1].q, 0)
})

test('menu and listbox text sits at T, where the select trigger shows its value', async () => {
  const { containers } = await import('./derive.mjs')
  for (const density of Object.keys(P.inset)) {
    const rows = containers({ n: 14, density })
    const menu = rows.find((r) => r.container.startsWith('Listbox')), btn = rows.find((r) => r.container.startsWith('Button'))
    close(menu.pad[0].q + menu.pad[1].q, btn.pad[1].q)
  }
})

test('controls pad by edge: text 2I, icon I; an icon box S places the glyph at I + (S − a)/2 and the label at 2I + S', async () => {
  const { containers } = await import('./derive.mjs')
  for (const density of Object.keys(P.inset)) {
    const btn = containers({ n: 14, density }).find((r) => r.container.startsWith('Button'))
    const [, text, icon] = btn.pad.map((x) => x.q), gap = btn.gap[0].q, margin = btn.gap[1].q, S = btn.height[1].q
    close(text, 2 * I(density)); close(icon, I(density)); close(gap, I(density))
    close(icon + margin, I(density) + (P.slot - P.icons.md) / 2)
    close(icon + S + gap, 2 * I(density) + P.slot)
    close(icon + S + icon, h(density))
  }
})

test('icon buttons centre every icon size with a whole-px margin', async () => {
  const { containers } = await import('./derive.mjs')
  for (const n of [14, 16, 18]) {
    const q = system(P).q(n), ib = containers({ n }).find((r) => r.container === 'Icon button')
    for (const m of ib.gap) assert.ok(Math.abs(m.q * q - Math.round(m.q * q)) < 1e-9, `${n}px ${m.e} = ${m.q * q}`)
  }
  assert.deepEqual(containers({ n: 14 }).find((r) => r.container === 'Icon button').gap.map((m) => m.q * 4), [2, 3, 1, 0])
})

test('one left edge: an unframed choice mark starts on the content edge; text inside shapes and field labels sit at T', async () => {
  const { containers } = await import('./derive.mjs')
  for (const density of Object.keys(P.inset)) {
    const rows = containers({ n: 14, density })
    const ch = rows.find((r) => r.container === 'Choice row'), btn = rows.find((r) => r.container.startsWith('Button')), form = rows.find((r) => r.container === 'Form')
    close(ch.pad[0].q, 0); close(ch.pad[1].q, 0)
    close(ch.gap[0].q, I(density) + (P.slot - P.icons.md) / 2)
    close(form.pad[1].q, btn.pad[1].q)
  }
})

test('a field label sits at T over the value; the control box stays on the content edge', async () => {
  const { containers } = await import('./derive.mjs')
  for (const density of Object.keys(P.inset)) {
    const rows = containers({ n: 14, density })
    const form = rows.find((r) => r.container === 'Form'), btn = rows.find((r) => r.container.startsWith('Button'))
    close(form.pad[0].q, 0); close(form.pad[1].q, btn.pad[1].q)
  }
})

test('three label levels, three gaps: groups d apart, blocks d/2, a group caption I, a field label g_c', async () => {
  const { containers } = await import('./derive.mjs')
  for (const density of Object.keys(P.inset)) {
    const rows = containers({ n: 14, density })
    const card = rows.find((r) => r.container === 'Card'), form = rows.find((r) => r.container === 'Form')
    const g = (e) => card.gap.find((x) => x.e.startsWith(e)).q
    close(g('groups d'), card.pad[0].q); close(g('blocks in a group'), card.pad[0].q / 2); close(g('group caption'), I(density))
    assert.ok(g('groups d') > g('blocks in a group') && g('blocks in a group') > form.gap[1].q && g('group caption') > form.gap[1].q)
  }
})

test('a button inside an input is an item in a host; a popup sits d_c from its trigger', async () => {
  const { containers } = await import('./derive.mjs')
  for (const density of Object.keys(P.inset)) {
    const rows = containers({ n: 14, density })
    const hc = rows.find((r) => r.container === 'Hosted control'), seg = rows.find((r) => r.container.startsWith('Segmented')), menu = rows.find((r) => r.container.startsWith('Listbox'))
    close(hc.height[0].q, seg.height[1].q); close(hc.pad[0].q, seg.pad[0].q); close(hc.radius[0].q, seg.radius[1].q)
    close(menu.gap.find((g) => g.e.startsWith('popup offset')).q, menu.pad[0].q)
  }
})

// ---- named checks for SKILL.md › Identities, with negative controls ----
import { checkIdentities, containers as ladder } from './derive.mjs'

test('identities hold at every density under checkIdentities(), and a mutated table fails', () => {
  for (const density of densities) assert.deepEqual(checkIdentities(derive({ density })), [], density)
  const bad = derive().map((r) => (r.id === 'controls.control.h' ? { ...r, q: r.q + 0.25 } : r))
  assert.ok(checkIdentities(bad).includes('h = S + 2I'), 'negative control: a mutated h must fail')
})

/** Gaps that exceed the largest padding of a padded container (popover, card, dialog, region, page section, page). */
export const gapOverruns = (rows) => rows.filter((r) => ['containers', 'layout'].includes(r.stratum) && r.pad.some((p) => p.q > 0))
  .flatMap((r) => r.gap.filter((g) => g.q > Math.max(...r.pad.map((p) => p.q)) + 1e-9).map((g) => `${r.container}: ${g.e}`))

test("no gap exceeds its container's padding, at every density and card depth", () => {
  for (const density of densities) for (const cardDepth of [2, 3, 4, 5, 6]) assert.deepEqual(gapOverruns(ladder({ density, cardDepth })), [], `${density} d ${cardDepth}`)
  const bad = ladder().map((r) => (r.container === 'Card' ? { ...r, gap: [...r.gap, { e: 'mutant', q: 99 }] } : r))
  assert.deepEqual(gapOverruns(bad), ['Card: mutant'], 'negative control: an oversized gap must be reported')
})

test('a control with no inset is its slot, and h/F is 2 to 2.57 with the standard insets', () => {
  assert.deepEqual(densities.map((d) => Math.round((h(d) * q(14) / 14) * 100) / 100), [2, 2.29, 2.57])
  const bare = { ...P, inset: { compact: 0, default: 0.5, loose: 1 }, gutter: 0 }
  const rows = derive({ preset: bare, n: 15, density: 'compact' }), px = (id) => rows.find((r) => r.id === id).px
  assert.deepEqual(checkIdentities(rows), [])
  assert.equal(px('controls.control.h'), px('controls.control.s'))
  assert.equal(px('controls.control.m_c'), 0)
  assert.equal(px('controls.control.t'), 0)
  // Negative control: the standard gutter with no inset puts the margin below zero.
  const bad = derive({ preset: { ...bare, gutter: 0.5 }, n: 15, density: 'compact' })
  assert.ok(bad.find((r) => r.id === 'controls.control.m_c').px < 0)
})

test('the heavy rule is the inset at every density and size, and the hairline does not move', async () => {
  const { derive: dv } = await import('./derive.mjs')
  for (const n of [14, 16, 18]) for (const density of densities) {
    const rows = dv({ n, density }), px = (id) => rows.find((r) => r.id === id).px
    close(px('controls.border.heavy-rule'), px('controls.control.i')); close(px('unit.border.b'), 1)
  }
  // Negative control: it is not a multiple of the hairline: it changes with density while b does not.
  const at = (density) => dv({ n: 14, density }).find((r) => r.id === 'controls.border.heavy-rule').px
  assert.notEqual(at('compact'), at('loose'))
})

test('a stepped page margin: the standard preset gives one M at every width; three levels give 2I, 4I and 8I either side of each step, with G unchanged', async () => {
  const { derive: dv, pageLevel, validatePreset, PRESETS: PR } = await import('./derive.mjs')
  const M = (o) => dv(o).find((r) => r.id === 'layout.grid.m').px, Gt = (o) => dv(o).find((r) => r.id === 'layout.grid.g').px
  for (const width of [undefined, 390, 800, 1440]) close(M({ n: 16, density: 'loose', width, columns: 4 }), M({ n: 16, density: 'loose' }))
  const P3 = { ...PR.standard, levels: { ...PR.standard.levels, page: { narrow: 2, base: 4, wide: 8 } } }, I = dv({ preset: P3, n: 16, density: 'loose' }).find((r) => r.id === 'controls.control.i').px
  for (const [width, l] of [[390, 2], [599, 2], [600, 4], [999, 4], [1000, 8], [1440, 8], [undefined, 4]]) { close(M({ preset: P3, n: 16, density: 'loose', width, columns: 4 }), l * I); close(Gt({ preset: P3, n: 16, density: 'loose', width, columns: 4 }), 2 * I); assert.equal(pageLevel(P3, width), l) }
  for (const width of [390, 1440]) assert.deepEqual(checkIdentities(dv({ preset: P3, n: 16, density: 'loose', width, columns: 4 })), [], `identities at ${width}`)
  // Negative controls: a malformed level or step is refused, with the reason.
  assert.throws(() => validatePreset({ levels: { page: { narrow: 2, wide: 8 } } }), /levels\.page is a number, or \{ narrow, base, wide \}/)
  assert.throws(() => validatePreset({ marginSteps: [1000, 600] }), /marginSteps is two page widths in px, the smaller first/)
  assert.throws(() => validatePreset({ marginSteps: [600] }), /marginSteps/)
})

test("rhythm 'line' puts text lines, gaps, control boxes and rows on half of the body line; a heading keeps its own line; the default prints nothing", async () => {
  const { lineGrid } = await import('./derive.mjs'), { applyArchetype } = await import('./archetypes.mjs')
  // The default preset has no rhythm rows, and its other rows are unchanged by the setting's existence (negative control).
  assert.equal(derive({}).filter((r) => r.group === 'rhythm').length, 0)
  const plain = derive({ n: 16 }), lined = derive({ preset: { ...P, rhythm: 'line' }, n: 16 })
  assert.deepEqual(lined.filter((r) => r.group !== 'rhythm').map((r) => [r.id, r.px]), plain.map((r) => [r.id, r.px]))
  // The module: an even px that divides by 4. 20 at n 14, 24 at n 16 (23.5 by the formula), 36 for running text of 35.25.
  assert.deepEqual([20, 23.5, 35.25, 18, 21].map((b) => lineGrid({ bodyLine: b }).L), [20, 24, 36, 20, 24])
  for (const name of ['product', 'civic', 'editorial', 'calm', 'marketing']) {
    const rows = derive(applyArchetype(name)).filter((r) => r.group === 'rhythm'), px = (sym) => rows.find((r) => r.symbol === sym).px, L = px('L'), half = px('half-line')
    assert.equal(half, L / 2); assert.equal(L % 4, 0, `${name}: L ${L}`)
    for (const r of rows.filter((x) => / line on the grid$/.test(x.symbol))) {
      const padded = /padded/.test(r.expr); assert.ok(Number.isInteger(r.px), `${name}: ${r.symbol} ${r.px}`)
      if (!padded) assert.ok(Math.abs(r.px / half - Math.round(r.px / half)) < 1e-9, `${name}: ${r.symbol} ${r.px} is not a half-line multiple`)
    }
    for (const sym of ['gap floor', 'control box', 'row on the grid', 'around a field group']) assert.ok(Math.abs(px(sym) / half - Math.round(px(sym) / half)) < 1e-9, `${name}: ${sym}`)
    assert.ok(px('control box') >= derive(applyArchetype(name)).find((r) => r.id === 'controls.control.h').px)
  }
  // What was drawn: product rows of 40 in place of 32, civic boxes of 48 for 40; civic's heading 41px (36 × 1.15) where the formula gives 43.5; editorial's module is its running text.
  const v = (name, sym) => derive(applyArchetype(name)).find((r) => r.group === 'rhythm' && r.symbol === sym).px
  assert.equal(v('product', 'row on the grid'), 40); assert.equal(v('civic', 'control box'), 48); assert.equal(v('civic', 'heading-lg line on the grid'), 41); assert.equal(v('civic', 'around a field group'), 24)
  // The floor of 1.15 (1.3 was tried and dropped): product's 17px title stays on the 20px body line; civic's 19.75px title takes 24px. Toy was kept off the grid.
  assert.equal(v('product', 'title-lg line on the grid'), 20); assert.equal(v('product', 'body-sm line on the grid'), 20); assert.equal(v('civic', 'title-lg line on the grid'), 24); assert.equal(v('calm', 'L'), 28); assert.equal(v('marketing', 'control box'), 56)
  assert.equal(derive(applyArchetype('toy')).filter((r) => r.group === 'rhythm').length, 0)
  assert.equal(v('editorial', 'L'), 36); assert.equal(v('editorial', 'heading-sm line on the grid'), 36); assert.equal(v('editorial', 'body-md line on the grid'), 24)
  assert.throws(() => validatePreset({ rhythm: 'baseline' }), /rhythm is 'formula' or 'line'/)
})

test('a field with its help and its own actions is one group: g_c inside, the gap between groups around it, never under three times the inside', () => {
  for (const density of densities) for (const n of [13, 14, 16, 18]) { const rows = derive({ n, density }), px = (sym) => rows.find((r) => r.symbol === sym).px
    assert.ok(px('around a field group') >= 3 * px('label → control, control → help') - 1e-9, `n ${n} ${density}`); assert.equal(px('around a field group'), Math.max(px('groups in card-4'), 3 * px('label → control, control → help'))) }
})

// ---- lines: the primitive, exact presets, and the proof that replaces snapping ----
import { lines, lineText, wholeness, emit, resolveLines, isLine, lineAt, containers as containerRows, WHOLE_GROUPS } from './derive.mjs'

const lineOf = (o, id) => lines(o).find((r) => r.id === id)?.line

test('a line constant resolves to line(n) / q(n); a preset with no line comes back as it was', () => {
  assert.equal(resolveLines(PRESETS.standard, 14), PRESETS.standard)
  const P = resolveLines({ ...PRESETS.standard, slot: { a: 2, b: -8 } }, 14)   // q = 4 at 14
  assert.equal(P.slot, 5)
  assert.equal(lineAt({ a: 1, b: -2, min: 9 }, 10), 9)
  assert.ok(isLine({ a: 1, b: 0 }) && !isLine([1, 0]) && !isLine(5) && !isLine('F'))
})

test('every length of a unit preset is a line in n: standard, unsnapped, has h = 4n − 24 and I = 0.75n − 4.5', () => {
  const o = { preset: { ...PRESETS.standard, crisp: false }, n: 14 }
  assert.deepEqual(lineOf(o, 'controls.control.h'), { a: 4, b: -24 })
  assert.deepEqual(lineOf(o, 'controls.control.i'), { a: 0.75, b: -4.5 })
  assert.equal(lineText({ a: 4, b: -24 }), '4n − 24')
  assert.equal(lineText({ a: -1, b: 16 }), '−n + 16')
  assert.equal(lineText({ a: 0, b: 3 }), '3')
})

test('a floored length is not a line across its floor', () => {
  assert.equal(lineOf({ preset: PRESETS.affine, n: 10 }, 'unit.type.label-md'), null)   // n − 2 under the 9px floor at 10
  assert.deepEqual(lineOf({ preset: PRESETS.affine, n: 14 }, 'unit.type.label-md'), { a: 1, b: -2 })
})

test('affine: every source line is derived', () => {
  const diff = (preset, n) => { const L = new Map(lines({ preset, n }).map((r) => [r.id, r.line])); return Object.entries(PRESETS.affine.source).filter(([id, [a, b]]) => { const l = L.get(id); return !l || Math.abs(l.a - a) > 1e-6 || Math.abs(l.b - b) > 1e-6 }).map(([id]) => id) }
  // the type roles' floors (typeOrder) act under 14px text, so their lines are read from 14 up
  for (const n of [12, 14, 22]) assert.deepEqual(diff(PRESETS.affine, n).filter((id) => n >= 14 || !id.startsWith('unit.type.')), [], `at n = ${n}`)
  // negative control: a slot offset of −6 moves S, h and what reads them
  const bad = diff({ ...PRESETS.affine, slot: { a: 2, b: -6 } }, 14)
  assert.ok(bad.includes('controls.control.s') && bad.includes('controls.control.h'), bad.join(', '))
})

test('affine (the default) at 10, 14 and 22px: S, I, h and r are 12/1/14/4, 20/5/30/8 and 36/13/62/16, with nothing rounded', () => {
  assert.equal(DEFAULT_PRESET, 'affine')
  for (const [n, want] of [[10, [12, 1, 14, 4]], [14, [20, 5, 30, 8]], [22, [36, 13, 62, 16]]]) {
    const px = new Map(derive({ preset: PRESETS.affine, n }).map((r) => [r.id, r.px]))
    assert.deepEqual(['controls.control.s', 'controls.control.i', 'controls.control.h', 'controls.curvature.r'].map((id) => px.get(id)), want, `n = ${n}`)
  }
  assert.deepEqual(checkIdentities(derive({ preset: PRESETS.affine, n: 14 })), [])
})

test("cardRadius 'surface' gives a card h/2 and a dialog h/2 + I (15 and 20px at 14), the nested control r − I floored, 5; 'level' keeps r + I and r + 2I", () => {
  const px = (preset) => new Map(derive({ preset, n: 14 }).map((r) => [r.id, r.px]))
  const ids = ['controls.curvature.r_s', 'controls.curvature.r', 'containers.curvature.r-card-slot', 'containers.curvature.r-dialog']
  assert.deepEqual(ids.map((id) => px(PRESETS.affine).get(id)), [5, 8, 15, 20])
  const rows = containerRows({ preset: PRESETS.affine, n: 14 }), at = (name) => rows.find((r) => r.container === name).radius[0].q
  assert.deepEqual(['Popover, tooltip', 'Card', 'Nested card, well', 'Dialog, sheet'].map(at), [15, 15, 8, 20])
  // the earlier rule, a step of I per level, is still a value a preset may name
  const level = { ...PRESETS.affine, cardRadius: 'level' }
  assert.deepEqual(ids.map((id) => px(level).get(id)), [5, 8, 13, 18])
  assert.equal(containerRows({ preset: level, n: 14 }).find((r) => r.container === 'Dialog, sheet').radius[0].q, 18)
})

// Affine UI 0.43.0 (@affine-ui/tokens geometry.css), evaluated at 10, 14 and 22px and fitted with fit.mjs --lines: the rows the refit moved or added.
const KIT_0_43 = {
  'containers.curvature.r-card-slot': [7, 15, 31],          // --radius-surface, H/2 (D89)
  'containers.curvature.r-dialog': [8, 20, 44],             // --radius-dialog, H/2 + M (D89)
  'collections.border.d_c-inner-padding': [0, 4, 12],       // list padding inside the border, I = M − B (D112)
  'controls.control.button-end': [7, 15, 31],               // --control-end-empty, H/2 (D112)
  'containers.gap.between-form-fields': [7, 15, 31],        // --levels-group-gap, H/2
  'layout.grid.m': [14, 30, 62],                            // --page-margin, H
  'collections.width.popup-step': [14, 30, 62],             // --popup-step, H (D59)
  'collections.width.popup-cap': [168, 360, 744],           // --popup-cap, 12H (D67)
  'controls.icon.mark-2-a.sm-label': [2, 10, 26],           // an alert's icon gap, 2M (D116)
  'controls.gap.grouped': [4, 10, 26],                      // --control-row-gap, max(2M, 4px): the floor holds at 10
  'layout.gap.card': [14, 30, 62],                          // --page-margin, H: the gap between surfaces (page-factor)
}

test('affine refit to Affine UI 0.43.0: the new source lines hold at 10, 14 and 22px, each equal to the kit', () => {
  for (const [k, n] of [[0, 10], [1, 14], [2, 22]]) {
    const px = new Map(derive({ preset: PRESETS.affine, n }).map((r) => [r.id, r.px]))
    for (const [id, want] of Object.entries(KIT_0_43)) {
      const [a, b, floor = -Infinity] = PRESETS.affine.source[id] ?? []
      assert.equal(Math.max(a * n + b, floor), want[k], `${id}: its source line at n = ${n}`)
      assert.equal(px.get(id), want[k], `${id} at n = ${n}`)
    }
  }
  // the identities that read these rows still hold: one item plus 2d_c is h, and T stays 2I for a text control
  assert.deepEqual(checkIdentities(derive({ preset: PRESETS.affine, n: 14 })), [])
  // negative control: the 0.11.1 card and dialog lines (r + I, r + 2I) disagree with the kit at 14
  const old = new Map(derive({ preset: { ...PRESETS.affine, cardRadius: 'level' }, n: 14 }).map((r) => [r.id, r.px]))
  assert.notEqual(old.get('containers.curvature.r-card-slot'), KIT_0_43['containers.curvature.r-card-slot'][1])
  // negative controls: the earlier rows, min(cap, I) between controls and G between surfaces, miss the kit at 14 (5 and 10)
  const { rowGap, surfaceGap, ...earlier } = PRESETS.affine.spacing
  const prev = new Map(derive({ preset: { ...PRESETS.affine, spacing: earlier }, n: 14 }).map((r) => [r.id, r.px]))
  assert.deepEqual(['controls.gap.grouped', 'layout.gap.card'].map((id) => prev.get(id)), [5, 10])
  // the floor bites: without it the row gap is 2 at 10, under the kit's 4
  assert.equal(derive({ preset: { ...PRESETS.affine, spacing: { ...PRESETS.affine.spacing, rowGap: { a: 2, b: -18 } } }, n: 10 }).find((r) => r.id === 'controls.gap.grouped').px, 2)
  // unit presets do not take the kit's own rows
  assert.ok(!derive({ n: 14 }).some((r) => r.id === 'controls.control.button-end' || r.id === 'collections.width.popup-step' || r.id === 'controls.icon.mark-2-a.sm-label'))
})

test('popup width: whole steps of h, at least one, capped at 12h; a width that is not a step fails', async () => {
  const { popupWidth } = await import('./derive.mjs')
  const faults = (fn, h, steps) => [1, h - 1, h, h + 1, 2.5 * h, 11 * h + 1, 12 * h, 40 * h].filter((content) => {
    const w = fn({ content, step: h, steps })
    return Math.abs(w / h - Math.round(w / h)) > 1e-9 || w > steps * h || w < Math.min(content, steps * h) - 1e-9 || w - content >= h
  })
  for (const n of [10, 14, 22]) {
    const px = new Map(derive({ preset: PRESETS.affine, n }).map((r) => [r.id, r.px])), h = px.get('controls.control.h')
    assert.equal(px.get('collections.width.popup-step'), h)
    assert.equal(px.get('collections.width.popup-cap'), 12 * h)
    assert.deepEqual(faults(popupWidth, h, PRESETS.affine.popup.steps), [], `n = ${n}`)
  }
  assert.deepEqual([31, 30, 1, 500].map((content) => popupWidth({ content, step: 30, steps: 12 })), [60, 30, 30, 360])
  // negative controls: the content width itself, and a step rounded to the nearest, both leave the steps
  assert.ok(faults(({ content, steps, step }) => Math.min(content, steps * step), 30, 12).length > 0)
  assert.ok(faults(({ content, steps, step }) => Math.min(Math.round(content / step), steps) * step, 30, 12).length > 0)
  assert.throws(() => validatePreset({ popup: { steps: 0 } }), /popup is \{ steps \}/)
})

test('icon gap scales with the mark: a mark k times the small icon stands k·I off its label; a fixed gap fails at k = 2', async () => {
  const { markGap } = await import('./derive.mjs')
  for (const n of [10, 14, 22]) {
    const px = new Map(derive({ preset: PRESETS.affine, n }).map((r) => [r.id, r.px])), I = px.get('controls.control.i')
    assert.equal(px.get('controls.icon.mark-2-a.sm'), 2 * px.get('controls.icon.a.sm'))
    assert.equal(px.get('controls.icon.icon-box-label'), markGap(1, I))
    assert.equal(px.get('controls.icon.mark-2-a.sm-label'), markGap(2, I))
    // the ratio holds: gap / I = mark / a.sm
    assert.equal(px.get('controls.icon.mark-2-a.sm-label') / I, px.get('controls.icon.mark-2-a.sm') / px.get('controls.icon.a.sm'))
  }
  // negative control: iconGap 'fixed' prints no scaled row, and a fixed I misses the kit's 2M at 14
  assert.ok(!derive({ preset: { ...PRESETS.affine, iconGap: 'fixed' }, n: 14 }).some((r) => r.id === 'controls.icon.mark-2-a.sm-label'))
  assert.notEqual(markGap(1, 5), KIT_0_43['controls.icon.mark-2-a.sm-label'][1])
  assert.throws(() => validatePreset({ iconGap: 'scaled' }), /iconGap is 'fixed' or 'mark'/)
})

test('wholeness: affine, with unit presets as negative controls', () => {
  const w = wholeness({ preset: PRESETS.affine })
  // the passing case: every row that is not whole at every n is one the preset names, and no name is stale
  assert.deepEqual([w.unnamed.length, w.stale.length], [0, 0])
  assert.equal(w.fractional.length + w.halfStep.length, PRESETS.affine.fractional.length)
  // negative controls: a name taken away is an unnamed row; a name for a whole row is stale
  assert.deepEqual(wholeness({ preset: { ...PRESETS.affine, fractional: PRESETS.affine.fractional.filter((id) => id !== 'controls.icon.a.md') } }).unnamed.map((r) => r.id), ['controls.icon.a.md'])
  assert.deepEqual(wholeness({ preset: { ...PRESETS.affine, fractional: [...PRESETS.affine.fractional, 'controls.control.h'] } }).stale, ['controls.control.h'])
  assert.ok(w.halfStep.some((r) => r.id === 'controls.icon.a.md'))
  // A whole-slope, whole-offset line is whole at every n: none of the control stratum's own constants appears.
  for (const id of ['controls.control.s', 'controls.control.i', 'controls.control.h', 'controls.curvature.r']) assert.ok(![...w.fractional, ...w.halfStep].some((r) => r.id === id), id)
  // negative controls: without snapping, standard (q = ½n − 3) and ladder (q = ¾n − 6.75) leave the pixel grid
  assert.ok(wholeness({ preset: PRESETS.standard }).fractional.length > 20 && wholeness({ preset: PRESETS.standard }).unnamed.length > 20)
  assert.ok(wholeness({ preset: PRESETS.ladder }).fractional.length > wholeness({ preset: PRESETS.standard }).fractional.length)
  // negative control: a half-px slot slope makes h fractional at odd n
  const bent = wholeness({ preset: { ...PRESETS.affine, slot: { a: 2.5, b: -8 } } })
  assert.ok([...bent.fractional, ...bent.halfStep].some((r) => r.id === 'controls.control.h'))
})

test('an exact preset snaps nothing: a quarter depth and a page gutter keep their lines', () => {
  const o = { preset: PRESETS.affine, n: 13 }
  assert.deepEqual(lineOf(o, 'containers.gap.separate-rows-card-d'), { a: 0.5, b: -2 })   // d/4 with d = 2n − 8
  assert.deepEqual(lineOf(o, 'layout.grid.g'), { a: 2, b: -18 })
})

test('emit: each line becomes a custom property in 1em with an exact em fallback at 16, named by its whole row id', () => {
  const E = emit({ preset: PRESETS.affine, n: 14 }), by = new Map(E.map((e) => [e.id, e]))
  assert.equal(by.get('controls.control.h').name, '--controls-control-h')
  assert.equal(by.get('controls.control.h').css, 'calc(4 * 1em - 26px)')
  assert.equal(by.get('controls.control.h').fallback, 'calc(19 / 8 * 1em)')   // (4·16 − 26) / 16
  assert.equal(by.get('controls.control.s').fallback, 'calc(3 / 2 * 1em)')
  assert.equal(by.get('controls.curvature.r_s').css, 'max(3px, calc(1 * 1em - 9px))')   // I once I ≥ r − I, from n 12; r/2 = 3 below it
  assert.ok(!E.some((e) => /\d\.\d{4,}/.test(e.fallback)), 'no truncated digits')
})

test('a gutterless grid: twelve columns of (W − 2M)/12 touch, and a card on them pads itself by the column inset', () => {
  const px = new Map(derive({ preset: PRESETS.affine, n: 14, width: 1280, columns: 12 }).map((r) => [r.id, r.px]))
  assert.equal(px.get('layout.grid.w-w-1280px-n-12'), (1280 - 2 * 30) / 12)
  assert.equal(px.get('layout.grid.column-inset'), 5)
  // negative control: the same width under standard keeps its gutters, so twelve columns and eleven gutters fill it
  const st = new Map(derive({ preset: { ...PRESETS.standard, crisp: false }, n: 14, width: 1280, columns: 12 }).map((r) => [r.id, r.px]))
  assert.ok(Math.abs(12 * st.get('layout.grid.w-w-1280px-n-12') + 11 * st.get('layout.grid.g') + 2 * st.get('layout.grid.m') - 1280) < 1e-9)
})

test('marks.sizes: check box, switch and range at the three icon sizes, each from its own mark; 14px gives 14, 17 and 20', () => {
  const px = new Map(derive({ preset: PRESETS.affine, n: 14 }).map((r) => [r.id, r.px]))
  assert.deepEqual(['sm', 'md', 'lg'].map((t) => px.get(`controls.mark.mark.${t}`)), [14, 17, 20])
  assert.deepEqual(['sm', 'md', 'lg'].map((t) => px.get(`controls.mark.switch-track.${t}`)), [24, 30, 36])
  assert.deepEqual(['sm', 'md', 'lg'].map((t) => px.get(`controls.mark.switch-thumb.${t}`)), [10, 13, 16])
  assert.equal(px.get('controls.mark.range-track.lg'), 4)                       // (20 − 8) / 3
  assert.equal(new Map(derive({ preset: PRESETS.affine, n: 10 }).map((r) => [r.id, r.px])).get('controls.mark.range-track.sm'), 1)   // (10 − 8)/3 is under a border
  // a preset without marks.sizes prints none of these rows
  assert.ok(!derive({ n: 14 }).some((r) => r.id.startsWith('controls.mark.mark.')))
})

test('a shell: the header is a row, and the docking width is panel + measure + 2M (68n − 36 in affine)', () => {
  assert.deepEqual(lineOf({ preset: PRESETS.affine, n: 14 }, 'layout.width.docking-width'), { a: 68, b: -36 })
  assert.equal(new Map(derive({ preset: PRESETS.affine, n: 14 }).map((r) => [r.id, r.px])).get('layout.width.header'), 50)
  assert.ok(!derive({ n: 14 }).some((r) => r.id === 'layout.width.docking-width'))
})

// --emit css --scope F: the lines read a registered length the scope sets to its own 1em, so an element with another font size inside it reads the scope's.
import { spawnSync as runSync } from 'node:child_process'
const emitCss = (...args) => { const r = runSync(process.execPath, [new URL('./derive.mjs', import.meta.url).pathname, '--emit', 'css', ...args], { encoding: 'utf8' }); assert.equal(r.status, 0, r.stderr); return r.stdout }
const decls = (text) => [...text.matchAll(/^ {2}(--[\w-]+): (.+?);(?: \/\*.*\*\/)?$/gm)].map((m) => [m[1], m[2]])
/** What the scoped output gets wrong against the unregistered one: [] when it is right. */
function scopeFaults(scoped, plain, F, sel) {
  const faults = [], scopeDecl = `  --${F}: 1em;`
  const props = scoped.match(/@property\b/g) ?? []
  if (props.length !== 1) faults.push(`${props.length} @property rules`)
  if (!scoped.includes(`@property --${F} { syntax: "<length>"; inherits: true; initial-value: 16px; }`)) faults.push(`no <length> @property --${F}`)
  const lines = scoped.split('\n'), at = lines.indexOf(scopeDecl)
  if (at < 0) faults.push(`no ${scopeDecl.trim()}`)
  else if (lines[at - 1] !== `${sel} {`) faults.push(`--${F} is not set on ${sel}`)
  lines.forEach((l, i) => { if (i !== at && l.includes('1em')) faults.push(`1em outside the scope declaration: ${l.trim()}`) })
  const S = decls(scoped).filter(([k]) => k !== `--${F}`), P = decls(plain)
  if (S.length !== P.length) faults.push(`${S.length} lines, the unregistered output has ${P.length}`)
  P.forEach(([k, v], i) => {
    const [sk, sv] = S[i] ?? []
    if (sk !== k) faults.push(`line ${i} is ${sk}, not ${k}`)
    else if (sv !== v.replaceAll('1em', `var(--${F})`)) faults.push(`${k}: ${sv} does not keep a and b of ${v}`)
  })
  return faults
}

test('--emit css --scope F: one registered <length>, set to 1em on the scope selector, and every line in var(--F) with the a and b of the unregistered output', () => {
  for (const preset of ['ladder', 'affine']) {
    const plain = emitCss('--preset', preset), scoped = emitCss('--preset', preset, '--scope', 'F')
    assert.deepEqual(scopeFaults(scoped, plain, 'F', ':root, [data-scope]'), [], preset)
    assert.ok(decls(scoped).some(([k, v]) => k === '--controls-control-h' && /^calc\(-?[\d.]+ \* var\(--F\)( [+-] [\d.]+px)?\)$/.test(v)), `${preset}: h is calc(a * var(--F) + b px)`)
    // negative control: a copy that leaves one line on 1em fails the check
    const leaky = scoped.replace(/(--controls-control-h: calc\([\d.]+ \* )var\(--F\)/, '$11em')
    assert.notEqual(leaky, scoped)
    assert.ok(scopeFaults(leaky, plain, 'F', ':root, [data-scope]').length > 0, 'a line left on 1em passes')
  }
  const own = emitCss('--preset', 'ladder', '--scope', 'size', '--scope-selector', '.scope')
  assert.deepEqual(scopeFaults(own, emitCss('--preset', 'ladder'), 'size', '.scope'), [])
})

/** Where an ordered type scale breaks its order at n: label ≤ body < title < subheading < heading < display per column (label and body meet at the 9px floor), 2px apart from title up (display 4), none under the floor. */
const typeOrderFaults = (preset, n) => {
  const O = PRESETS.affine.typeOrder, px = new Map(derive({ preset, n }).map((r) => [r.id, r.px])), out = []
  for (const col of O.columns) O.roles.forEach((role, i) => {
    const z = px.get(`unit.type.${role}-${col}`), below = i ? px.get(`unit.type.${O.roles[i - 1]}-${col}`) : undefined
    if (z < O.floor) out.push(`${role}-${col} at n ${n} is ${z}, under ${O.floor}`)
    if (below !== undefined && z < below) out.push(`${role}-${col} at n ${n} is under ${O.roles[i - 1]}`)
    if (i >= O.roles.indexOf(O.from) && z - below < (role === 'display' ? O.displayGap : O.gap)) out.push(`${role}-${col} at n ${n} sits ${z - below} above ${O.roles[i - 1]}`)
  })
  return out
}

test('type order: in each column the six roles rise, 2px apart from title up (display 4), none under 9px, at every n from 10 to 24', () => {
  for (let n = 10; n <= 24; n++) assert.deepEqual(typeOrderFaults(PRESETS.affine, n), [], `n = ${n}`)
  // the floors act only under 14px: from 14 every role is its own line
  assert.equal(derive({ preset: PRESETS.affine, n: 12 }).find((r) => r.id === 'unit.type.heading-md').px, 18) // the line gives 16
  // negative control: without typeOrder the bare lines cross under 14px
  const { typeOrder, ...bare } = PRESETS.affine
  assert.ok(typeOrderFaults(bare, 10).length > 0)
})

test('space tiers: the page margin, section gap and display take the full factor, the dialog and card the inner max(1, factor / 2)', () => {
  const px = (o) => new Map(derive({ preset: PRESETS.affine, n: 16, ...o }).map((r) => [r.id, r.px]))
  const wide = { ...PRESETS.affine, spaceTiers: { ...PRESETS.affine.spaceTiers, wide: { text: 0, factor: 4 } } }
  const base = px({}), w = new Map(derive({ preset: wide, n: 16, space: 'wide' }).map((r) => [r.id, r.px]))
  for (const id of ['layout.grid.m', 'layout.gap.section', 'unit.type.display-md']) close(w.get(id), 4 * base.get(id))
  close(w.get('containers.frame.dialog-inset'), 2 * base.get('containers.frame.dialog-inset'))
  // the shipped tiers: content and brand at 14px product text read the kit (page 57 and 92, section 36 and 56)
  close(px({ n: 14, space: 'content' }).get('layout.grid.m'), 57); close(px({ n: 14, space: 'brand' }).get('layout.gap.section'), 56)
  // negative control: a tier the preset does not hold, and a tier on a preset with none, are refused
  assert.throws(() => derive({ preset: PRESETS.affine, space: 'poster' }), /not one of/)
  assert.throws(() => derive({ preset: PRESETS.standard, space: 'content' }), /no space tiers/)
})

test('--emit in a space tier: each declaration read at the tier\'s font size gives derive() in that tier', () => {
  for (const space of ['content', 'brand']) {
    const P = PRESETS.affine, E = emit({ preset: P, n: 14, space }), env = Object.fromEntries(E.map((e) => [e.name, e.css])), text = P.spaceTiers[space].text
    for (const F of [14, 16, 20]) {
      const want = new Map(derive({ preset: P, n: F - text, space }).map((r) => [r.id, r.px]))
      for (const e of E) assert.ok(Math.abs(cssAt(e.css, F, env) - want.get(e.alias ?? e.id)) < 1e-9, `${space} ${e.id} at F ${F}`)
    }
  }
  // negative control: the product emit read in the content tier is off at the page margin
  const E = emit({ preset: PRESETS.affine, n: 14 }), m = E.find((e) => e.id === 'layout.grid.m')
  assert.notEqual(cssAt(m.css, 16), derive({ preset: PRESETS.affine, n: 14, space: 'content' }).find((r) => r.id === 'layout.grid.m').px)
})

test('affine keeps --unit-type-label and its line for the kit: each an alias of label-md, every other preset unchanged', () => {
  for (const name of ['affine', 'affine-square-dense', 'affine-editorial']) {
    const D = new Map(decls(emitCss('--preset', name)))
    // each name resolves, through var() chains, to a declaration that is not itself a var()
    const resolve = (k, seen = 0) => { const v = D.get(k); assert.ok(v !== undefined, `${name}: ${k} is not declared`); const m = v.match(/^var\((--[\w-]+)\)$/); return m && seen < 8 ? resolve(m[1], seen + 1) : v }
    assert.equal(D.get('--unit-type-label'), 'var(--unit-type-label-md)', name)
    assert.equal(D.get('--unit-type-label-line'), 'var(--unit-type-label-md-line)', name)
    assert.equal(resolve('--unit-type-label'), D.get('--unit-type-label-md'), name)
    assert.ok(resolve('--unit-type-label-line'), name)
    // the alias reads label-md's derive() row, so a check that maps names to rows compares the same px
    const E = emit({ preset: PRESETS[name] }), al = E.find((e) => e.name === '--unit-type-label')
    assert.equal(al.alias, 'unit.type.label-md'); assert.equal(al.px, E.find((e) => e.id === 'unit.type.label-md').px)
  }
  // standard and ladder keep their own label row, a line, with no alias
  for (const name of ['standard', 'ladder']) {
    const E = emit({ preset: PRESETS[name] }), l = E.find((e) => e.name === '--unit-type-label')
    assert.ok(l && !l.alias && !l.css.startsWith('var('), name)
  }
})
