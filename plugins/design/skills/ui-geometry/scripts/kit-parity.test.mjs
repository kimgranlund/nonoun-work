// The affine preset against the kit it is fitted to: references/affine-kit.json, written by scripts/kit-fixture.mjs from
// a published @affine-ui/tokens. Placement in scripts/kit-map.mjs; the gaps it lists are expected to fail, and one that
// passes fails the test until it is taken off the list, so the list only shrinks (it is empty at 0.45.0).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { PRESETS, derive, emit, affineTheme } from './derive.mjs'
import { MAP, INPUTS, INTERNAL, GAPS } from './kit-map.mjs'

const KIT = JSON.parse(readFileSync(new URL('../references/affine-kit.json', import.meta.url), 'utf8'))
const TOL = 1e-4 // the fixture keeps six decimals of the browser's value

/**
 * Every mapped token compared at each base and tier: { fail: [token], fixed: [token], notes: [text] }. A preset with
 * space tiers is read in each (derive({ n: base, space })); one without is read at the tier's own text size F, unscaled.
 */
export function parity(kit, preset, { gaps = GAPS, map = MAP } = {}) {
  const cache = new Map(), at = (base, tier, F) => { const key = `${tier}:${base}`; if (!cache.has(key)) cache.set(key, new Map(derive(preset.spaceTiers ? { preset, n: base, space: tier } : { preset, n: F }).map((r) => [r.id, r.px]))); return cache.get(key) }
  const fail = new Set(), notes = []
  for (const [token, id] of Object.entries(map)) {
    if (!kit.tokens[token]) { fail.add(token); notes.push(`${token}: not in the fixture`); continue }
    for (const tier of kit.tiers) {
      kit.bases.forEach((base, i) => {
        const F = kit.F[tier][i], want = kit.tokens[token][tier][i], got = id === null ? undefined : at(base, tier, F).get(id)
        if (got === undefined || !(Math.abs(got - want) <= TOL)) {
          if (!fail.has(token)) notes.push(`${token} (${id ?? 'no row'}) ${tier} at F ${F}: kit ${want}, preset ${got ?? 'none'}`)
          fail.add(token)
        }
      })
    }
  }
  const expected = new Set(Object.keys(gaps))
  return { fail: [...fail].filter((t) => !expected.has(t)), fixed: [...expected].filter((t) => !fail.has(t)), notes }
}

/** Fixture tokens in none of MAP, INPUTS and INTERNAL, and tokens placed twice. */
export function coverage(kit) {
  const placed = [MAP, INPUTS, INTERNAL].flatMap((o) => Object.keys(o))
  return { unplaced: Object.keys(kit.tokens).filter((t) => !placed.includes(t)), twice: placed.filter((t, i) => placed.indexOf(t) !== i) }
}

test('kit parity: every mapped token equals its affine row at 10 to 22px in the three tiers, but the listed gaps', () => {
  assert.equal(KIT.package, '@affine-ui/tokens')
  const r = parity(KIT, PRESETS.affine)
  assert.deepEqual(r.fail, [], `off the kit:\n${r.notes.filter((n) => r.fail.some((t) => n.startsWith(t))).join('\n')}`)
  assert.deepEqual(r.fixed, [], 'these gaps now match the kit: take them off GAPS in kit-map.mjs')
  // negative control: a slot offset of −6 moves S, H and what reads them off the kit
  const bad = parity(KIT, { ...PRESETS.affine, slot: { a: 2, b: -6 } })
  assert.ok(bad.fail.includes('--control-slot') && bad.fail.includes('--control-height'), bad.fail.join(', '))
  // negative control: a gap that matches is reported, so the list cannot hold a fixed gap
  assert.deepEqual(parity(KIT, PRESETS.affine, { gaps: { ...GAPS, '--control-slot': 'none' } }).fixed, ['--control-slot'])
  // negative control: without its space tiers the preset is off the kit wherever a tier multiplies
  const flat = parity(KIT, { ...PRESETS.affine, spaceTiers: undefined })
  // (surface and dialog padding are absent: their inner factor max(1, factor / 2) is 1 in every shipped tier)
  for (const t of ['--page-margin', '--levels-section-gap', '--type-display']) assert.ok(flat.fail.includes(t), t)
  // negative control: the floors that act at small text are what hold the thumb and the compact margin to the kit
  const A = PRESETS.affine
  const unfloored = parity(KIT, { ...A, tracks: { ...A.tracks, thumbFloor: 0 }, grid: { ...A.grid, compactFloor: 0 } })
  for (const t of ['--small-range-thumb-width', '--page-margin-compact']) assert.ok(unfloored.fail.includes(t), t)
  // negative control: an end share of 0.5 moves the end cell off the kit's default of one h
  assert.ok(parity(KIT, { ...A, ends: { ...A.ends, cell: 0.5 } }).fail.includes('--control-end-cell'))
})

/** Each theme preset and the package's build of that theme (scripts/kit-fixture.mjs --theme <id>). */
export const THEMES = { 'affine-square-dense': 'square-dense', 'affine-editorial': 'editorial' }
const themeKit = (id) => JSON.parse(readFileSync(new URL(`../references/affine-kit.${id}.json`, import.meta.url), 'utf8'))

test('theme parity: each affine theme preset equals the package\'s build of that theme, every mapped token, at 10 to 22px in the three tiers', () => {
  for (const [preset, id] of Object.entries(THEMES)) {
    const K = themeKit(id)
    assert.equal(K.theme, id); assert.equal(K.version, KIT.version, `${id} is read from the same package as the base fixture`)
    const r = parity(K, PRESETS[preset], { gaps: {} })
    assert.deepEqual(r.fail, [], `${preset}:\n${r.notes.join('\n')}`)
    // negative control: the theme's kit is off the plain affine preset
    assert.ok(parity(K, PRESETS.affine, { gaps: {} }).fail.length > 10, `${id} moves lengths`)
  }
  // the builder with no input is the affine preset, token for token
  assert.deepEqual(parity(KIT, affineTheme('affine', {}), { gaps: {} }).fail, [])
  // negative control: without the border floor on M, square-dense is off the kit at 10 and 11px, where F − 11 is under 1
  const sq = PRESETS['affine-square-dense'], unfloored = { ...sq, inset: Object.fromEntries(Object.entries(sq.inset).map(([k, v]) => [k, { a: v.a, b: v.b }])) }
  assert.ok(parity(themeKit('square-dense'), unfloored, { gaps: {} }).fail.includes('--control-margin'))
  // negative control: a section gap read from S, not the card depth, is off editorial's (1.5S)
  const ed = PRESETS['affine-editorial']
  assert.ok(parity(themeKit('editorial'), { ...ed, dials: { ...ed.dials, cardDepth: { a: 2, b: -8 } } }, { gaps: {} }).fail.includes('--levels-section-gap'))
  // an unknown input is refused, so a typo never falls back to the default
  assert.throws(() => affineTheme('x', { pageFactr: 2 }), /unknown theme input/)
})

test('kit coverage: every length token of the fixture is mapped, an input or an intermediate, once', () => {
  const c = coverage(KIT)
  assert.deepEqual(c.unplaced, [], 'place each in kit-map.mjs')
  assert.deepEqual(c.twice, [])
  // negative control: a token the kit adds is unplaced
  assert.deepEqual(coverage({ ...KIT, tokens: { ...KIT.tokens, '--control-new': {} } }).unplaced, ['--control-new'])
})

/** The groups --emit leaves out, each with its reason; every other row of derive() must be emitted. */
export const EMIT_EXCLUDED = {
  text: 'font metrics in em of a typeface, not lengths of the layout',
  'icon stroke': 'an icon stroke is the icon set\'s, drawn at its own scale',
  measure: 'a measure in characters; the emitted length is layout.width.measure',
  media: 'aspect heights at a sample width and avatar sizes are content, not the system',
  target: 'hit targets are floors in px the geometry is checked against (axiom 7), not lengths it sets',
}

/** Single rows left out for their own reason. */
export const EMIT_EXCLUDED_ROWS = { 'layout.grid.columns': 'a count of columns, not a length' }

export function emitGaps(preset, n = 14, emitted = emit({ preset, n })) {
  const out = new Set(emitted.map((e) => e.id))
  return derive({ preset, n }).filter((r) => !out.has(r.id) && !EMIT_EXCLUDED[r.group] && !EMIT_EXCLUDED_ROWS[r.id] && !Number.isNaN(r.px)).map((r) => r.id)
}

test('emit coverage: every affine row is emitted unless its group is excluded with a reason', () => {
  // Affine only: under the unit presets a snapped row with no exact CSS form is still left out (53 rows of standard, 21
  // of ladder at n 14), which this overhaul does not change.
  assert.deepEqual(emitGaps(PRESETS.affine), [])
  // negative control: an emit that drops the floored thirds (range-track sm) is caught
  const E = emit({ preset: PRESETS.affine })
  assert.deepEqual(emitGaps(PRESETS.affine, 14, E.filter((e) => e.id !== 'controls.mark.range-track.sm')), ['controls.mark.range-track.sm'])
  // a third is written as its ratio, never truncated digits
  const t = E.find((e) => e.id === 'controls.mark.range-track.sm')
  assert.match(t.css, /\(1 \/ 3\) \* 1em/); assert.doesNotMatch(t.css + t.fallback, /3333/)
})

import { LINKED } from './kit-map.mjs'
import { compare, samples } from './linked-kit-parity.mjs'
const readReport = name => JSON.parse(readFileSync(new URL('../references/' + name + '.json', import.meta.url)))
const candidate = readReport('linked-candidates')
const released = readReport('published-defaults')

for (const [kit, map] of Object.entries(LINKED)) {
  test(kit + ' maps every shared role and measures button and field boxes across tiers', () => {
    assert.equal(samples.length, 19)
    assert.deepEqual(Object.keys(map).sort(), Object.keys(samples[0].expectedPx).sort())
    assert.deepEqual(compare(candidate[kit].rows), { missing: [], known: [], fixed: [], unexpected: [] })
    for (const report of [candidate, released]) {
      assert.equal(report[kit].packages.length, kit === 'affine' ? 2 : 1)
      for (const p of report[kit].packages) {
        assert.match(p.sha256, /^[0-9a-f]{64}$/)
        if (report === candidate) assert.match(p.sourceCommit, /^[0-9a-f]{40}$/)
        else assert.equal(p.sourceCommit, undefined)
        assert.ok(p.name && p.version)
        assert.equal(p.source, report === released ? 'npm ' + p.name + '@' + p.version : 'local candidate build')
      }
    }
    // Only compare the release to its own default, never to an unshipped profile.
    assert.equal(released[kit].rows.standard.buttonHeight, kit === 'affine' ? 38 : 32)
    assert.equal(released[kit].rows['standard-14'].buttonHeight, kit === 'affine' ? 30 : 28)
  })
  test(kit + ' separates missing lengths, known deviations and fixes from a doubled gap', () => {
    const rows = structuredClone(candidate[kit].rows)
    rows.standard.buttonGap *= 2
    delete rows.small.textStep
    rows.large.fieldHeight++
    const c = compare(rows, { 'large.fieldHeight': 'fixture fault', 'large.textStep': 'fixed' })
    assert.deepEqual(c.missing, ['small.textStep'])
    assert.deepEqual(c.fixed, ['large.textStep'])
    assert.equal(c.known[0].key, 'large.fieldHeight')
    assert.deepEqual(c.unexpected.map(d => d.key), ['standard.buttonGap'])
  })
}
