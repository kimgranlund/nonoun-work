// The worked example of references/instrument-panels.md, and every rule of panel-layout.mjs on a broken copy of it.
// Each case changes the shipped page in memory and names every fault that must follow.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { check, EXAMPLE } from './panel-layout.mjs'

const PAGE = readFileSync(EXAMPLE, 'utf8')
const SCRIPT = fileURLToPath(new URL('./panel-layout.mjs', import.meta.url))

/** The page with one tag or passage changed; `find` must be there exactly once. */
function broken(find, put, page = PAGE) {
  assert.equal(page.split(find).length, 2, `"${find}" stands once in the page`)
  return page.replace(find, () => put)
}
/** The page with `find` changed inside the one tag that holds `mark`. */
function tag(mark, find, put, page = PAGE) {
  const hits = page.match(/<[^>]+>/g).filter((t) => t.includes(mark))
  assert.equal(hits.length, 1, `one tag holds ${mark}`)
  return broken(hits[0], broken(find, put, hits[0]), page)
}
const faults = (html, want) => assert.deepEqual(check(html), want)

test('panel layouts: the shipped page has no fault and loads nothing', () => {
  faults(PAGE, [])
  const loads = (html) => /<(script|link|img|image|use|iframe|object|embed)\b|\b(src|srcset|href)=|url\(|@import|https?:/i.test(html)
  assert.equal(loads(PAGE), false)
  assert.equal(loads(broken('</main>', '<img src="a.png"></main>')), true, 'negative control')
})

test('panel layouts: a moved gap or column keeps the sum but breaks both joins', () => {
  faults(broken('x1="190" y1="160" x2="200"', 'x1="240" y1="160" x2="250"'), [
    'ledger: columns measure 3 starts at 240px, expected 190px', 'ledger: columns measure 4 starts at 200px, expected 250px'])
  let page = broken('x1="120" y1="160" x2="190"', 'x1="125" y1="160" x2="195"')
  for (const id of ['ledger-name-a', 'ledger-name-b']) page = tag(`id="${id}"`, 'x="120"', 'x="125"', page)
  faults(page, ['ledger: columns measure 2 starts at 125px, expected 120px', 'ledger: columns measure 3 starts at 190px, expected 195px'])
})

test('panel layouts: a vertical chain begins and ends on the edge', () => {
  faults(broken('data-chain="hand" x1="96" y1="50" x2="96" y2="55"', 'data-chain="hand" x1="50" y1="96" x2="55" y2="96"'),
    ['strips: hand measure 3 changes axis'])
  faults(broken('data-chain="hand" x1="96" y1="20" x2="96" y2="30"', 'data-chain="hand" x1="96" y1="21" x2="96" y2="31"'), [
    'strips: hand measure 1 starts at 21px, expected 20px', 'strips: hand measure 2 starts at 30px, expected 31px'])
  faults(broken('data-chain="hand" x1="96" y1="270" x2="96" y2="280"', 'data-chain="hand" x1="96" y1="269" x2="96" y2="279"'), [
    'strips: hand measure 9 starts at 269px, expected 270px', 'strips: hand ends at 279px, expected 280px'])
})

test('panel layouts: both directions of zero mark use the table', () => {
  faults(broken('M515 62v16', 'M515 62v15'), ['ledger: zero mark is 15px, expected 16px for p3'])
  faults(broken('M387 155h16', 'M387 155h18'), ['strips: zero mark is 18px, expected 16px for p3'])
  assert.match(PAGE, /<tr data-len="p3">.*class="kind">proposed<.*class="from">[^<]+</)
  assert.equal(check(broken('data-len="p3"><td>p3', 'data-len="unused"><td>p3')).length, 4)
})

test('panel layouts: one wrong width is a fault in either layout', () => {
  faults(tag('id="ledger-edge"', 'width="650"', 'width="660"'), [
    'ledger: "650 c3" does not end at the x ends of ledger-edge',
    'ledger: columns adds up to 650px, the outer edge is 660px', 'ledger: columns ends at 760px, expected 770px', 'ledger: width adds up to 650px, the outer edge is 660px', 'ledger: width ends at 760px, expected 770px'])
  faults(tag('id="strips-edge"', 'height="260"', 'height="250"'), [
    'strips: "260 c6" does not end at the y ends of strips-edge',
    'strips: hand adds up to 260px, the outer edge is 250px', 'strips: hand ends at 280px, expected 270px', 'strips: eye adds up to 260px, the outer edge is 250px', 'strips: eye ends at 280px, expected 270px', 'strips: height adds up to 260px, the outer edge is 250px', 'strips: height ends at 280px, expected 270px'])
  faults(tag('id="ledger-level-a"', 'width="150"', 'width="140"'), ['ledger: "150 p2" does not end at the x ends of ledger-level-a'])
  faults(tag('id="strips-level-a"', 'x="200"', 'x="195" data-was="200"').replace('width="70" height="190"', 'width="75" height="190"'), ['strips: "70 p1" does not end at the x ends of strips-level-a'])
})

test('panel layouts: a measure says the length it is drawn at and the length in the table', () => {
  faults(broken('>190 c2<', '>191 c2<'), [
    'strips: "191 c2" is drawn 190px long', 'strips: "191 c2", but the table has 190px for c2', 'strips: eye adds up to 261px, the outer edge is 260px'])
  faults(broken('>190 c2<', '>190 p2<'), ['strips: "190 p2", but the table has 150px for p2'])
  faults(broken('>190 c2<', '>190 c99<'), ['strips: "190 c99", but the table has undefinedpx for c99'])
})

test('panel layouts: every part is measured along both axes', () => {
  faults(tag('data-of="ledger-edge" x1="832"', ' data-of="ledger-edge"', ''), ['ledger: ledger-edge has no measure along y'])
  faults(tag('data-of="ledger-name-a ledger-name-b"', 'ledger-name-a ', ''), ['ledger: ledger-name-a has no measure along x'])
  faults(tag('data-of="strips-level-a strips-level-b"', 'strips-level-a ', ''), ['strips: strips-level-a has no measure along y'])
  faults(tag('data-of="ledger-name-a ledger-name-b"', 'ledger-name-a ', 'ledger-name-c ledger-name-a '), ['ledger: "70 p1" does not end at the x ends of ledger-name-c'])
})

test('panel layouts: touch areas that overlap are a fault in either layout', () => {
  faults(tag('class="touch" data-fn="mute-b" x="680"', 'y="93" width="70" height="44"', 'y="91" width="70" height="46"'), ['ledger: touch areas of mute-a and mute-b overlap'])
  faults(tag('class="touch" data-fn="mute-a" x="120"', 'y="233" width="70" height="44"', 'y="225" width="70" height="52"'), ['strips: touch areas of gain-a and mute-a overlap'])
  faults(tag('class="touch" data-fn="mute-a" x="120"', 'y="233" width="70" height="44"', 'y="230" width="70" height="47"'), [])
  // Rounding noise under a hundredth of a px is neither an overlap nor a control that sticks out. A mark needs no class.
  faults(broken('</svg>\n</div>\n\n<h2>Lengths', '<rect x="0" y="0" width="4" height="4"/></svg>\n</div>\n\n<h2>Lengths'), [])
  faults(tag('class="touch" data-fn="gain-a" x="120"', 'height="150"', 'height="153.005"'), [])
  faults(tag('class="touch" data-fn="mute-a" x="120"', 'x="120" y="233" width="70"', 'x="120.005" y="233" width="69.99"'), [])
})

test('panel layouts: every control stands in a touch area of its own, no smaller than T_hit', () => {
  faults(tag('class="touch" data-fn="mute-a" x="120"', 'class="touch"', 'class="touch-mark"'), ['strips: strips-mute-a has no touch area around it'])
  faults(tag('class="touch" data-fn="mute-a" x="120"', 'mute-a', 'level-a'), ['strips: strips-mute-a has no touch area around it'])
  faults(tag('class="touch" data-fn="mute-a" x="120"', 'width="70"', 'width="60"'), ['strips: strips-mute-a has no touch area around it'])
  faults(tag('class="touch" data-fn="mute-a" x="120"', 'y="233"', 'y="242"'), ['strips: strips-mute-a has no touch area around it'])
  faults(tag('class="touch" data-fn="mute-a" x="120"', 'height="44"', 'height="43"'), ['strips: touch area of mute-a is 70 by 43px, under T_hit 44px'])
  faults(broken('</svg>\n</div>\n\n<h2>Lengths', '<rect class="touch" data-fn="extra" x="0" y="0" width="43" height="44"/></svg>\n</div>\n\n<h2>Lengths'), ['strips: touch area of extra is 43 by 44px, under T_hit 44px'])
})

test('panel layouts: both layouts show the listed functions once each, with the listed values', () => {
  const all = 'gain-a: +3.0 dB, gain-b: −6.5 dB, level-a: −18.2 dB, level-b: −24.7 dB, mute-a: Mute off, mute-b: Mute on'
  const value = PAGE.match(/<text class="value" data-fn="gain-a"[^>]*>\+3\.0 dB<\/text>/)[0]
  faults(broken(value, value.replace('+3.0', '+4.0')), [`ledger: shows ${all.replace('+3.0', '+4.0')}; the list of functions has ${all}`])
  faults(broken(value, ''), [`ledger: shows ${all.replace('gain-a: +3.0 dB, ', '')}; the list of functions has ${all}`])
  faults(broken(value, value + value), [`ledger: shows gain-a: +3.0 dB, ${all}; the list of functions has ${all}`])
})

test('panel layouts: a page holds two layouts, each with an outer edge', () => {
  faults(PAGE.replace(/<svg class="layout" id="strips".*?<\/svg>/s, ''), ['1 layouts: a comparison needs two'])
  faults(tag('id="strips-edge"', 'class="edge"', 'class="face"'), ['strips: no outer edge'])
})

test('panel layouts: a source length is the calculator\'s, a computed one is its sum', () => {
  faults(broken('controls.target.t_hit-touch', 'controls.target.t_hit-pointer'), ['length s6: 44px, but source "controls.target.t_hit-pointer" gives 24'])
  faults(broken('containers.gap.between-form-fields', 'containers.gap.nothing'), ['length s5: 15px, but source "containers.gap.nothing" gives undefined'])
  faults(broken('>c3 + 2 × s7<', '>c3 + 3 × s7<'), ['length c7: 690px, but computed "c3 + 3 × s7" gives 710'])
  faults(broken('>c3 + 2 × s7<', '>c3 + 2 × s99<'), ['length c7: 690px, but computed "c3 + 2 × s99" gives NaN'])
  faults(broken('>c3 + 2 × s7<', '>c3 and a margin<'), ['length c7: 690px, but computed "c3 and a margin" gives NaN'])
  faults(broken('<td class="kind">computed</td><td class="from">p2 + s4 + s3</td>', '<td class="kind">guessed</td><td class="from">p2 + s4 + s3</td>'), ['length c2: 190px, but guessed "p2 + s4 + s3" gives NaN'])
  faults(broken('<td class="kind">computed</td><td class="from">p2 + s4 + s3</td>', '<td class="from">p2 + s4 + s3</td>'), ['length c2: 190px, but undefined "p2 + s4 + s3" gives NaN'])
})

test('panel layouts: the page\'s own preset, size and density are the ones read', () => {
  const h = (html) => check(html).find((f) => f.startsWith('length s3'))
  assert.equal(h(broken('data-preset="affine"', 'data-preset="standard"')), 'length s3: 30px, but source "controls.control.h" gives 32')
  assert.equal(h(broken('data-n="14"', 'data-n="16"')), 'length s3: 30px, but source "controls.control.h" gives 38')
  assert.equal(h(broken('data-preset="affine" data-n="14" data-density="default"', 'data-preset="standard" data-n="14" data-density="compact"')), 'length s3: 30px, but source "controls.control.h" gives 28')
  faults(broken('data-preset="affine"', 'data-preset="afine"'), ['data-preset "afine" is no preset of derive.mjs'])
  faults(broken('<html lang="en" data-preset="affine" data-n="14" data-density="default">', ''), ['data-preset "undefined" is no preset of derive.mjs'])
})

test('panel layouts: the command exits 0 on the example and 1 on the page it is given', () => {
  const run = (...args) => spawnSync(process.execPath, [SCRIPT, ...args], { encoding: 'utf8' })
  const good = run()
  assert.deepEqual([good.status, good.stdout], [0, `ok: ${EXAMPLE}\n`])
  const dir = mkdtempSync(join(tmpdir(), 'panel-layout-'))
  try {
    const file = join(dir, 'page.html')
    writeFileSync(file, broken('>c3 + 2 × s7<', '>c3 + 3 × s7<'))
    const bad = run(file)
    assert.deepEqual([bad.status, bad.stdout], [1, `FAIL length c7: 690px, but computed "c3 + 3 × s7" gives 710\n1 faults in ${file}\n`])
  } finally { rmSync(dir, { recursive: true, force: true }) }
})
