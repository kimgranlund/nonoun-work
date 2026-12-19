#!/usr/bin/env node
// Check an embedded app's reply receiver across real frame boundaries in Chromium, on synthetic fixtures.
//
//   node scripts/verify-frames.mjs <project-with-playwright>
//
// The project supplies Playwright and its full Chromium, as for verify.mjs; without it the script prints "skip:",
// the reason and the outstanding command, and exits 0: a skip is unverified.
//
// One local server answers for four origins (host.test, frame.test, app.test and the lookalike
// host.test.other.test, all mapped to 127.0.0.1). The host embeds the app directly (direct fixture) or through an
// intermediate frame on another origin (nested fixture) and replies straight to the app's window. The parent-only
// receiver is the failing control: it must accept the reply in the direct fixture and lose it in the nested one.
// The explicit receiver, with one declared sender per fixture, must accept exactly one valid reply in both and
// reject a sibling window, malformed data (a missing or wrongly typed result field on either branch leaves the
// request pending and the status unchanged), a mismatched id, a replay, a reply after dismissal and (on the lookalike
// host) a lookalike origin. It also checks resize limits, focus return, Escape ownership, the inherited theme, an
// unavailable capability, teardown and the app's loaded resources. Exits 0 when every check holds, 1 otherwise.
import { createRequire } from 'node:module'
import { existsSync, readFileSync } from 'node:fs'
import http from 'node:http'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const fixtures = path.join(here, '../examples/frames')
const project = process.argv[2]
const command = `node ${path.relative(process.cwd(), fileURLToPath(import.meta.url)) || 'verify-frames.mjs'} ${process.argv.slice(2).join(' ')}`.trim()
const setup = 'mkdir <scratch> && cd <scratch> && npm init -y && npm i playwright && npx playwright install chromium'

function skip(reason) {
  console.log(`skip: ${reason}`)
  console.log(`outstanding: ${setup}; then node scripts/verify-frames.mjs <scratch>`)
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

// ---- fixture server: routes by Host header, writes each frame's trust into the file it serves -----------------
let port
const origin = (name) => `http://${name}:${port}`
const file = (name) => readFileSync(path.join(fixtures, name), 'utf8')
const fill = (text, vars) => text.replace(/\{\{(\w+)\}\}/g, (_, k) => vars[k])
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' }
function route(hostname, pathname) {
  const vars = { HOST_ORIGIN: origin('host.test'), FRAME_ORIGIN: origin('frame.test'), APP_ORIGIN: origin('app.test') }
  const [, fixture, mode, base] = pathname.match(/^\/(direct|nested)\/(parent-only|explicit)\/([\w.]+)$/) || []
  if ((hostname === 'host.test' || hostname === 'host.test.other.test') && ['/host.html', '/sibling.html'].includes(pathname))
    return fill(file(pathname.slice(1)), vars)
  if (hostname === 'frame.test' && fixture === 'nested' && base === 'intermediate.html')
    return fill(file(base), { ...vars, APP_URL: `${vars.APP_ORIGIN}/nested/${mode}/app.html` })
  if (hostname === 'app.test' && fixture && ['receiver.js', 'app.css'].includes(base)) return file(base)
  if (hostname === 'app.test' && fixture && base === 'app.html') {
    const config = { mode, expected: fixture === 'nested' ? 'parent.parent' : 'parent', hostOrigin: vars.HOST_ORIGIN, parentOrigin: fixture === 'nested' ? vars.FRAME_ORIGIN : vars.HOST_ORIGIN }
    return fill(file(base), { CONFIG: JSON.stringify(config) })
  }
  return null
}
const server = http.createServer((q, r) => {
  const hostname = (q.headers.host || '').replace(/:\d+$/, ''), { pathname } = new URL(q.url, 'http://x')
  const body = route(hostname, pathname)
  r.statusCode = body === null ? 404 : 200
  r.setHeader('content-type', types[path.extname(pathname)] || 'text/plain')
  r.end(body ?? 'not found')
})
await new Promise((r) => server.listen(0, '127.0.0.1', r))
port = server.address().port

const watchdog = setTimeout(() => { console.log('FAIL: watchdog, 120 s'); process.exit(1) }, 120000)
const launch = { channel: 'chromium', headless: true, args: ['--host-resolver-rules=MAP *.test 127.0.0.1'] }
let browser, failed = false
const checks = []
// One timeout for every wait on the fixtures (ms). A loaded host needs longer; raise it with VERIFY_FRAMES_TIMEOUT_MS.
// A missing reply still fails: the wait throws and the output names the step that timed out.
const envWait = Number(process.env.VERIFY_FRAMES_TIMEOUT_MS)
const WAIT_MS = Number.isFinite(envWait) && envWait > 0 ? envWait : 15000
const wait = (step, target, fn, arg) => target.waitForFunction(fn, arg, { timeout: WAIT_MS })
  .catch(() => { throw new Error(`timed out after ${WAIT_MS} ms waiting for: ${step}`) })
const expect = (name, ok, detail) => { checks.push(name); console.log(`  ${ok ? 'ok' : 'FAIL'}: ${name}${detail ? ` (${detail})` : ''}`); if (!ok) failed = true }

async function frameBy(step, page, test) {
  for (let waited = 0; waited < WAIT_MS; waited += 50) { const f = page.frames().find((x) => test(x.url())); if (f) return f; await page.waitForTimeout(50) }
  throw new Error(`timed out after ${WAIT_MS} ms waiting for: ${step}`)
}
// Run an action that posts one message to the app, wait until the receiver logs it, return that entry.
async function deliver(step, app, action) {
  const n = await app.evaluate(() => window.receiver.log.length)
  await action()
  await wait(step, app, (n) => window.receiver.log.length > n, n)
  return app.evaluate((n) => window.receiver.log[n], n)
}
const said = (e) => e.decision === 'accepted' ? 'accepted' : `rejected: ${e.reason}`
const acceptedOnce = (app, id) => app.evaluate((id) => window.receiver.log.filter((e) => e.type === 'reply' && e.id === id && e.decision === 'accepted').length, id)

async function open(fixture, mode, hostname = 'host.test') {
  const page = await browser.newPage()
  const requests = []
  page.on('requestfinished', async (r) => requests.push({ url: r.url(), status: (await r.response())?.status() }))
  page.on('requestfailed', (r) => requests.push({ url: r.url(), status: 'failed' }))
  await page.goto(`${origin(hostname)}/host.html?fixture=${fixture}&mode=${mode}`)
  const app = await frameBy('the app frame to load', page, (u) => u.startsWith(origin('app.test')))
  await wait('the app receiver to start', app, () => window.receiver)
  const sibling = await frameBy('the sibling frame to load', page, (u) => u.endsWith('/sibling.html'))
  return { page, host: page.mainFrame(), app, sibling, requests }
}

async function run(fixture, mode) {
  console.log(`\n[${fixture} fixture, ${mode} receiver]`)
  const { page, host, app, sibling, requests } = await open(fixture, mode)
  try {
    // The host answers the app's ready message with init (theme); wait until the receiver has decided on it.
    await wait('the receiver to decide on the host init', app, () => window.receiver.log.some((e) => e.type === 'init'))
    const id = await app.evaluate(() => window.receiver.request('pick'))
    await wait('the host to receive the pick request', host, (id) => window.host.requests.some((r) => r.id === id), id)
    if (mode === 'explicit') {
      const nested = fixture === 'nested'
      const fromSibling = await deliver('the sibling reply to be logged', app, () => sibling.evaluate(({ id, appOrigin, nested }) => {
        let w = parent.document.getElementById('embed').contentWindow
        if (nested) w = w.frames[0]
        w.postMessage({ type: 'reply', id, ok: true, value: '#d0021b' }, appOrigin)
      }, { id, appOrigin: origin('app.test'), nested }))
      expect('sibling window, same origin, valid reply rejected', fromSibling.reason === 'sender', said(fromSibling))
      // Each malformed reply comes from the trusted host with the live id: it must fail the shape check before the
      // id is consumed, leaving the request pending and the displayed result unchanged.
      const malformedCases = [
        ['malformed reply rejected (ok not a Boolean)', { ok: 'yes', value: '#d0021b' }],
        ['success reply without a value rejected', { ok: true }],
        ['success reply with a non-string value rejected', { ok: true, value: 42 }],
        ['error reply without an error rejected', { ok: false }],
        ['error reply with a non-string error rejected', { ok: false, error: 42 }],
      ]
      for (const [name, fields] of malformedCases) {
        const shown = await app.evaluate(() => document.getElementById('status').textContent)
        const bad = await deliver(`the reply for "${name}" to be logged`, app, () => host.evaluate(({ id, fields }) => window.host.post({ type: 'reply', id, ...fields }), { id, fields }))
        const after = await app.evaluate((id) => ({ pending: window.receiver.pending.has(id), shown: document.getElementById('status').textContent }), id)
        expect(name, bad.reason === 'shape' && after.pending && after.shown === shown, `${said(bad)}; request ${after.pending ? 'still pending' : 'not pending'}; status "${after.shown}"`)
      }
      const mismatched = await deliver('the mismatched id reply to be logged', app, () => host.evaluate(() => window.host.post({ type: 'reply', id: 'req-999', ok: true, value: '#d0021b' })))
      expect('mismatched id rejected', mismatched.reason === 'unknown id', said(mismatched))
    }
    const valid = await deliver('the valid reply to be logged', app, () => host.evaluate((id) => window.host.reply(id), id))
    if (mode === 'parent-only' && fixture === 'nested') {
      const stillPending = await app.evaluate((id) => window.receiver.pending.has(id), id)
      expect('control: authorized nested reply lost', valid.reason === 'sender' && stillPending, `${said(valid)}; request ${stillPending ? 'still pending' : 'not pending'}`)
      return
    }
    expect('valid reply accepted', valid.decision === 'accepted', said(valid))
    const replay = await deliver('the replayed reply to be logged', app, () => host.evaluate((id) => window.host.reply(id), id))
    expect('replay rejected', replay.reason === 'replay', said(replay))
    expect('valid reply accepted exactly once', (await acceptedOnce(app, id)) === 1, `${await acceptedOnce(app, id)} accepted`)
    if (mode === 'parent-only') return

    const theme = await app.evaluate(() => getComputedStyle(document.documentElement).backgroundColor)
    expect('inherited theme applied from the host init', theme === 'rgb(17, 17, 17)', theme)
    const capId = await app.evaluate(() => window.receiver.request('clipboard'))
    await wait('the host to receive the clipboard request', host, (id) => window.host.requests.some((r) => r.id === id), capId)
    await deliver('the clipboard reply to be logged', app, () => host.evaluate((id) => window.host.reply(id), capId))
    const capStatus = await app.evaluate(() => document.getElementById('status').textContent)
    expect('unavailable capability reported, not assumed', capStatus === 'unavailable', capStatus)

    const height = async (h) => {
      await app.evaluate((h) => window.receiver.resize(h), h)
      await wait(`the host to resize to the clamped height for ${h}`, host, (want) => document.getElementById('embed').style.height === want, h > 400 ? '400px' : '80px').catch(() => {})
      return host.evaluate(() => document.getElementById('embed').style.height)
    }
    const tall = await height(5000), short = await height(10)
    expect('resize clamped to the host limits', tall === '400px' && short === '80px', `5000 -> ${tall}, 10 -> ${short}`)

    // Real pointer and keyboard input: click the app's button (a new request), then Escape inside the app.
    await host.evaluate(() => document.getElementById('open').focus())
    const box = await (await app.$('#act')).boundingBox()
    await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2)
    await wait('the host to receive the request from the app button click', host, () => window.host.requests.some((r) => r.op === 'pick' && r.id !== 'req-1'))
    const id2 = await host.evaluate(() => window.host.requests.at(-1).id)
    await page.keyboard.press('Escape')
    await wait('focus to return to the opener after Escape', host, () => document.activeElement?.id === 'open').catch(() => {})
    const focus = await host.evaluate(() => ({ active: document.activeElement?.id, escapes: window.host.escapes }))
    expect('focus returned to the opener after dismissal', focus.active === 'open', `active element #${focus.active}`)
    // Control: the same key with focus back in the host does reach the host's handler.
    await page.keyboard.press('Escape')
    const after = await host.evaluate(() => window.host.escapes)
    expect('Escape owned by the app, not seen by the host', focus.escapes === 0 && after === 1, `host saw ${focus.escapes} from the app, ${after} after focus returned`)
    const late = await deliver('the post-dismissal reply to be logged', app, () => host.evaluate((id) => window.host.reply(id), id2))
    expect('reply after dismissal rejected', late.reason === 'after dismissal', said(late))

    const appFiles = requests.filter((r) => new URL(r.url).hostname === 'app.test')
    const names = appFiles.map((r) => `${path.basename(new URL(r.url).pathname)} ${r.status}`).sort()
    expect('entry point loaded the intended resources', names.join(', ') === 'app.css 200, app.html 200, receiver.js 200', names.join(', '))

    // Tear down with a request still open: the frame, the listener and that request must all go.
    const openId = await app.evaluate(() => window.receiver.request('pick'))
    await wait('the host to receive the teardown request', host, (id) => window.host.requests.some((r) => r.id === id), openId)
    const before = await host.evaluate(() => window.host.state())
    await host.evaluate(() => window.host.teardown())
    const state = await host.evaluate(() => window.host.state())
    expect('teardown removed the frame, the listener and pending requests', before.pending === 1 && !state.listening && state.pending === 0 && state.frames === 0 && app.isDetached(), `before ${JSON.stringify(before)}, after ${JSON.stringify(state)}`)
  } finally {
    await page.close().catch(() => {})
  }
}

async function lookalike() {
  console.log('\n[direct fixture, explicit receiver, served from the lookalike host.test.other.test]')
  const { page, host, app } = await open('direct', 'explicit', 'host.test.other.test')
  try {
    // The app addresses the real host origin, so Chromium drops its request to the lookalike; the lookalike posts
    // a reply with the live id anyway, from the right window (the parent) and the wrong origin.
    const id = await app.evaluate(() => window.receiver.request('pick'))
    const reply = await deliver('the lookalike origin reply to be logged', app, () => host.evaluate((id) => window.host.post({ type: 'reply', id, ok: true, value: '#d0021b' }), id))
    expect('lookalike origin rejected', reply.reason === 'origin', said(reply))
    const seen = await host.evaluate(() => window.host.requests.length)
    expect('request not delivered to the lookalike host', seen === 0, `${seen} requests seen`)
  } finally {
    await page.close().catch(() => {})
  }
}

console.log(`command: ${command}`)
try {
  browser = await pw.chromium.launch(launch)
  console.log(`browser: Chromium ${browser.version()}`)
  console.log(`launch: channel ${launch.channel}, headless ${launch.headless}, args ${launch.args.join(' ')}`)
  console.log(`origins: ${['host.test', 'frame.test', 'app.test', 'host.test.other.test'].map(origin).join(', ')}`)
  for (const fixture of ['direct', 'nested']) await run(fixture, 'parent-only')
  for (const fixture of ['direct', 'nested']) await run(fixture, 'explicit')
  await lookalike()
} catch (e) {
  console.log(`FAIL: ${e.message}`)
  failed = true
} finally {
  if (browser) await browser.close().catch(() => {})
  server.close()
  clearTimeout(watchdog)
}
console.log(`\n${checks.length} checks`)
console.log('evidence: simulated (synthetic fixtures in Chromium); installed host: unverified until the walkthrough in references/embedded-frames.md is recorded')
console.log(failed ? 'result: FAIL' : 'result: pass')
process.exit(failed ? 1 : 0)
