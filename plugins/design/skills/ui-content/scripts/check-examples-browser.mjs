#!/usr/bin/env node
import './node-version.mjs';
// The worked examples of references/values.md in a real page, with scripts/values.mjs loaded as it is:
//
//   node scripts/check-examples-browser.mjs [draft|dimensions] [<project-with-playwright>]
//
// draft: a text field with a decimal input mode, filled by keys, by one text insertion and by a paste, committed with
// Enter or by leaving the field. dimensions: one readout over layout, image and crop, compared with the PNG each output
// encodes. No argument runs both. Playwright and its Chromium come from the project, or from the current folder and
// NODE_PATH; without them this exits 2. Pages are set content in a headless context of their own: no network, no
// server, and headless Chromium keeps its own clipboard. Each control swaps in one wrong implementation and names the
// faults it must raise; it fails when they do not appear.
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import path from 'node:path'

const args = process.argv.slice(2), only = ['draft', 'dimensions'].includes(args[0]) ? args.shift() : ''
if (args.length > 1 || args[0]?.startsWith('-')) { console.log('usage: node scripts/check-examples-browser.mjs [draft|dimensions] [<project-with-playwright>]'); process.exit(2) }
const source = readFileSync(new URL('./values.mjs', import.meta.url), 'utf8')
const page = (body, script, swaps) => `<!doctype html><html lang="en-US"><meta charset="utf-8">${body}<script type="module">${source}
const use = { formatSigned, parseDraft, commitDraft, serialize, formatDimensions }
Object.assign(use, (${swaps ?? '() => ({})'})({ ...use }))
${script}
window.ready = true</script></html>`

// ---- draft

const draftPage = ({ swaps, numberField } = {}) => page(`
<label for="gain">Gain</label> <input id="gain" ${numberField ? 'type="number" step="0.1" min="-12" max="12"' : 'type="text" inputmode="decimal"'} aria-describedby="why"> <span>dB</span>
<p id="why"></p><data id="shown" value=""></data><textarea id="from" aria-label="Copy from"></textarea><button>Next</button>`, `
const field = document.getElementById('gain'), shown = document.getElementById('shown'), why = document.getElementById('why')
let value = 2.5
const print = () => { shown.value = use.serialize(value); shown.textContent = use.formatSigned(value, 'en-US', { minimumFractionDigits: 1 }) + '\\u00A0dB' }
const commit = () => {
  // The number field as it is often read: the number it hands over after its own parsing.
  const read = ${numberField ? `Number.isNaN(field.valueAsNumber) ? { value, reason: 'not a number' } : { value: field.valueAsNumber, reason: '' }` : 'use.commitDraft(value, field.value, use.parseDraft)'}
  value = read.value; why.textContent = read.reason
  field.setAttribute('aria-invalid', String(Boolean(read.reason)))
  print()
}
field.addEventListener('keydown', (e) => { if (e.key === 'Enter') commit() })
field.addEventListener('blur', commit)
window.state = () => ({ value, type: typeof value, json: JSON.stringify(value), data: shown.value, text: shown.textContent, draft: field.value, invalid: field.getAttribute('aria-invalid') === 'true', why: why.textContent })
print()`, swaps)

const VALID = [['\u22126.0', -6, '\u22126.0'], ['-6.0', -6, '\u22126.0'], ['0', 0, '0.0'], ['+6', 6, '+6.0'], ['0.5', 0.5, '+0.5']]
const INVALID = ['', '\u2212', '-', '+', '6abc', '0.15', '13']
const WAYS = {
  typed: (p, text) => p.keyboard.type(text),
  inserted: (p, text) => p.keyboard.insertText(text),
  pasted: async (p, text) => {
    await p.fill('#from', text); await p.focus('#from')
    await p.keyboard.press('ControlOrMeta+a'); await p.keyboard.press('ControlOrMeta+c')
    await p.focus('#gain'); await p.keyboard.press('ControlOrMeta+v')
  },
}
async function draft(ctx, variant = {}) {
  const f = [], p = await ctx.newPage()
  for (const [way, enter] of Object.entries(WAYS)) for (const [text, want, print] of [...VALID, ...INVALID.map((t) => [t, null])]) {
    if (!text && way !== 'typed') continue
    for (const leave of ['Enter', 'Tab']) {
      const name = `${JSON.stringify(text)} ${way}, ${leave}`
      await p.setContent(draftPage(variant)); await p.waitForFunction(() => window.ready)
      if (way !== 'pasted') await p.focus('#gain') // a paste copies elsewhere first; leaving the field would commit
      if (text) await enter(p, text)
      const held = await p.evaluate(() => window.state())
      if (held.value !== 2.5) f.push(`${name}: committed before ${leave}`)
      if (!variant.numberField && held.draft !== text) f.push(`${name}: the draft became ${JSON.stringify(held.draft)}`)
      await p.keyboard.press(leave)
      const s = await p.evaluate(() => window.state()), value = want ?? 2.5
      if (s.value !== value || s.type !== 'number') { f.push(`${name}: holds ${s.value}, not ${value}`); continue }
      if (s.data !== String(value) || s.json !== String(value)) f.push(`${name}: serialized as ${s.data} and ${s.json}`)
      if (want !== null && s.text !== `${print}\u00A0dB`) f.push(`${name}: shown as ${JSON.stringify(s.text)}`)
      if (want === null && (!s.invalid || !s.why)) f.push(`${name}: not marked invalid with a reason`)
      if (want === null && !variant.numberField && s.draft !== text) f.push(`${name}: the invalid draft was replaced`)
      if (want !== null && s.invalid) f.push(`${name}: marked invalid`)
    }
  }
  await p.close()
  return f
}

// ---- dimensions

const W = 640, H = 360, HALF = 0.5
const dimensionsPage = ({ swaps } = {}) => page(`
<style>#selection { inline-size: 320px; block-size: 180px } #readout { display: inline-grid; font-variant-numeric: tabular-nums } #readout > * { grid-area: 1 / 1 } .hold { visibility: hidden }</style>
<div id="selection">Selection</div><div id="readout"><span id="size"></span></div> <span id="zoom"></span><div><canvas id="preview"></canvas></div>`, `
const byId = (id) => document.getElementById(id)
const image = new OffscreenCanvas(${W}, ${H}), ink = image.getContext('2d')
for (let x = 0; x < ${W}; x += 20) { ink.fillStyle = 'hsl(' + x + ' 80% 50%)'; ink.fillRect(x, 0, 20, ${H}) }
// The crop asks for more than is left past (339, 233): clip it to the image, then read its size.
const asked = { x: 339, y: 233, width: 400, height: 200 }
const clip = { ...asked, width: Math.min(asked.width, ${W} - asked.x), height: Math.min(asked.height, ${H} - asked.y) }
const box = byId('selection').getBoundingClientRect()
const outputs = {
  layout: { width: box.width, height: box.height, space: 'css' },
  image: { x: 0, y: 0, width: ${W}, height: ${H}, space: 'image' },
  crop: { ...clip, space: 'image' },
}
const u = { asked, reserve: true, sizeFor: (out) => out, ...use }
if (u.reserve) for (const out of Object.values(outputs)) { const s = document.createElement('span'); s.className = 'hold'; s.ariaHidden = 'true'; s.textContent = u.formatDimensions(out); byId('readout').append(s) }
window.show = async (mode, zoom) => {
  const out = outputs[mode], preview = byId('preview')
  preview.width = out.width; preview.height = out.height
  preview.getContext('2d').drawImage(image, out.x ?? 0, out.y ?? 0, out.width, out.height, 0, 0, out.width, out.height)
  preview.style.inlineSize = out.width * zoom + 'px'; preview.style.blockSize = out.height * zoom + 'px'
  byId('size').textContent = u.formatDimensions(u.sizeFor(out, preview, u))
  byId('zoom').textContent = zoom * 100 + '%'
  const seen = { label: byId('size').textContent, zoom: byId('zoom').textContent, width: byId('readout').getBoundingClientRect().width, lines: byId('size').getClientRects().length,
    preview: preview.getBoundingClientRect().width, data: JSON.parse(JSON.stringify({ width: out.width, height: out.height, space: out.space })) }
  if (out.space !== 'image') return seen
  const canvas = new OffscreenCanvas(out.width, out.height)
  canvas.getContext('2d').drawImage(image, out.x, out.y, out.width, out.height, 0, 0, out.width, out.height)
  const blob = await canvas.convertToBlob({ type: 'image/png' }), decoded = await createImageBitmap(blob)
  return { ...seen, decoded: [decoded.width, decoded.height], png: [...new Uint8Array(await blob.arrayBuffer()).slice(0, 24)] }
}`, swaps)

async function dimensions(ctx, variant = {}) {
  const f = [], p = await ctx.newPage(), widths = new Set()
  await p.setContent(dimensionsPage(variant)); await p.waitForFunction(() => window.ready)
  // The sizes the fixture must produce, written out by hand, and the unit of each space.
  const steps = [['layout', 320, 180, 'css', 'CSS px'], ['image', 640, 360, 'image', 'image px'], ['crop', 301, 127, 'image', 'image px'], ['layout', 320, 180, 'css', 'CSS px']]
  for (const [mode, w, h, space, unit] of steps) for (const zoom of [1, HALF]) {
    const s = await p.evaluate(([m, z]) => window.show(m, z), [mode, zoom]), name = `${mode} at ${zoom * 100}%`
    widths.add(s.width)
    if (JSON.stringify(s.data) !== JSON.stringify({ width: w, height: h, space })) f.push(`${name}: data is ${JSON.stringify(s.data)}`)
    if (s.zoom !== `${zoom * 100}%` || s.preview !== w * zoom) f.push(`${name}: zoom reads ${s.zoom} over a preview ${s.preview} wide`)
    let [ow, oh] = [w, h]
    if (space === 'image') {
      const png = Buffer.from(s.png); [ow, oh] = s.decoded
      if (png.readUInt32BE(16) !== ow || png.readUInt32BE(20) !== oh || ow !== w || oh !== h) f.push(`${name}: the PNG is ${png.readUInt32BE(16)} by ${png.readUInt32BE(20)}, decoded ${ow} by ${oh}`)
    }
    const m = /^(\d+)\u00A0\u00D7\u00A0(\d+)\u00A0(\D+)$/.exec(s.label)
    if (!m) { f.push(`${name}: ${JSON.stringify(s.label)} is not one unbroken pair`); continue }
    if (Number(m[1]) !== ow) f.push(`${name}: width reads ${m[1]}, the output is ${ow}`)
    if (Number(m[2]) !== oh) f.push(`${name}: height reads ${m[2]}, the output is ${oh}`)
    if (m[3].replaceAll('\u00A0', ' ') !== unit) f.push(`${name}: unit reads ${JSON.stringify(m[3])}, not ${unit}`)
  }
  if (widths.size !== 1) f.push(`the readout changes width: ${[...widths].join(', ')}`)
  await p.close()
  return f
}

// ---- Controls: [name, variant, the faults it must raise, faults it must not raise]

const SUITES = {
  draft: { run: draft, controls: [
    ['a number field read after insertion', { numberField: true }, [/^"\u22126\.0" inserted, Enter: holds 6,/, /^"\u22126\.0" pasted, Enter: holds 6,/], [/^"(-6\.0|\+6)"/]],
    ['a parser that drops U+2212', { swaps: `(v) => ({ parseDraft: (t) => v.parseDraft(t.replace('\\u2212', '')) })` }, [/^"\u22126\.0" typed, Enter: holds 6,/, /^"\u22126\.0" pasted, Tab: holds 6,/], [/^"(-6\.0|\+6)"/]],
    ['a prefix parser', { swaps: `(v) => ({ parseDraft: (t) => { const n = parseFloat(t.replace('\\u2212', '-')); return Number.isNaN(n) ? { ok: false, reason: 'not a number' } : v.parseDraft(String(n)) } })` }, [/^"6abc" typed, Enter: holds 6,/, /^"6abc" pasted, Tab: holds 6,/], [/^"(?!6abc)/]],
    ['an empty draft read as zero', { swaps: `(v) => ({ parseDraft: (t) => (t ? v.parseDraft(t) : { ok: true, value: 0 }) })` }, [/^"" typed, Enter: holds 0,/], [/^"[^"]/]],
  ] },
  dimensions: { run: dimensions, controls: [
    ['one pixel space for both', { swaps: `(v) => ({ formatDimensions: (d) => v.formatDimensions({ ...d, space: 'css' }) })` }, [/^image at 100%: unit/, /^crop at 100%: unit/], [/width reads|height reads/]],
    ['a width one pixel off', { swaps: `(v) => ({ formatDimensions: (d) => v.formatDimensions({ ...d, width: d.width + 1 }) })` }, [/^crop at 100%: width reads 302, the output is 301/], [/height reads|unit reads/]],
    ['a height one pixel off', { swaps: `(v) => ({ formatDimensions: (d) => v.formatDimensions({ ...d, height: d.height - 1 }) })` }, [/^crop at 100%: height reads 126, the output is 127/], [/width reads|unit reads/]],
    ['the preview size as the readout', { swaps: `() => ({ sizeFor: (out, preview) => { const r = preview.getBoundingClientRect(); return { width: Math.round(r.width), height: Math.round(r.height), space: out.space } } })` }, [/^image at 50%: width reads 320, the output is 640/], [/ at 100%: /]],
    ['the crop as asked, not clipped', { swaps: `() => ({ sizeFor: (out, preview, u) => (out.x ? { ...u.asked, space: 'image' } : out) })` }, [/^crop at 100%: width reads 400/, /^crop at 100%: height reads 200/], [/^(layout|image) /]],
    ['breaking spaces', { swaps: `(v) => ({ formatDimensions: (d) => v.formatDimensions(d).replaceAll('\\u00A0', ' ') })` }, [/not one unbroken pair/], []],
    ['no width held across modes', { swaps: `() => ({ reserve: false })` }, [/^the readout changes width/], [/ at /]],
  ] },
}

const project = path.resolve(args[0] ?? '.'), req = createRequire(path.join(project, 'package.json'))
let playwright
for (const name of ['playwright', 'playwright-core']) try { playwright ??= req(name) } catch { /* try the next */ }
if (!playwright) { console.log(`cannot check: Playwright does not resolve from ${project}; pass a project that has it, or set NODE_PATH to its node_modules`); process.exit(2) }
let browser
try { browser = await playwright.chromium.launch() } catch (e) { console.log(`cannot check: Chromium did not start: ${e.message.split('\n')[0]}`); process.exit(2) }
let bad = 0, checks = 0, bit = 0
try {
  console.log(`Chromium ${browser.version()}, en-US`)
  for (const [name, { run, controls }] of Object.entries(SUITES)) {
    if (only && name !== only) continue
    const fresh = async (variant) => { const ctx = await browser.newContext({ locale: 'en-US' }); try { return await run(ctx, variant) } finally { await ctx.close() } }
    const out = await fresh()
    if (out.length) { bad++; console.log(`FAIL ${name}`); for (const x of out) console.log(`     ${x}`) } else { checks++; console.log(`ok   ${name}`) }
    for (const [label, variant, must, mustNot] of controls) {
      const got = await fresh(variant)
      const wrong = [...must.filter((re) => !got.some((x) => re.test(x))).map((re) => `no fault matches ${re}`), ...got.filter((x) => mustNot.some((re) => re.test(x))).map((x) => `unexpected: ${x}`)]
      if (wrong.length) { bad++; console.log(`FAIL control ${name}, ${label}: ${wrong.join('; ')}`) } else { bit++; console.log(`ok   control ${name}, ${label}, fails as it must (${got.find((x) => must[0].test(x))})`) }
    }
  }
} finally { await browser.close() }
console.log(`ui-content examples ${bad ? 'FAILED' : 'passed'}: ${checks} checks passed, ${bit} controls bit, ${bad} failed`)
process.exit(bad ? 1 : 0)
