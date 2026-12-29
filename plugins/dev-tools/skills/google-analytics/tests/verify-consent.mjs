#!/usr/bin/env node
// Runs consent.mjs in a real browser on the example site, as it is and with one planted fault at a time.
//   node tests/verify-consent.mjs <folder with Playwright> [part of a case's name]
// Nothing leaves the machine: the site comes from a folder, or from a server on localhost.
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import net from 'node:net'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const [project, only = ''] = process.argv.slice(2)
if (!project) { console.error('usage: node tests/verify-consent.mjs <folder with Playwright> [part of a case\'s name]'); process.exit(2) }
const library = path.join(here, 'fixtures/library.js')
const COLLECT = 'https://www.google-analytics.com/g/collect?v=2&tid=G-EXAMPLE123'

function run(folder, args = []) {
  return new Promise((done) => {
    const child = spawn(process.execPath, [path.join(here, '../scripts/consent.mjs'), path.join(folder, 'plan.json'), '--playwright', project, '--library', library, '--wait', '300', ...args])
    let out = '', err = ''
    child.stdout.on('data', (d) => { out += d })
    child.stderr.on('data', (d) => { err += d })
    child.on('close', (status) => done({ status, out, err, found: [...out.matchAll(/^- FOUND (.*)$/gm)].map((m) => m[1]) }))
  })
}

// A copy of the example site. `change` is a list of [file, text, new text], each text once in its file.
async function site(changes, use, changePlan = () => {}) {
  const folder = mkdtempSync(path.join(os.tmpdir(), 'ga-consent-'))
  try {
    cpSync(path.join(here, '../examples/site'), folder, { recursive: true })
    for (const [file, from, to] of changes) {
      const text = readFileSync(path.join(folder, file), 'utf8')
      assert.equal(text.split(from).length, 2, `${from} is not once in ${file}`)
      writeFileSync(path.join(folder, file), text.replace(from, () => to))
    }
    const plan = JSON.parse(readFileSync(path.join(folder, 'plan.json'), 'utf8'))
    changePlan(plan)
    writeFileSync(path.join(folder, 'plan.json'), JSON.stringify(plan))
    return await use(folder)
  } finally { rmSync(folder, { recursive: true }) }
}
const copy = (changes, changePlan, args = []) => site(changes, (folder) => run(folder, ['--from', folder, ...args]), changePlan)
const js = (from, to) => ['analytics.js', from, to]
const has = (result, ...parts) => { for (const part of parts) assert.ok(result.found.some((f) => f.includes(part)), `${part} is not in:\n${result.found.join('\n')}\n${result.err}`); assert.equal(result.status, 1) }
const hasOnly = (result, ...lines) => { assert.deepEqual(result.found, lines, result.err); assert.equal(result.status, lines.length ? 1 : 0) }

// The site on a server of its own, for the runs that load it from the network.
async function served(changes, args, answer = () => false) {
  return site(changes, async (folder) => {
    const server = createServer((request, reply) => {
      const name = new URL(request.url, 'http://x').pathname.replace('/app/', '') || 'index.html'
      if (answer(name, request, reply)) return
      let body
      try { body = readFileSync(path.join(folder, name)) } catch { return reply.writeHead(404).end() }
      reply.writeHead(200, { 'content-type': name.endsWith('.js') ? 'text/javascript' : 'text/html' }).end(body)
    })
    await new Promise((ready) => server.listen(0, ready))
    const base = `http://localhost:${server.address().port}/app/`
    const plan = JSON.parse(readFileSync(path.join(folder, 'plan.json'), 'utf8'))
    writeFileSync(path.join(folder, 'plan.json'), JSON.stringify({ ...plan, site: base, consent: { ...plan.consent, cookieDomain: 'localhost' } }))
    writeFileSync(path.join(folder, 'analytics.js'), readFileSync(path.join(folder, 'analytics.js'), 'utf8').replace('https://site.example/app/', base))
    try { return await run(folder, args) } finally { server.closeAllConnections(); server.close() }
  })
}

const cases = {
  'the site as it is: no finding': async () => {
    const result = await copy([])
    hasOnly(result)
    for (const row of ['| First load, no choice | nothing | none | 3 of 3 events tried |', '| Accept | page_view 1 | _ga (site.example/app/), _ga_EXAMPLE123 (site.example/app/) |  |', '| Reload after accepting | page_view 1 |',
      '| Decline | nothing | none | 3 of 3 events tried |', '| Reload after declining | nothing | none |  |', '| Withdrawal | nothing | none | 3 of 3 events tried |', '| size_choose | ./ | 1 | size=small |']) assert.ok(result.out.includes(row), row)
  },
  'a tag that stays away from automated browsers is tested all the same': async () => {
    const result = await copy([js('if (!location.href', 'if (navigator.webdriver) return\n  if (!location.href')])
    hasOnly(result)
    assert.ok(result.out.includes('| Accept | page_view 1 |'))
  },
  'first load: a tag that does not wait': async () => has(await copy([js("else if (saved() !== 'no') panel.hidden = false", "else if (saved() !== 'no') { panel.hidden = false; start() }")]), 'measuring request(s) before any choice: page_view', 'first load: measuring cookies before any choice'),
  'first load: consent mode still sends while denied': async () => has(await copy([js("else if (saved() !== 'no') panel.hidden = false", "else if (saved() !== 'no') { panel.hidden = false; start() }"), js("{ analytics_storage: 'granted'", "{ analytics_storage: 'denied'")]), 'measuring request(s) before any choice: page_view'),
  'first load: an old tag that stayed on one page': async () => hasOnly(await copy([['guide.html', '<h1>', `<script>fetch('${COLLECT}&en=page_view', { mode: 'no-cors' })</script><h1>`]], (p) => { p.events.pop() }), 'first load: 1 measuring request(s) before any choice: page_view'),
  'first load: only an event goes out': async () => hasOnly(await copy([js('if (on) gtag(', "if (!saved()) fetch(`" + COLLECT + "&en=${name}`, { mode: 'no-cors' })\n    if (on) gtag(")]), 'first load: 3 measuring request(s) before any choice: demo_start, size_choose, guide_open'),
  'first load: a page that offers no choice cannot be judged': async () => {
    for (const [change, say] of [[js("else if (saved() !== 'no') panel.hidden = false", ''), '#analytics-yes'], [['index.html', '<button id="analytics-no">', '<button id="analytics-no" hidden>'], '#analytics-no']]) {
      const result = await copy([change])
      assert.equal(result.status, 2)
      assert.ok(result.err.includes(`before any choice ./ does not show ${say}`), result.err)
    }
  },
  'a choice that opens only from the settings': async () => hasOnly(await copy([js("else if (saved() !== 'no') panel.hidden = false", '')], (p) => { p.consent.accept.unshift('#analytics-settings'); p.consent.decline.unshift('#analytics-settings') })),
  'accept: a yes that starts nothing': async () => has(await copy([js('if (!on) start()', '')]), 'accept: no page_view after accepting'),
  'accept: cookies for the whole host, which withdrawal then misses': async () => has(await copy([js('cookie_path: path', "cookie_path: '/'")]), 'accept: the cookie _ga is set for site.example/, the plan says site.example/app/', 'withdrawal: measuring cookies after withdrawing: _ga, _ga_EXAMPLE123'),
  'accept: cookies for every host below the domain': async () => has(await copy([js("cookie_domain: 'none'", "cookie_domain: 'auto'")]), 'accept: the cookie _ga is set for .site.example/app/'),
  'reload: a yes that is forgotten': async () => has(await copy([js("if (saved() === 'yes') start()", "if (false) start()"), js("else if (saved() !== 'no')", "else if (saved() !== 'no' || true)"), js('panel.hidden = false\n})()', 'setTimeout(() => { panel.hidden = false }, 150)\n})()')]), 'reload: no page_view after accepting and reloading', 'reload: the page asks again after accepting', 'reload: the page asks again after declining'),
  'reload: page_view counted twice': async () => has(await copy([js("if (saved() === 'yes') start()", "if (saved() === 'yes') { start(); gtag('event', 'page_view') }")]), 'reload: page_view was sent 2 times to G-EXAMPLE123 after accepting and reloading'),
  'reload: a no that counts as a choice for measuring': async () => has(await copy([js("if (saved() === 'yes') start()", 'if (saved()) start()')]), 'reload: 2 measuring request(s) after declining and reloading'),
  'decline: a no that starts the tag': async () => has(await copy([js('else stop()\n  }', 'else start()\n  }')]), 'measuring request(s) after declining: page_view, demo_start'),
  'decline: only an event goes out, in the same tab or in the next one': async () => {
    const leak = (when) => js('if (on) gtag(', `if (${when}) fetch(\`${COLLECT}&en=\${name}\`, { mode: 'no-cors' })\n    if (on) gtag(`)
    has(await copy([js('let on = false', 'let on = false, declined = false'), js('else stop()\n  }', 'else { declined = true; stop() }\n  }'), leak('declined')]), 'decline: 3 measuring request(s) after declining: demo_start, size_choose, guide_open')
    has(await copy([js('let on = false', "let on = false\n  const declined = saved() === 'no'"), leak('declined')]), 'decline: 3 measuring request(s) after declining: demo_start, size_choose, guide_open')
  },
  'decline: a request while the page closes': async () => has(await copy([js("if (saved() === 'yes') start()", `addEventListener('pagehide', () => { if (saved() === 'no') navigator.sendBeacon('${COLLECT}&en=bye') })\n  if (saved() === 'yes') start()`)]), 'reload: a connection to www.google-analytics.com after declining and reloading, sent while a page closed', 'withdrawal: a connection to www.google-analytics.com after withdrawing'),
  'withdrawal: a no that stops nothing': async () => has(await copy([js('if (on) location.reload()', ''), js('window[`ga-disable-${ID}`] = true', '')]), 'withdrawal: 3 measuring request(s) after withdrawing: demo_start, size_choose, guide_open'),
  'withdrawal: cookies that stay': async () => hasOnly(await copy([js('Max-Age=0', 'Max-Age=99')]), 'decline: measuring cookies after declining: _ga, _ga_EXAMPLE123', 'reload: measuring cookies after declining and reloading: _ga, _ga_EXAMPLE123', 'withdrawal: measuring cookies after withdrawing: _ga, _ga_EXAMPLE123'),
  'events: a wrong name': async () => hasOnly(await copy([js("track('demo_start')", "track('demo_strat')")]), 'events: demo_start: tried, never seen', 'events: demo_strat: sent, but not in the plan'),
  'events: a duplicate': async () => hasOnly(await copy([js("track('demo_start')", "(track('demo_start'), track('demo_start'))")]), 'events: one try of demo_start sent demo_start to G-EXAMPLE123 2 times'),
  'events: wired, but no page has the control': async () => hasOnly(await copy([['index.html', '<a href="guide.html">Guide</a>', 'Guide']]), 'events: guide_open: no page has its control (click a[href="guide.html"])'),
  'events: a control that cannot be pressed': async () => has(await copy([['index.html', '<button id="demo">', '<button id="demo" hidden>']]), 'events: demo_start: could not be tried'),
  'events: a parameter outside the plan, and another stream': async () => has(await copy([js('{ size: event.target.value }', '{ size: event.target.value, mail: 1 }'), js("const ID = 'G-EXAMPLE123'", "const ID = 'G-OTHER12345'")]), 'events: size_choose: carries mail, which the plan does not allow', 'requests: events go to G-OTHER12345, the plan says G-EXAMPLE123'),
  'events: a form that leads away': async () => hasOnly(await copy([['index.html', '<button id="demo">Try the demo</button>', '<form action="guide.html"><button id="demo">Try the demo</button></form>'], js("track('demo_start'))", "setTimeout(() => track('demo_start'), 50))")])),
  'events: a link that leads away': async () => hasOnly(await copy([js("track('guide_open')", "setTimeout(() => track('guide_open'), 50)")])),
  'the query of the address goes out': async () => has(await copy([js('page_location: location.origin + location.pathname, ', '')]), 'requests: the query of the page address goes out (in dl)'),
  'a site without a question: the states are not applicable': async () => {
    const result = await copy([['index.html', '<script src="analytics.js" defer></script>', '']], (p) => { p.consent = null; p.measurementId = null; p.pages = ['./']; p.events = [] ; p.questions = [] })
    hasOnly(result)
    for (const title of ['Accept', 'Reload after accepting', 'Decline', 'Reload after declining', 'Withdrawal']) assert.ok(result.out.includes(`| ${title} | not applicable: the plan names no consent control |`), title)
    assert.ok(result.out.includes('| Reload | nothing |'))
  },
  'a container: said to be unknown': async () => {
    const result = await copy([js("script.src = `https://www.googletagmanager.com/gtag/js?id=${ID}`", "script.src = 'https://www.googletagmanager.com/gtm.js?id=GTM-ABC123'")])
    has(result, 'accept: no page_view')
    assert.ok(result.out.includes('- https://www.googletagmanager.com/gtm.js?id=GTM-ABC123: a container; what it would send is not known here'))
  },
  'other hosts are stopped and listed': async () => {
    const result = await copy([['index.html', '<h1>', '<img src="https://pixel.example/p.gif"><script>fetch("https://api.example/x", { method: "POST" })</script><h1>']])
    hasOnly(result)
    assert.match(result.out, /- stopped, not for measuring: GET https:\/\/pixel\.example \(\d+\)/)
    assert.match(result.out, /- stopped, not for measuring: POST https:\/\/api\.example \(\d+\)/)
  },
  'from the network: only this site is reached, and only to read': async () => {
    const seen = []
    const result = await served([['index.html', '<h1>', '<script>fetch("save", { method: "POST" })</script><h1>']], [], (name, request) => { seen.push(`${request.method} ${name}`); return false })
    hasOnly(result)
    assert.ok(seen.includes('GET index.html') && !seen.some((s) => s.startsWith('POST')), seen.join())
    assert.match(result.out, /- \d+ files came from the site/)
    assert.match(result.out, /- stopped, not for measuring: POST http:\/\/localhost:\d+/)
  },
  'from the network: a slow page is waited for': async () => {
    let first = true
    hasOnly(await served([], [], (name, request, reply) => {
      if (!first || name !== 'index.html') return false
      first = false
      return setTimeout(() => reply.writeHead(302, { location: 'index.html' }).end(), 3400)
    }))
  },
  'from the network: a service worker cannot hide a request': async () => has(await served([
    js('if (on) gtag(', `if (saved() === 'no' && !window.dataLayer) fetch(\`${COLLECT}&en=\${name}\`, { mode: 'no-cors' })\n    if (on) gtag(`),
    js("if (saved() === 'yes') start()", "navigator.serviceWorker?.register('worker.js')\n  if (saved() === 'yes') start()"),
  ], [], (name, request, reply) => name === 'worker.js' && reply.writeHead(200, { 'content-type': 'text/javascript' }).end("onactivate = (e) => e.waitUntil(clients.claim()); oninstall = () => skipWaiting(); onfetch = (e) => { if (/collect/.test(e.request.url)) e.respondWith(new Response('')) }")), 'decline: 6 measuring request(s) after declining: demo_start (2 times)'),
  'from the network: a site that measures through its own host is refused': async () => {
    const result = await served([js('if (on) gtag(', "if (on) fetch('g/collect?v=2&tid=G-EXAMPLE123&en=own')\n    if (on) gtag(")], [])
    assert.equal(result.status, 2)
    assert.match(result.err, /measures through a host that this browser may reach\. Use --from/)
  },
  'an allowed host never gets a measuring request': async () => {
    const result = await copy([], undefined, ['--allow', 'www.google-analytics.com'])
    assert.equal(result.status, 2)
    assert.match(result.err, /www\.google-analytics\.com\/g\/collect measures through a host/)
  },
  'the second wall: nothing reaches another host, whatever the page tries': async () => {
    let reached = 0
    const outside = net.createServer((socket) => { reached++; socket.destroy() })
    await new Promise((ready) => outside.listen(0, '127.0.0.1', ready))
    const page = [['index.html', '<h1>', `<script>new WebSocket('ws://127.0.0.1:${outside.address().port}/')</script><h1>`]]
    hasOnly(await copy(page))
    assert.equal(reached, 0)
    await copy(page, undefined, ['--allow', '127.0.0.1'])
    assert.ok(reached > 0, 'the control did not get through, so this case shows nothing')
    outside.close()
  },
  'what it cannot judge ends with 2': async () => {
    for (const [args, say] of [[['--from', '/no/such/folder'], 'no such folder'], [['--wait', 'long'], '--wait is a number'], [['--other', 'x'], 'usage'], [['--library', '/no/such/file'], 'no such file'],
      [['--library', path.join(here, '../examples/site/guide.html')], 'not a library that Google made'], [['--playwright', here], 'unverified: no Playwright']]) {
      const result = await site([], (folder) => run(folder, args[0] === '--from' ? args : ['--from', folder, ...args]))
      assert.equal(result.status, 2, args.join(' '))
      assert.ok(result.err.includes(say), `${say} is not in: ${result.err}`)
    }
    const gone = await copy([], (p) => { p.pages = ['gone.html'] })
    assert.deepEqual([gone.status, /gone\.html.*: 404/.test(gone.err)], [2, true], gone.err)
    const button = await copy([], (p) => { p.consent.accept = ['#not-there'] })
    assert.deepEqual([button.status, /could not judge: .*[\s\S]*#not-there/.test(button.err)], [2, true], button.err)
  },
}

const names = Object.keys(cases).filter((name) => name.includes(only))
if (!names.length) { console.error(`no case with "${only}"`); process.exit(2) }
let failed = 0
const queue = [...names]
await Promise.all(Array.from({ length: 4 }, async () => {
  while (queue.length) {
    const name = queue.shift(), start = Date.now()
    try { await cases[name](); console.log(`ok   ${name} (${((Date.now() - start) / 1000).toFixed(1)} s)`) } catch (e) { failed++; console.log(`FAIL ${name}\n     ${e.message.replaceAll('\n', '\n     ')}`) }
  }
}))
console.log(`${names.length - failed} of ${names.length} cases hold`)
process.exitCode = failed ? 1 : 0
