// Generated copy of plugins/dev-tools/skills/chrome-extension/scripts/export-checks.test.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// Offline tests of the crop and clipboard verdicts verify.mjs prints: node --test export-checks.test.mjs
// The pixel views and summaries are synthetic. Nothing here opens a browser, a clipboard or a socket, so a pass says
// nothing about native permissions. The last two tests run verify.mjs's own `run` over a stubbed Playwright, to show
// that it uses these validators for the measured crop, the download and the clipboard.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { TARGET, crop, judge, validateSummary } from './export-checks.mjs'

// The fixture page drawn independently of the module under test: a 120x60 CSS px block at (100, 80), red then blue,
// on gray. A bitmap pixel takes the colour of the CSS point under its centre; dx and dy (CSS px) move the source.
const GRAY = [244, 244, 244], RED = [208, 2, 27], BLUE = [0, 71, 171]
const pageAt = (x, y) => y < 80 || y >= 140 || x < 100 || x >= 220 ? GRAY : x < 160 ? RED : BLUE
const capture = (sx, sy = sx, dx = 0, dy = 0) => ({
  width: Math.round(1000 * sx), height: Math.round(650 * sy),
  at: (x, y) => pageAt((x + 0.5) / sx + dx, (y + 0.5) / sy + dy),
})
// What the extension downloads: a fixed-size cut of the capture, its source moved by ox, oy bitmap px.
const exported = (sx, sy = sx, ox = 0, oy = 0) => {
  const full = capture(sx, sy), left = Math.round(100 * sx) + ox, top = Math.round(80 * sy) + oy
  return { width: Math.round(120 * sx), height: Math.round(60 * sy), at: (x, y) => full.at(left + x, top + y) }
}
const SHIFTS = [[12, 0], [-12, 0], [0, 6], [0, -6], [48, 0]]

test('crop: the fixture target is the one these views draw', () => {
  assert.deepEqual(TARGET, { x: 100, y: 80, width: 120, height: 60, left: RED, right: BLUE })
})

for (const [scale, size] of [[1, '120x60'], [2, '240x120']]) {
  test(`crop: the correct ${size} crop and export pass at ${scale}x`, () => {
    const measured = crop(capture(scale), scale, scale)
    assert.equal(measured.verdict, 'ok')
    assert.ok(measured.rect.endsWith(size), measured.rect)
    assert.equal(judge(exported(scale), scale, scale), 'ok')
  })
  for (const [dx, dy] of SHIFTS) test(`crop: a source moved by ${dx},${dy} CSS px fails at ${scale}x`, () => {
    assert.notEqual(crop(capture(scale, scale, dx, dy), scale, scale).verdict, 'ok', 'measured crop')
    assert.notEqual(judge(exported(scale, scale, dx * scale, dy * scale), scale, scale), 'ok', 'download')
  })
  for (const [ox, oy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) test(`crop: one bitmap pixel of background at an edge (${ox},${oy}) fails at ${scale}x`, () => {
    assert.notEqual(judge(exported(scale, scale, ox, oy), scale, scale), 'ok')
  })
  test(`crop: a wrong size fails at ${scale}x`, () => {
    assert.match(judge({ ...exported(scale), width: 119 * scale }, scale, scale), /^size /)
  })
}

test('crop: the DPR 2 control fails on the 1x bitmap and passes on the 2x bitmap', () => {
  assert.notEqual(crop(capture(1), 2, 2).verdict, 'ok')
  assert.equal(crop(capture(2), 2, 2).verdict, 'ok')
})

test('crop: small colour differences pass and a wrong half fails', () => {
  const tint = (by) => { const e = exported(1); return { ...e, at: (x, y) => e.at(x, y).map((v) => v + (v < 128 ? by : -by)) } }
  assert.equal(judge(tint(16), 1, 1), 'ok')
  assert.notEqual(judge(tint(17), 1, 1), 'ok')
  const e = exported(1)
  assert.notEqual(judge({ ...e, at: (x, y) => e.at(119 - x, y) }, 1, 1), 'ok')
})

test('crop: a fractional scale allows one rounded pixel at an edge, not two', () => {
  for (const scale of [4 / 3, 1.13, 1.77]) {
    assert.equal(crop(capture(scale), scale, scale).verdict, 'ok', `scale ${scale}`)
    for (const [ox, oy] of [[3, 0], [-3, 0], [0, 3], [0, -3]])
      assert.notEqual(judge(exported(scale, scale, ox, oy), scale, scale), 'ok', `scale ${scale}, moved ${ox},${oy}`)
  }
  // Blended pixels on the outer ring, as a rounded edge leaves them, pass only where the scale is fractional.
  const ring = (depth, scale) => { const e = exported(scale); return { ...e, at: (x, y) => Math.min(x, y, e.width - 1 - x, e.height - 1 - y) < depth ? GRAY : e.at(x, y) } }
  assert.equal(judge(ring(1, 4 / 3), 4 / 3, 4 / 3), 'ok')
  assert.notEqual(judge(ring(2, 4 / 3), 4 / 3, 4 / 3), 'ok')
  assert.notEqual(judge(ring(1, 1), 1, 1), 'ok')
})

// ---- clipboard summary -------------------------------------------------------------------------------------------
const CSS = { width: 1000, height: 650 }
const SIZES = [['1x', { width: 1000, height: 650 }, 1, 1], ['2x', { width: 2000, height: 1300 }, 2, 2], ['unequal axes', { width: 2000, height: 650 }, 2, 1]]
const summary = (bitmap, x, y) => ({ kind: 'synthetic-crop', bitmap: { ...bitmap }, scale: { x, y } })
const verdict = (value, bitmap, status = 'copied') => validateSummary({ status, text: typeof value === 'string' ? value : JSON.stringify(value), bitmap, css: CSS })

for (const [name, bitmap, x, y] of SIZES) {
  test(`summary: the valid ${name} summary passes`, () => assert.equal(verdict(summary(bitmap, x, y), bitmap), 'ok'))
  for (const [group, field] of [['bitmap', 'width'], ['bitmap', 'height'], ['scale', 'x'], ['scale', 'y']]) {
    const real = summary(bitmap, x, y)[group][field]
    for (const [what, value] of [['missing', undefined], ['null', null], ['a string', String(real)], ['wrong', group === 'bitmap' ? 1 : 42], ['slightly off', real + (group === 'bitmap' ? 0.5 : 0.01)]])
      test(`summary: ${group}.${field} ${what} fails (${name})`, () => {
        const s = summary(bitmap, x, y)
        s[group][field] = value
        assert.notEqual(verdict(s, bitmap), 'ok')
      })
  }
}

test('summary: height 1 with both scales 42 fails', () => {
  for (const [, bitmap] of SIZES) assert.notEqual(verdict(summary({ ...bitmap, height: 1 }, 42, 42), bitmap), 'ok')
})
test('summary: swapped axes fail', () => {
  const bitmap = { width: 2000, height: 650 }
  assert.notEqual(verdict(summary(bitmap, 1, 2), bitmap), 'ok')
  assert.notEqual(verdict(summary({ width: 650, height: 2000 }, 2, 1), bitmap), 'ok')
})
test('summary: each scale is held to 1e-6 on both sides', () => {
  const bitmap = { width: 2000, height: 650 }
  for (const sign of [1, -1]) {
    assert.equal(verdict(summary(bitmap, 2 + sign * 9e-7, 1), bitmap), 'ok')
    assert.equal(verdict(summary(bitmap, 2, 1 + sign * 9e-7), bitmap), 'ok')
    assert.notEqual(verdict(summary(bitmap, 2 + sign * 1.1e-6, 1), bitmap), 'ok')
    assert.notEqual(verdict(summary(bitmap, 2, 1 + sign * 1.1e-6), bitmap), 'ok')
  }
})
test('summary: a wrong kind, a wrong status and unusable JSON fail', () => {
  const bitmap = { width: 1000, height: 650 }, good = summary(bitmap, 1, 1)
  assert.notEqual(verdict({ ...good, kind: 'other' }, bitmap), 'ok')
  assert.notEqual(verdict({ ...good, kind: undefined }, bitmap), 'ok')
  for (const status of ['ready', 'copy blocked: NotAllowedError', '']) assert.notEqual(verdict(good, bitmap, status), 'ok')
  for (const text of ['', '{', 'null', '42', '[]', '{"kind":"synthetic-crop"}', '{"kind":"synthetic-crop","bitmap":null,"scale":null}'])
    assert.notEqual(verdict(text, bitmap), 'ok', text)
})

// ---- the wiring in verify.mjs ------------------------------------------------------------------------------------
// Takes the text of `run` and its CDP helpers out of verify.mjs and runs it with every outside name stubbed.
async function runVerify({ scale = 1, download = exported(scale), copiedText, afterDenial } = {}) {
  const source = readFileSync(new URL('./verify.mjs', import.meta.url), 'utf8')
  const start = source.indexOf('// ---- CDP helpers'), end = source.indexOf('const cleanup = new Set()')
  assert.ok(start > 0 && end > start, 'verify.mjs still has the section run lives in')
  const full = capture(scale), good = JSON.stringify(summary({ width: full.width, height: full.height }, scale, scale))
  let status = 'ready', clipboard = '', denied = false
  const press = (copy) => {
    if (!copy) status = `exported ${full.width}x${full.height}`
    else if (denied) { status = 'copy blocked: NotAllowedError'; clipboard = afterDenial ?? clipboard }
    else { status = 'copied'; clipboard = copiedText ?? good }
  }
  const node = (id, nodeId) => ({ localName: 'button', attributes: ['id', id], nodeId, children: id === 'status' ? [{ nodeValue: status }] : [] })
  const cdp = { send: async (method, { nodeId } = {}) => method === 'DOM.getBoxModel' ? { model: { content: [nodeId, 0, 0, 0, nodeId, 0] } }
    : { root: { children: [{ localName: 'synthetic-crop-panel', shadowRoots: [{ shadowRootType: 'closed', children: [node('export', 1), node('copy', 2), node('status', 3)] }] }] } } }
  const page = {
    url: () => 'http://fixture/', goto: async () => {}, bringToFront: async () => {}, locator: () => ({ count: async () => 0 }),
    waitForEvent: async () => ({ saveAs: async () => {} }), mouse: { click: async (x) => press(x === 2) }, keyboard: { press: async (key) => { if (key === 'Enter') press(true) } },
    evaluate: async (fn, arg) => {
      const text = String(fn)
      if (text.includes('writeText')) { clipboard = arg; return }
      if (text.includes('readText')) return clipboard
      return text.includes('devicePixelRatio') ? { ...CSS, dpr: 2 } : true
    },
  }
  const browser = { send: async (method) => { if (method === 'Browser.setPermission') denied = true; return { targetInfos: [{ url: page.url(), targetId: 't' }] } } }
  const ctx = {
    browser: () => ({ version: () => 'stub', newBrowserCDPSession: async () => browser }), newCDPSession: async () => cdp, grantPermissions: async () => {}, close: async () => {},
    serviceWorkers: () => [{ url: () => 'chrome-extension://stub/sw.js', evaluate: async (fn) => String(fn).includes('hasListeners') ? true : Buffer.from('full').toString('base64') }],
    pages: () => [{ goto: async () => {}, evaluate: async () => false }], newPage: async () => page,
  }
  const outside = {
    pw: { chromium: { launchPersistentContext: async () => ctx } }, decodePng: (buf) => String(buf) === 'full' ? full : download,
    readFileSync: () => 'download', mkdtempSync: (prefix) => prefix, rmSync: () => {}, existsSync: () => false, os: { tmpdir: () => '/stub' }, path,
    process: { env: {} }, console: { log: () => {} }, cleanup: new Set(), extension: '/stub/build', injectFailure: false, TARGET, crop, judge, validateSummary,
  }
  return new Function(...Object.keys(outside), `${source.slice(start, end)}\nreturn run({ name: 'stub', args: [] }, 'http://fixture')`)(...Object.values(outside))
}

test('crop: verify.mjs accepts a correct run and rejects a displaced download', async () => {
  for (const scale of [1, 2]) {
    const good = await runVerify({ scale })
    assert.equal(good.measuredOk, true)
    assert.equal(good.dprWrong, scale === 1, 'the DPR 2 control is wrong only on the 1x bitmap')
    const moved = await runVerify({ scale, download: exported(scale, scale, 12 * scale, 0) })
    assert.equal(moved.measuredOk, false)
    assert.ok(moved.rec.measuredCrop.endsWith(': ok'), 'only the download is displaced')
  }
})
test('summary: verify.mjs checks the clipboard text and keeps the three permission results apart', async () => {
  const good = (await runVerify()).rec
  assert.match(good.clipboardPregranted, /^ok/)
  assert.match(good.clipboardDenied, /^ok/)
  assert.match(good.nativePrompt, /^unverified/)
  const wrong = (await runVerify({ copiedText: JSON.stringify(summary({ width: 1000, height: 1 }, 42, 42)) })).rec
  assert.match(wrong.clipboardPregranted, /^FAIL/)
  assert.match(wrong.clipboardDenied, /^ok/)
  assert.match(wrong.nativePrompt, /^unverified/)
  const overwritten = (await runVerify({ afterDenial: 'changed' })).rec
  assert.match(overwritten.clipboardPregranted, /^ok/)
  assert.match(overwritten.clipboardDenied, /^FAIL/)
  assert.match(overwritten.nativePrompt, /^unverified/)
})
