#!/usr/bin/env node
// Verify an installed MV3 extension in a real Chromium, from the toolbar action to exported bytes.
//
//   node scripts/verify.mjs <project-with-playwright> [--extension <build dir>] [--inject-failure]
//
// The project path only supplies Playwright and its full Chromium (channel 'chromium'; the example has only been run
// on that build, not on the headless shell or branded Chrome); make one outside the repository with
//   mkdir <scratch> && cd <scratch> && npm init -y && npm i playwright && npx playwright install chromium
// Without it the script prints "skip:", the reason and the outstanding command, and exits 0: a skip is unverified.
//
// For two launch configurations (emulated deviceScaleFactor 2 only, and the same plus --force-device-scale-factor=2)
// it loads the build unmodified in a fresh persistent profile, waits for the service worker and its action
// listener, invokes the action on the intended tab (a decoy tab stays open), finds the panel's buttons in a closed
// shadow root through CDP, presses them with real pointer and keyboard input, reads the downloaded PNG and the
// clipboard, and crops a known target from the raw capture twice: with scale = devicePixelRatio (the assumption)
// and with scale measured from the decoded bitmap on each axis. It exits 0 when every measured crop and export
// matches the target and at least one configuration shows the DPR crop wrong (the negative control), 1 otherwise.
// --inject-failure throws after the worker is ready, to show that the profile and downloads are removed on failure.
import { createRequire } from 'node:module'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync } from 'node:fs'
import http from 'node:http'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { inflateSync } from 'node:zlib'

const here = path.dirname(fileURLToPath(import.meta.url))
const args = process.argv.slice(2)
const flag = (name) => { const i = args.indexOf(name); if (i < 0) return false; args.splice(i, 1); return true }
const option = (name) => { const i = args.indexOf(name); if (i < 0) return null; return args.splice(i, 2)[1] }
const injectFailure = flag('--inject-failure')
const extension = path.resolve(option('--extension') || path.join(here, '../examples/extension'))
const project = args[0]
const command = `node ${path.relative(process.cwd(), fileURLToPath(import.meta.url)) || 'verify.mjs'} ${process.argv.slice(2).join(' ')}`.trim()
const setup = 'mkdir <scratch> && cd <scratch> && npm init -y && npm i playwright && npx playwright install chromium'

function skip(reason) {
  console.log(`skip: ${reason}`)
  console.log(`outstanding: ${setup}; then node scripts/verify.mjs <scratch>`)
  console.log('runtime: unverified (no browser run was recorded)')
  process.exit(0)
}

if (!project) skip('no Playwright project given')
let pw
try {
  const req = createRequire(path.join(path.resolve(project), 'package.json'))
  try { pw = req('playwright') } catch { pw = req('playwright-core') }
} catch { skip(`no playwright in ${project}`) }
if (!existsSync(pw.chromium.executablePath())) skip(`Playwright's Chromium is not installed (${pw.chromium.executablePath()})`)

// ---- build identity and the shipping manifest -------------------------------------------------------------
const manifest = JSON.parse(readFileSync(path.join(extension, 'manifest.json'), 'utf8'))
function filesOf(dir) {
  return readdirSync(dir).flatMap((n) => statSync(path.join(dir, n)).isDirectory() ? filesOf(path.join(dir, n)).map((f) => path.join(n, f)) : [n]).sort()
}
const digest = createHash('sha256')
for (const f of filesOf(extension)) digest.update(f + '\0').update(readFileSync(path.join(extension, f)))
const build = `${manifest.name} ${manifest.version} sha256:${digest.digest('hex').slice(0, 16)}`
// Test overrides that must never ship: a pinned key, localhost or all-URL hosts, a page allowed to message the worker.
const overrides = []
if (manifest.key) overrides.push('key')
for (const k of ['host_permissions', 'optional_host_permissions'])
  for (const h of manifest[k] || []) if (/<all_urls>|localhost|127\.0\.0\.1|\*:\/\/\*\//.test(h)) overrides.push(`${k}: ${h}`)
if (manifest.externally_connectable) overrides.push('externally_connectable')

// ---- fixture server, PNG decoding, crop judging --------------------------------------------------------------
const TARGET = { x: 100, y: 80, width: 120, height: 60, left: [0xd0, 0x02, 0x1b], right: [0x00, 0x47, 0xab] }
const FIXTURE = `<!doctype html><meta charset="utf-8"><title>Synthetic fixture</title>
<style>html, body { margin: 0; background: #f4f4f4; overflow: hidden }
#t { position: absolute; left: ${TARGET.x}px; top: ${TARGET.y}px; width: ${TARGET.width}px; height: ${TARGET.height}px; display: flex }
#t i { flex: 1 }</style>
<div id="t" data-crop-target><i style="background: #d0021b"></i><i style="background: #0047ab"></i></div>`
const DECOY = '<!doctype html><meta charset="utf-8"><title>Decoy</title><p>decoy tab</p>'

function decodePng(buf) {
  if (buf.readUInt32BE(0) !== 0x89504e47) throw new Error('not a PNG')
  let at = 8, width, height, type, idat = []
  while (at < buf.length) {
    const len = buf.readUInt32BE(at), kind = buf.toString('latin1', at + 4, at + 8), data = buf.subarray(at + 8, at + 8 + len)
    if (kind === 'IHDR') {
      width = data.readUInt32BE(0); height = data.readUInt32BE(4); type = data[9]
      if (data[8] !== 8 || ![2, 6].includes(type) || data[12] !== 0) throw new Error('only 8-bit non-interlaced RGB or RGBA')
    } else if (kind === 'IDAT') idat.push(data)
    at += 12 + len
  }
  const bpp = type === 6 ? 4 : 3, stride = width * bpp, raw = inflateSync(Buffer.concat(idat))
  const px = Buffer.alloc(width * height * 4), prev = Buffer.alloc(stride), cur = Buffer.alloc(stride)
  for (let y = 0; y < height; y++) {
    const f = raw[y * (stride + 1)]
    raw.copy(cur, 0, y * (stride + 1) + 1, (y + 1) * (stride + 1))
    for (let i = 0; i < stride; i++) {
      const a = i >= bpp ? cur[i - bpp] : 0, b = prev[i], c = i >= bpp ? prev[i - bpp] : 0
      const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c)
      cur[i] = (cur[i] + [0, a, b, (a + b) >> 1, pa <= pb && pa <= pc ? a : pb <= pc ? b : c][f]) & 255
    }
    for (let x = 0; x < width; x++) cur.copy(px, (y * width + x) * 4, x * bpp, x * bpp + 3)
    cur.copy(prev)
  }
  return { width, height, at: (x, y) => [...px.subarray((y * width + x) * 4, (y * width + x) * 4 + 3)] }
}

const near = (a, b) => a.every((v, i) => Math.abs(v - b[i]) <= 16)
// A crop matches when it has the expected size and its left and right quarters show the target's two colours.
function judge(img, expect) {
  if (img.width !== expect.width || img.height !== expect.height) return `size ${img.width}x${img.height}, expected ${expect.width}x${expect.height}`
  const y = img.height >> 1, l = img.at(img.width >> 2, y), r = img.at((img.width * 3) >> 2, y)
  if (!near(l, TARGET.left) || !near(r, TARGET.right)) return `colours ${l} | ${r}, expected ${TARGET.left} | ${TARGET.right}`
  return 'ok'
}
function crop(img, sx, sy) {
  const x = Math.round(TARGET.x * sx), y = Math.round(TARGET.y * sy), width = Math.round(TARGET.width * sx), height = Math.round(TARGET.height * sy)
  const rect = `${x},${y} ${width}x${height}`
  if (x + width > img.width || y + height > img.height) return { rect, verdict: `out of bounds of ${img.width}x${img.height}` }
  const view = { width, height, at: (cx, cy) => img.at(x + cx, y + cy) }
  return { rect, verdict: judge(view, { width, height }) }
}

// ---- CDP helpers for the closed shadow root ------------------------------------------------------------------
function walk(node, fn) { fn(node); for (const c of [...(node.children || []), ...(node.shadowRoots || []), ...(node.contentDocument ? [node.contentDocument] : [])]) walk(c, fn) }
async function panel(cdp) {
  const { root } = await cdp.send('DOM.getDocument', { depth: -1, pierce: true })
  let host = null
  walk(root, (n) => { if (n.localName === 'synthetic-crop-panel') host = n })
  if (!host) return null
  const shadow = host.shadowRoots?.[0], found = { type: shadow?.shadowRootType }
  walk(shadow || {}, (n) => {
    const id = n.attributes?.[n.attributes.indexOf('id') + 1]
    if (n.attributes?.includes('id') && ['export', 'copy', 'status'].includes(id)) found[id] = n
  })
  found.status = found.status?.children?.[0]?.nodeValue ?? ''
  return found
}
async function centre(cdp, node) {
  const { model } = await cdp.send('DOM.getBoxModel', { nodeId: node.nodeId })
  const q = model.content
  return { x: (q[0] + q[4]) / 2, y: (q[1] + q[5]) / 2 }
}
async function until(fn, what, ms = 10000) {
  const end = Date.now() + ms
  for (;;) { const v = await fn(); if (v) return v; if (Date.now() > end) throw new Error(`timed out waiting for ${what}`); await new Promise((r) => setTimeout(r, 100)) }
}

// ---- one configuration ----------------------------------------------------------------------------------------
const VIEWPORT = { width: 1000, height: 650 }, SCALE = 2
async function run(config, origin) {
  const profile = mkdtempSync(path.join(os.tmpdir(), 'bev-profile-')), downloads = mkdtempSync(path.join(os.tmpdir(), 'bev-downloads-'))
  cleanup.add(profile); cleanup.add(downloads)
  const launch = {
    channel: 'chromium', headless: true, viewport: VIEWPORT, deviceScaleFactor: SCALE, acceptDownloads: true, downloadsPath: downloads,
    args: [`--disable-extensions-except=${extension}`, `--load-extension=${extension}`, '--enable-unsafe-extension-debugging',
      ...(process.env.CI || process.getuid?.() === 0 ? ['--no-sandbox', '--disable-dev-shm-usage'] : []), ...config.args],
  }
  const rec = { config: config.name }
  let ctx
  try {
    ctx = await pw.chromium.launchPersistentContext(profile, launch)
    rec.browser = `Chromium ${ctx.browser().version()}`
    rec.launch = JSON.stringify({ channel: launch.channel, headless: launch.headless, viewport: launch.viewport, deviceScaleFactor: SCALE, args: launch.args.map((a) => a.replace(extension, '<build>')) })
    const sw = ctx.serviceWorkers().find((w) => w.url().startsWith('chrome-extension://')) || await ctx.waitForEvent('serviceworker', { timeout: 10000 })
    const id = new URL(sw.url()).host
    rec.installed = `${extension} as ${id}`
    rec.listener = await until(() => sw.evaluate(() => chrome.action.onClicked.hasListeners()), 'the action listener')
    if (injectFailure) throw new Error('injected failure after the worker was ready')

    const decoy = ctx.pages()[0] || await ctx.newPage()
    await decoy.goto(origin + '/decoy')
    const page = await ctx.newPage()
    await page.goto(origin + '/')
    await page.bringToFront()
    await ctx.grantPermissions(['clipboard-read', 'clipboard-write'], { origin })

    // Toolbar: CDP Extensions.triggerAction runs the action as the toolbar button would, on the tab named by its
    // target id. It is a dispatch, not a click on the button in the browser's own UI, so it is reported as simulated.
    const browser = await ctx.browser().newBrowserCDPSession()
    const { targetInfos } = await browser.send('Target.getTargets', { filter: [{ type: 'tab' }] })
    const tab = targetInfos.find((t) => t.url === page.url())
    await browser.send('Extensions.triggerAction', { id, targetId: tab.targetId })
    rec.toolbar = 'simulated: CDP Extensions.triggerAction on the intended tab (the toolbar button itself is not clicked)'

    const cdp = await ctx.newCDPSession(page)
    let ui = await until(() => panel(cdp), 'the panel')
    const decoyPanel = await decoy.evaluate(() => !!document.querySelector('synthetic-crop-panel'))
    rec.intendedTab = decoyPanel ? 'FAIL: the panel also appeared on the decoy tab' : 'ok: panel on the intended tab only'
    const pageSees = await page.evaluate(() => document.querySelector('synthetic-crop-panel').shadowRoot === null)
    const locatorSees = await page.locator('synthetic-crop-panel #export').count()
    rec.shadow = ui.type === 'closed' && pageSees && locatorSees === 0 && ui.export && ui.copy
      ? 'ok: closed root; page script and Playwright locators see no buttons, CDP pierce finds them' : `FAIL: type ${ui.type}, locator count ${locatorSees}`

    const css = await page.evaluate(() => ({ width: innerWidth, height: innerHeight, dpr: devicePixelRatio }))
    rec.viewport = `${css.width}x${css.height} CSS px`
    rec.reportedScale = css.dpr

    // Export with a real pointer click (Input.dispatchMouseEvent, isTrusted) on the button found through CDP.
    const at = await centre(cdp, ui.export)
    const [download] = await Promise.all([page.waitForEvent('download', { timeout: 10000 }), page.mouse.click(at.x, at.y)])
    const saved = path.join(downloads, 'crop.png')
    await download.saveAs(saved)
    ui = await until(async () => { const p = await panel(cdp); return p.status.startsWith('exported') && p }, 'the export status')
    const exported = decodePng(readFileSync(saved))

    // The raw capture, for the decoded bitmap size and the two crops. activeTab was granted by the action.
    const b64 = await sw.evaluate(async () => {
      const [t] = await chrome.tabs.query({ active: true, lastFocusedWindow: true })
      return (await chrome.tabs.captureVisibleTab(t.windowId, { format: 'png' })).split(',')[1]
    })
    const full = decodePng(Buffer.from(b64, 'base64'))
    const sx = full.width / css.width, sy = full.height / css.height
    rec.bitmap = `${full.width}x${full.height}`
    rec.measuredScale = `x ${sx}, y ${sy}`
    const dprCrop = crop(full, css.dpr, css.dpr), measuredCrop = crop(full, sx, sy)
    rec.dprCrop = `${dprCrop.rect}: ${dprCrop.verdict}`
    rec.measuredCrop = `${measuredCrop.rect}: ${measuredCrop.verdict}`
    rec.download = `${saved.replace(downloads, '<downloads>')} ${exported.width}x${exported.height}: ${judge(exported, { width: Math.round(TARGET.width * sx), height: Math.round(TARGET.height * sy) })}`

    // Copy with real keys: focus is on Export after the click, Tab moves to Copy inside the shadow root, Enter presses it.
    await page.keyboard.press('Tab')
    await page.keyboard.press('Enter')
    ui = await until(async () => { const p = await panel(cdp); return p.status !== ui.status && p }, 'the copy status')
    const text = await page.evaluate(() => navigator.clipboard.readText())
    let copied = null
    try { copied = JSON.parse(text) } catch {}
    rec.clipboardPregranted = ui.status === 'copied' && copied?.kind === 'synthetic-crop' && copied.bitmap?.width === full.width
      ? `ok: pre-granted clipboard-read and clipboard-write for ${origin}; read back ${text}` : `FAIL: status ${ui.status}, read back ${text}`

    // Simulated denial: CDP Browser.setPermission denies the write for this origin; the panel must report it and
    // the clipboard must keep a sentinel written just before (the denied Copy would write a different summary).
    const sentinel = `synthetic-sentinel-${Date.now()}`
    await page.evaluate((s) => navigator.clipboard.writeText(s), sentinel)
    await browser.send('Browser.setPermission', { permission: { name: 'clipboard-write' }, setting: 'denied', origin })
    const copyAt = await centre(cdp, ui.copy)
    await page.mouse.click(copyAt.x, copyAt.y)
    ui = await until(async () => { const p = await panel(cdp); return p.status !== 'copied' && p }, 'the denied status')
    const after = await page.evaluate(() => navigator.clipboard.readText())
    rec.clipboardDenied = ui.status.startsWith('copy blocked') && after === sentinel
      ? `ok: simulated with CDP Browser.setPermission denied; panel says "${ui.status}", clipboard still holds the sentinel` : `FAIL: status ${ui.status}, clipboard ${after}`
    rec.nativePrompt = 'unverified: this script grants or denies through CDP and runs headless, so no prompt can appear; outstanding: a person loads the build in a normal Chrome profile with nothing pre-granted, triggers a clipboard read, answers the prompt both ways and records it'
    return { rec, dprWrong: dprCrop.verdict !== 'ok', measuredOk: measuredCrop.verdict === 'ok' && rec.download.endsWith(': ok') }
  } finally {
    if (ctx) await ctx.close().catch(() => {})
    for (const d of [profile, downloads]) { rmSync(d, { recursive: true, force: true }); cleanup.delete(d) }
    rec.cleanup = existsSync(profile) || existsSync(downloads) ? 'FAIL: profile or downloads left behind' : 'ok: profile and downloads removed'
    print(rec)
  }
}

function print(rec) {
  console.log(`\n[${rec.config}]`)
  for (const [k, v] of Object.entries(rec)) if (k !== 'config') console.log(`  ${k}: ${v}`)
}

const cleanup = new Set()
process.on('exit', () => { for (const d of cleanup) rmSync(d, { recursive: true, force: true }) })
const watchdog = setTimeout(() => { console.log('FAIL: watchdog, 180 s'); process.exit(1) }, 180000)

const clipHash = () => process.platform === 'darwin' ? createHash('sha256').update(execFileSync('pbpaste')).digest('hex') : null
const clipBefore = clipHash()
const server = http.createServer((q, r) => { r.setHeader('content-type', 'text/html'); r.end(q.url === '/decoy' ? DECOY : FIXTURE) })
await new Promise((r) => server.listen(0, '127.0.0.1', r))
const origin = `http://127.0.0.1:${server.address().port}`

console.log(`command: ${command}`)
console.log(`build: ${build}`)
console.log(`shipping manifest: ${overrides.length ? 'FAIL: test overrides ' + overrides.join(', ') : 'ok: loaded unmodified, no test overrides'}`)
const results = []
let failed = overrides.length > 0
try {
  for (const config of [{ name: 'emulated scale only', args: [] }, { name: 'emulated plus --force-device-scale-factor=2', args: ['--force-device-scale-factor=2'] }])
    results.push(await run(config, origin))
} catch (e) {
  console.log(`FAIL: ${e.message}`)
  failed = true
} finally {
  server.close()
  clearTimeout(watchdog)
}
const clipAfter = clipHash()
console.log(`\nsystem clipboard: ${clipBefore === null ? 'not checked on this platform' : clipBefore === clipAfter ? 'ok: unchanged' : 'FAIL: changed by the run'}`)
if (clipBefore !== clipAfter) failed = true
if (!failed) {
  const bad = results.flatMap((r) => Object.entries(r.rec).filter(([, v]) => String(v).startsWith('FAIL')).map(([k]) => `${r.rec.config}: ${k}`))
  if (bad.length) { console.log(`FAIL: ${bad.join('; ')}`); failed = true }
  if (!results.every((r) => r.measuredOk)) { console.log('FAIL: a measured crop or export missed the target'); failed = true }
  if (!results.some((r) => r.dprWrong)) { console.log('FAIL: DPR control not reproduced: no configuration gave a wrong DPR crop'); failed = true }
  else console.log('DPR control: the devicePixelRatio crop is wrong where the bitmap scale differs from it; the measured crop matches')
}
console.log(failed ? 'result: FAIL' : 'result: pass (toolbar invocation simulated; native permission prompt unverified)')
process.exit(failed ? 1 : 0)
