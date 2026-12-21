// node --test fit.test.mjs
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { PRESETS, STRATA, derive, system, crisp } from './derive.mjs'
import { fit, fitUnit, kappaFor, targetPx, compareHtml, report } from './fit.mjs'

const P = PRESETS.standard, X = system(P)
const close = (a, b, e = 1e-6) => assert.ok(Math.abs(a - b) < e, `${a} ≠ ${b}`)

/** A project built exactly on the standard preset at n, density dn, card depth d (all κ at the soft anchor). */
function standardProject(n, dn = 'default', d = 5) {
  const X = system(crisp(P, n)), q = X.q(n), I = X.I(dn) * q, h = X.h(dn) * q, r = X.radius(0.75, dn) * q, rf = Math.min(r, P.soft * q)
  return { source: `standard ${n} ${dn}`, n, lengths: [
    { id: 'button.height', role: 'height', px: h }, { id: 'button.label-inset', role: 'label-inset', px: 2 * I },
    { id: 'button.radius', role: 'radius', px: r }, { id: 'button.icon', role: 'icon', px: P.icons.md * q },
    { id: 'toolbar.control-gap', role: 'control-gap', px: X.levelGutter('group', dn) * q },
    { id: 'menu.frame-depth', role: 'frame-depth', px: X.dc(dn) * q }, { id: 'menu.frame-radius', role: 'frame-radius', px: rf },
    { id: 'menu.row', role: 'row', px: X.frameRow(dn) * q }, { id: 'menu.row-radius', role: 'row-radius', px: rf - X.dc(dn) * q }, { id: 'menu.item-inset', role: 'item-inset', px: 2 * I - X.dc(dn) * q },
    { id: 'card.card-depth', role: 'card-depth', px: d * q }, { id: 'card.card-radius', role: 'card-radius', px: (d + P.soft) * q }, { id: 'card.card-gap', role: 'card-gap', px: (d / 2) * q },
    { id: 'page.gutter', role: 'gutter', px: (Math.round(P.levels.page * X.I(dn)) / 2) * q }, { id: 'page.margin', role: 'margin', px: P.levels.page * I },
  ] }
}

test('standard at 14 fits itself: q 4, I 1.5q, every length at both targets, every identity holds', () => {
  const R = fit(standardProject(14))
  close(R.q, 4); close(R.strata.controls.I, 6); close(R.strata.controls.S, 20); close(R.kappa.control, 0.75)
  for (const t of STRATA) { assert.equal(R.conformance[t].fitted, 1, t); assert.equal(R.conformance[t].preset, 1, t) }
  assert.ok(R.checks.every((c) => c.ok), JSON.stringify(R.checks.filter((c) => !c.ok)))
  assert.equal(R.refDensity, 'default')
})

// At odd q (16px gives q = 5) the crisp preset puts S, I and g_c on whole px, off exact q multiples, so a self-fit is tested at 18px.
test('standard at 18 loose fits itself: q 6, I 2q', () => {
  const R = fit(standardProject(18, 'loose', 4))
  close(R.q, 6); close(R.strata.controls.I, 12); assert.equal(R.refDensity, 'loose')
  for (const t of STRATA) assert.equal(R.conformance[t].preset, 1, t)
})

test('an outlier is flagged and pulled to the fitted value', () => {
  const p = standardProject(14)
  p.lengths.push({ id: 'input.radius', role: 'radius', px: 7 })
  const R = fit(p), l = R.lengths.find((x) => x.id === 'input.radius')
  close(l.fitted, 12); close(l.dFitted, 5)
  assert.ok(R.conformance.controls.fitted < 1)
  assert.match(report(R), /input\.radius: 7px/)
})

test('a tailwind-like project: q 4, I 2q, S 6q; the card that is less round than its padding is caught', () => {
  const R = fit({ n: 16, lengths: [
    { id: 'button.height', role: 'height', px: 40 }, { id: 'button.label-inset', role: 'label-inset', px: 16 }, { id: 'button.radius', role: 'radius', px: 6 },
    { id: 'button.icon', role: 'icon', px: 16 }, { id: 'menu.frame-depth', role: 'frame-depth', px: 4 }, { id: 'menu.frame-radius', role: 'frame-radius', px: 8 },
    { id: 'menu.row', role: 'row', px: 36 }, { id: 'menu.row-radius', role: 'row-radius', px: 4 },
    { id: 'card.card-depth', role: 'card-depth', px: 24 }, { id: 'card.card-radius', role: 'card-radius', px: 12 },
    { id: 'page.gutter', role: 'gutter', px: 24 }, { id: 'page.margin', role: 'margin', px: 32 },
  ] })
  close(R.q, 4); close(R.strata.controls.I, 8); close(R.strata.controls.S, 24)
  assert.equal(R.preset.slot, 6); assert.equal(R.preset.inset.default, 2)
  assert.ok(R.checks.find((c) => c.name.startsWith('concentric rows')).ok)
  assert.equal(R.checks.find((c) => c.name.startsWith('concentric card')).ok, false)
  // Its 36px menu rows are S + 2m_c (24 + 2·6): the menu-row formula, so the check passes.
  assert.equal(R.checks.find((c) => c.name.startsWith('row 36px')).ok, true)
  assert.equal(R.preset.frameRow, 'm_c')
  // The fitted preset reproduces h exactly through derive.
  const h = derive({ preset: R.preset, n: 16 }).find((x) => x.symbol === 'h')
  close(h.px, 40)
})

test('the unit search prefers the prior among equally good divisors and reports them', () => {
  const u = fitUnit([4, 8, 12, 16, 24, 32, 40], { prior: 5 })
  close(u.q, 4); assert.ok(u.candidates.some((c) => c.q === 2))
  close(fitUnit([6, 12, 20, 32], { prior: 4 }).q, 4)
})

test('kappaFor inverts r(κ) at every density', () => {
  for (const dn of Object.keys(P.inset)) for (const k of [0, 0.2, 0.5, 0.75, 0.9, 1]) {
    const q = X.q(14), r = X.radius(k, dn) * q
    close(kappaFor(r, X.h(dn) * q, P.soft * q, P.softAnchor), k, 1e-9)
  }
})

test('a stratum on another grid gets its own unit; the others keep the shared one', () => {
  const p = standardProject(14)
  p.lengths = p.lengths.filter((l) => !l.id.startsWith('card.')).concat([
    { id: 'card.card-depth', role: 'card-depth', px: 25 }, { id: 'card.card-radius', role: 'card-radius', px: 35 }, { id: 'card.card-gap', role: 'card-gap', px: 15 },
  ])
  const R = fit(p)
  close(R.q, 4); assert.ok(R.units.containers); close(R.units.containers.a * 14 + R.units.containers.b, 5)
  assert.equal(R.units.controls, undefined)
  const d = targetPx({ role: 'card-depth', stratum: 'containers', px: 25 }, { P: R.preset, n: 14, density: 'default', kappa: R.kappa, d: 5 })
  close(d, 25)
})

test('derive tags every row with a stratum and filters by one', () => {
  const rows = derive({ n: 14 })
  assert.ok(rows.every((r) => ['unit', ...STRATA].includes(r.stratum)))
  for (const t of STRATA) {
    const only = derive({ n: 14, stratum: t })
    assert.ok(only.some((r) => r.stratum === t)); assert.ok(only.every((r) => r.stratum === t || r.group === 'scale'))
  }
  assert.equal(rows.find((r) => r.symbol === 'h').stratum, 'controls')
  assert.equal(rows.find((r) => r.symbol === 'r_row').stratum, 'collections')
  assert.equal(rows.find((r) => r.symbol.startsWith('R card-4')).stratum, 'containers')
  assert.equal(rows.find((r) => r.symbol === 'G').stratum, 'layout')
})

test('a preset unit per stratum changes only that stratum’s px', () => {
  const Q = { ...P, units: { containers: { a: 0.5, b: -2 } } }
  const a = derive({ n: 14 }), b = derive({ preset: Q, n: 14 })
  const px = (rows, sym) => rows.find((r) => r.symbol === sym).px
  close(px(a, 'h'), px(b, 'h')); close(px(b, 'd_c'), px(a, 'd_c'))
  close(px(b, 'blocks in a group, card-4'), 10); close(px(a, 'blocks in a group, card-4'), 8)
})

test('the compare page draws each component three times', () => {
  const html = compareHtml(fit(standardProject(14)))
  assert.equal((html.match(/<figure>/g) || []).length, 3 * 5)
  assert.match(html, /<title>Geometry fit<\/title>/)
  assert.match(html, /prefers-color-scheme:dark/)
})

test('two scopes recover the unit line q = a·n + b', () => {
  const tag = (p, n) => p.lengths.map((l) => ({ ...l, id: `${n}.${l.id}`, n }))
  const R = fit({ n: 14, lengths: [...tag(standardProject(14), 14), ...tag(standardProject(18), 18)] })
  close(R.unit.a, 0.5); close(R.unit.b, -3); close(R.q, 4)
  for (const t of STRATA) assert.equal(R.conformance[t].preset, 1, t)
})

test('a padding that did not absorb its border is read without it and named', () => {
  const p = standardProject(14)
  for (const l of p.lengths) if (l.role === 'card-depth') { l.px += 1; l.border = 1 }
  const R = fit(p)
  close(R.strata.containers.d, 20)
  assert.ok(R.notes.some((n) => /does not absorb the border/.test(n)))
  assert.ok(R.lengths.find((l) => l.role === 'card-depth').borderOnly)
})

test('control sizes that keep the slot are read as densities', () => {
  const R = fit({ n: 14, lengths: [
    { id: 'toggle.height', role: 'height', px: 36 }, { id: 'toggle.label-inset', role: 'label-inset', px: 17, border: 1 }, { id: 'toggle.radius', role: 'radius', px: 8 },
    { id: 'button-sm.height', role: 'height', px: 32 }, { id: 'button-sm.label-inset', role: 'label-inset', px: 12, border: 0 },
    { id: 'list.row', role: 'row', px: 32 }, { id: 'tabs.host-depth', role: 'host-depth', px: 3, border: 0 },
  ] })
  close(R.strata.controls.S, 20); close(R.strata.controls.I, 8)
  assert.equal(R.preset.inset.default, 2); assert.equal(R.preset.inset.compact, 1.5)
  const sm = R.lengths.find((l) => l.id === 'button-sm.height')
  assert.equal(sm.density, 'compact'); close(sm.dFitted, 0)
  close(R.lengths.find((l) => l.id === 'list.row').dFitted, 0)
  // A padding that records no border is never read as one.
  assert.ok(!R.notes.some((x) => x.includes('host depth')))
  assert.equal(R.lengths.find((l) => l.id === 'tabs.host-depth').borderOnly, false)
})

// ---- rendered hosts: raw depth, corner shape and border paint (#389, #392)
/** A 32px button and one host, as collect.js returns them. */
const hosted = ({ px = 3, border, paint, R = 8, seg = 26, r = 5, shape, segShape = shape, axes }) => ({ source: 'host', n: 14, lengths: [
  { id: 'plain.height', role: 'height', px: 32 }, { id: 'plain.label-inset', role: 'label-inset', px: 12, border: 1 }, { id: 'plain.radius', role: 'radius', px: 8 },
  { id: 'tabs.host-height', role: 'host-height', px: 32 }, { id: 'tabs.host-depth', role: 'host-depth', px, ...(border === undefined ? {} : { border }), ...(paint ? { paint } : {}) },
  { id: 'tabs.host-radius', role: 'host-radius', px: R, ...(shape ? { shape } : {}) },
  { id: 'tabs.segment', role: 'segment', px: seg }, { id: 'tabs.segment-radius', role: 'segment-radius', px: r, ...(segShape ? { shape: segShape } : {}), ...(axes ? { axes } : {}) },
] })
const fills = (R) => R.checks.find((c) => c.name.startsWith('segments fill the host'))
const nested = (R) => R.checks.find((c) => c.name.startsWith('concentric segments'))

test('a bordered and a borderless host with the same outer depth pass 26/5; a 22px segment fails the fill (#389)', () => {
  for (const border of [1, 0, undefined]) {
    const R = fit(hosted({ border }))
    close(R.q, 4)
    assert.equal(fills(R).ok, true, fills(R).detail); assert.equal(nested(R).ok, true, nested(R).detail)
    assert.equal(R.strata.collections.host.depth, 3)
    assert.equal(R.lengths.find((l) => l.role === 'host-depth').border, border)
    assert.equal(/border not recorded/.test(fills(R).detail), border === undefined, fills(R).detail)
    assert.equal(fills(fit(hosted({ border, seg: 22 }))).ok, false)
  }
  // The nominal estimate still takes the recorded border off, for the grid.
  assert.equal(fit(hosted({ border: 1 })).strata.collections.host.hd, 2)
})

test('each host is checked against its own segment, not the most frequent one (#389)', () => {
  const one = hosted({ border: 1 }), two = hosted({ px: 5, border: 1, seg: 22, r: 3 }).lengths.filter((l) => l.id.startsWith('tabs.')).map((l) => ({ ...l, id: l.id.replace('tabs', 'wide') }))
  const all = (seg) => fit({ ...one, lengths: [...one.lengths, ...two.map((l) => (l.role === 'segment' ? { ...l, px: seg } : l))] }).checks.filter((c) => /segments/.test(c.name))
  assert.equal(all(22).length, 4); assert.ok(all(22).every((c) => c.ok), JSON.stringify(all(22)))
  assert.deepEqual(all(26).filter((c) => !c.ok).map((c) => c.name.endsWith('(wide)')), [true])
})

test('opt-in corners take the diagonal clearance of equations.md › 5; round ones keep R − e (#392)', () => {
  const K = 'superellipse(1.75)', soft = { R: 16, shape: K }
  const track = (r, paint = 'continuous') => nested(fit(hosted({ ...soft, border: 0, paint, r })))
  const ringed = (r) => nested(fit(hosted({ ...soft, border: 1, paint: 'separate', r })))
  assert.equal(track(11.28).ok, true, track(11.28).detail); assert.equal(ringed(11.85).ok, true, ringed(11.85).detail)
  // A border painted as one with the track takes b = 0, whatever its width.
  assert.equal(nested(fit(hosted({ ...soft, border: 1, paint: 'continuous', r: 11.28 }))).ok, true)
  for (const c of [track(13), ringed(13), track(11.85), ringed(11.28)]) assert.equal(c.ok, false, c.detail)
  assert.doesNotMatch(track(11.28).detail, /= 13px/)
  // Neither target sends an opted-in segment back to the round step.
  const row = fit(hosted({ ...soft, border: 0, paint: 'continuous', r: 11.28 })).lengths.find((l) => l.role === 'segment-radius')
  assert.ok(row.fitted < 13 - 0.26, `fitted ${row.fitted}`)
  assert.equal(nested(fit(hosted({ border: 1, paint: 'separate' }))).ok, true)
  assert.equal(nested(fit(hosted({ border: 1, shape: 'round' }))).ok, true)
  assert.equal(nested(fit(hosted({ border: 1, r: 6 }))).ok, false)
  assert.match(nested(fit(hosted({ border: 1 }))).detail, /round corners assumed/)
  assert.doesNotMatch(nested(fit(hosted({ border: 1, shape: 'round' }))).detail, /assumed/)
})

test('what the diagonal rule cannot settle goes to visual review, neither passed nor failed (#392)', () => {
  const K = 'superellipse(1.75)', soft = { R: 16, border: 1, paint: 'separate', shape: K, r: 11.85 }
  for (const [why, data] of [
    [/floor/, { ...soft, px: 6, seg: 20, r: 8 }],
    [/paint/, { ...soft, paint: 'unknown' }],
    [/paint/, { ...soft, paint: undefined }],
    [/border/, { ...soft, border: undefined }],
    [/K = 2\b/, { ...soft, shape: 'superellipse(2)' }],
    [/K = 2\b/, { ...soft, shape: 'squircle' }],
    [/shape/, { ...soft, segShape: 'round' }],
    [/shape/, { ...soft, shape: undefined, segShape: K }],
    [/axes/, { ...soft, axes: [16, 11.85] }],
  ]) {
    const R = fit(hosted(data)), c = nested(R)
    assert.equal(c.ok, null, `${why}: ${c.detail}`); assert.match(c.review, why)
    assert.match(report(R), /\? collections: concentric segments.*visual review/)
    assert.equal(R.lengths.find((l) => l.role === 'segment-radius').review, c.review)
  }
})

test('an icon edge gives I itself, border included once (#390)', () => {
  const R = fit({ n: 14, lengths: [
    { id: 'lead.height', role: 'height', px: 32 }, { id: 'lead.inset', role: 'inset', px: 6, border: 1 }, { id: 'lead.radius', role: 'radius', px: 8 },
    { id: 'plain.height', role: 'height', px: 32 }, { id: 'plain.label-inset', role: 'label-inset', px: 12, border: 1 },
  ] })
  close(R.strata.controls.I, 6); close(R.strata.controls.S, 20)
  assert.equal(R.checks.find((c) => c.name.startsWith('every control size')).ok, true)
})

// ---- lines from lengths measured at several n
import { fitLines, linesReport } from './fit.mjs'

const measured = (preset, ids, ns = [12, 14, 22]) => ns.flatMap((n) => derive({ preset, n }).filter((r) => ids.includes(r.id)).map((r) => ({ id: r.id, role: r.symbol, n, px: r.px })))
const IDS = ['controls.control.s', 'controls.control.i', 'controls.control.h', 'controls.curvature.r_s']

test('fitLines recovers each length\'s line and says that no one unit holds an exact system', () => {
  const F = fitLines(measured(PRESETS.affine, IDS)), L = Object.fromEntries(F.lines.map((l) => [l.id, [l.a, l.b]]))
  assert.deepEqual(L['controls.control.s'], [2, -8])
  assert.deepEqual(L['controls.control.i'], [1, -9])
  assert.deepEqual(L['controls.control.h'], [4, -26])
  assert.deepEqual(L['controls.curvature.r_s'], [1, -9])   // the nested floor: I from n 12
  assert.equal(F.unit.single, false)          // S crosses zero at 4, I at 9, h at 6.5
  assert.equal(F.lines.find((l) => l.id === 'controls.curvature.r_s').zero, 9)
  assert.match(linesReport(F), /No one unit holds these lines/)
})

test('fitLines finds the one unit of a unit system: standard, unsnapped, crosses zero at n = 6', () => {
  const F = fitLines(measured({ ...PRESETS.standard, crisp: false }, IDS.slice(0, 3)))
  assert.equal(F.unit.single, true)
  close(F.unit.zero, 6)
  assert.match(linesReport(F), /One unit holds these lines/)
  // negative control: one length moved by 2px at one n is no longer on its line, and the unit no longer holds
  const bent = measured({ ...PRESETS.standard, crisp: false }, IDS.slice(0, 3)).map((l) => (l.id === 'controls.control.i' && l.n === 22 ? { ...l, px: l.px + 2 } : l))
  const B = fitLines(bent)
  assert.ok(B.lines.find((l) => l.id === 'controls.control.i').residual > 0.1)
  assert.equal(B.unit.single, false)
})

test('fitLines skips a length measured at one n only', () => {
  assert.deepEqual(fitLines([{ id: 'a', n: 14, px: 30 }, { id: 'a', n: 14, px: 30 }]).lines, [])
})

test('fit.mjs refuses a lengths row that still names tier: exit 2, naming stratum', async () => {
  const { spawnSync } = await import('node:child_process'), { mkdtempSync, writeFileSync, rmSync } = await import('node:fs'), { tmpdir } = await import('node:os'), { join } = await import('node:path')
  const dir = mkdtempSync(join(tmpdir(), 'fit-tier-')), cli = new URL('./fit.mjs', import.meta.url).pathname
  const run = (lengths) => { const f = join(dir, 'lengths.json'); writeFileSync(f, JSON.stringify({ source: 'tier', n: 14, lengths })); return spawnSync(process.execPath, [cli, f], { encoding: 'utf8' }) }
  try {
    const rows = standardProject(14).lengths
    const r = run(rows.map((l, i) => (i === 0 ? { ...l, tier: 'collections' } : l)))
    assert.equal(r.status, 2, r.stderr); assert.match(r.stderr, /stratum/); assert.match(r.stderr, /tier/)
    // negative control: the same rows with stratum fit as usual
    const ok = run(rows.map((l, i) => (i === 0 ? { ...l, stratum: 'controls' } : l)))
    assert.equal(ok.status, 0, ok.stderr)
  } finally { rmSync(dir, { recursive: true, force: true }) }
})
