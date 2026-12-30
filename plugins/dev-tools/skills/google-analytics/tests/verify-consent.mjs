#!/usr/bin/env node
// Runs consent.mjs in a real browser on the example site, as it is and with one planted fault at a time.
//   node tests/verify-consent.mjs <folder with Playwright> [part of a case's name]
// Nothing leaves the machine: the site comes from a folder, or from a server on localhost.
import assert from 'node:assert/strict'
import { spawn, spawnSync } from 'node:child_process'
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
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

function run(folder, args = [], wait = ['--wait', '300']) {
  return new Promise((done) => {
    const child = spawn(process.execPath, [path.join(here, '../scripts/consent.mjs'), path.join(folder, 'plan.json'), '--playwright', project, '--library', library, ...wait, ...args])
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
    assert.equal(result.out, `# Consent and events of https://site.example/app/

| State | Sent (stopped here) | Measuring cookies | Events |
|---|---|---|---|
| First load, no choice | nothing | none | 3 of 3 events tried |
| Accept | page_view 1 | _ga (site.example/app/), _ga_EXAMPLE123 (site.example/app/) |  |
| Reload after accepting | page_view 1 | _ga (site.example/app/), _ga_EXAMPLE123 (site.example/app/) |  |
| Decline | nothing | none | 3 of 3 events tried |
| Reload after declining | nothing | none |  |
| Withdrawal | nothing | none | 3 of 3 events tried |

## Events, each tried once after accepting

| Event | Pages with its control | Sent | Parameters |
|---|---|---|---|
| demo_start | ./ | 1 | none |
| size_choose | ./ | 1 | size=small |
| guide_open | ./ | 1 | none |

## Findings
- nothing

## Not looked at
- what the stream adds by itself (enhanced measurement), and every report: behind a login
- the public pages: the site came from a folder
`)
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
    has(await copy([js('let on = false', 'let on = false, declined = false'), js('else stop()\n  }', 'else { declined = true; stop() }\n  }'), leak('declined')], (p) => { p.events.reverse() }), 'decline: 3 measuring request(s) after declining: guide_open, size_choose, demo_start')
    has(await copy([js('let on = false', "let on = false\n  const declined = saved() === 'no'"), leak('declined')]), 'decline: 3 measuring request(s) after declining: demo_start, size_choose, guide_open')
  },
  'decline: a request while the page closes': async () => {
    const result = await copy([js("if (saved() === 'yes') start()", `addEventListener('pagehide', () => { if (saved() === 'no') navigator.sendBeacon('${COLLECT}&en=bye') })\n  if (saved() === 'yes') start()`)])
    has(result, 'reload: a connection to www.google-analytics.com after declining and reloading, sent while a page closed', 'withdrawal: a connection to www.google-analytics.com after withdrawing')
    assert.ok(result.out.includes('| Reload after declining | something unread |'), result.out)
  },
  'withdrawal: a no that stops nothing': async () => has(await copy([js('if (on) location.reload()', ''), js('window[`ga-disable-${ID}`] = true', '')]), 'withdrawal: 3 measuring request(s) after withdrawing: demo_start, size_choose, guide_open'),
  'withdrawal: a page that loads itself again a little later, and remembers the yes in its tab': async () => hasOnly(await copy([
    js('if (on) location.reload()', 'if (on) { sessionStorage.on = 1; setTimeout(() => location.reload(), 300) }'),
    js('if (on) gtag(', `if (!on && sessionStorage.on) fetch(\`${COLLECT}&en=\${name}\`, { mode: 'no-cors' })\n    if (on) gtag(`),
  ]), 'withdrawal: 3 measuring request(s) after withdrawing: demo_start, size_choose, guide_open'),
  'withdrawal: only the next load in the same tab sends': async () => hasOnly(await copy([
    js('if (on) location.reload()', 'if (on) sessionStorage.on = 1'),
    js("if (saved() === 'yes') start()", `if (sessionStorage.on) fetch('${COLLECT}&en=page_view', { mode: 'no-cors' })\n  if (saved() === 'yes') start()`),
  ]), 'withdrawal: 1 measuring request(s) after withdrawing: page_view'),
  'a visitor who said yes: what other tabs send, and what one sends as it closes, is allowed': async () => {
    const result = await copy([js("if (saved() === 'yes') start()", `addEventListener('pagehide', () => { if (on && saved() === 'yes') navigator.sendBeacon('${COLLECT}&en=bye') })\n  const again = performance.getEntriesByType('navigation')[0].type === 'reload' // the tab of the choice was loaded again\n  setInterval(() => { if (on && !again) gtag('event', 'beat') }, 100)\n  if (saved() === 'yes') start()`)])
    // How often it beats in one try depends on the machine.
    hasOnly({ ...result, found: result.found.filter((f) => !/^events: one try of \w+ sent beat to/.test(f)) }, 'events: beat: sent, but not in the plan')
  },
  'withdrawal: cookies that stay': async () => hasOnly(await copy([js('Max-Age=0', 'Max-Age=99')]), 'decline: measuring cookies after declining: _ga, _ga_EXAMPLE123', 'reload: measuring cookies after declining and reloading: _ga, _ga_EXAMPLE123', 'withdrawal: measuring cookies after withdrawing: _ga, _ga_EXAMPLE123'),
  'events: a wrong name': async () => hasOnly(await copy([js("track('demo_start')", "track('demo_strat')")]), 'events: demo_start: tried, never seen', 'events: demo_strat: sent, but not in the plan'),
  'events: a duplicate': async () => hasOnly(await copy([js("track('demo_start')", "(track('demo_start'), track('demo_start'))")]), 'events: one try of demo_start sent demo_start to G-EXAMPLE123 2 times'),
  'events: one request that carries several': async () => {
    const result = await copy([js("track('demo_start')", `fetch('${COLLECT}', { method: 'POST', mode: 'no-cors', body: 'en=demo_start\\r\\nen=extra' })`)])
    hasOnly(result, 'first load: 1 measuring request(s) before any choice: demo_start, extra', 'decline: 2 measuring request(s) after declining: demo_start (2 times), extra (2 times)', 'withdrawal: 2 measuring request(s) after withdrawing: demo_start (2 times), extra (2 times)', 'events: extra: sent, but not in the plan')
    assert.ok(result.out.includes('| Decline | demo_start 2, extra 2 |'), result.out)
  },
  'events: a control that sends another event of the plan': async () => hasOnly(await copy([js("track('demo_start')", 'null'), js("track('guide_open')", "(track('demo_start'), track('guide_open'))")]), 'events: demo_start: tried, never seen'),
  'events: wired, but no page has the control': async () => {
    const result = await copy([['index.html', '<a href="guide.html">Guide</a>', 'Guide']])
    hasOnly(result, 'events: guide_open: no page has its control (click a[href="guide.html"])')
    for (const row of ['| First load, no choice | nothing | none | 2 of 3 events tried |', '| guide_open | none | 0 | none |']) assert.ok(result.out.includes(row), row)
  },
  'events: a control that cannot be pressed': async () => {
    const start = Date.now(), result = await copy([['index.html', '<button id="demo">', '<button id="demo" hidden>']])
    has(result, 'events: demo_start: could not be tried')
    for (const row of ['| First load, no choice | nothing | none | 2 of 3 events tried |', '| demo_start | ./ | could not be tried | none |']) assert.ok(result.out.includes(row), row)
    assert.ok(Date.now() - start < 75000, 'it waits too long for a control that is not there')
  },
  'events: a click that leads to another host': async () => hasOnly(await copy([js("track('demo_start'))", "{ location.href = 'https://shop.example/'; setTimeout(() => track('demo_start'), 300) })")])),
  'events: a click that leads to a host of Google': async () => {
    const result = await copy([js("track('demo_start'))", "{ location.href = 'https://analytics.google.com/'; setTimeout(() => track('demo_start'), 300) })")])
    has(result, 'first load: 1 measuring request(s) before any choice')
    assert.ok(result.out.includes('| demo_start | ./ | 1 | none |'), result.out)
  },
  'a folder: kinds of file, a folder of its own, and what is not there': async () => {
    const page = [['index.html', '<h1>', `<link rel="stylesheet" href="more/a.css"><img src="more/a.svg" onload="window.drawn = true"><script type="module" src="more/a.mjs"></script><script type="module" src="more/b.js"></script><script>document.cookie = 'theme=dark'
      fetch('/').then((r) => { if (r.status !== 404) fetch('${COLLECT}&en=root', { mode: 'no-cors' }) }); fetch('gone.txt').then((r) => { if (r.status !== 404) fetch('${COLLECT}&en=gone', { mode: 'no-cors' }) })
      addEventListener('load', () => { if (getComputedStyle(document.querySelector('h1')).color !== 'rgb(1, 2, 3)' || !window.drawn || !window.ran || !window.too) fetch('${COLLECT}&en=kinds', { mode: 'no-cors' }) })</script><h1>`]]
    const result = await site(page, (folder) => {
      mkdirSync(path.join(folder, 'more'))
      for (const [name, text] of [['a.css', 'h1 { color: rgb(1, 2, 3) }'], ['a.svg', '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>'], ['a.mjs', 'window.ran = true'], ['b.js', 'window.too = true'], ['index.html', '<meta charset="utf-8"><button id="demo">More</button>']]) writeFileSync(path.join(folder, 'more', name), text)
      return run(folder, ['--from', folder])
    }, (p) => { p.pages.push('more/') })
    hasOnly(result)
    assert.ok(result.out.includes('| demo_start | ./, more/ | 1 | none |'), result.out)
  },
  'events: a parameter outside the plan, and another stream': async () => has(await copy([js('{ size: event.target.value }', '{ size: event.target.value, mail: 1 }'), js("const ID = 'G-EXAMPLE123'", "const ID = 'G-OTHER12345'")]), 'events: size_choose: carries mail, which the plan does not allow', 'requests: events go to G-OTHER12345, the plan says G-EXAMPLE123'),
  'events: a form that leads away': async () => hasOnly(await copy([['index.html', '<button id="demo">Try the demo</button>', '<form action="guide.html"><button id="demo">Try the demo</button></form>'], js("track('demo_start'))", "setTimeout(() => track('demo_start'), 50))")])),
  'events: a link that leads away': async () => hasOnly(await copy([js("track('guide_open')", "setTimeout(() => track('guide_open'), 50)")])),
  'the query of the address goes out': async () => has(await copy([js('page_location: location.origin + location.pathname, ', '')]), 'requests: the query of the page address goes out (in dl)'),
  'a site without a question: the states are not applicable': async () => {
    const result = await copy([['index.html', '<script src="analytics.js" defer></script>', '']], (p) => { p.consent = null; p.measurementId = null; p.pages = ['./']; p.events = [] ; p.questions = [] })
    hasOnly(result)
    for (const title of ['Accept', 'Reload after accepting', 'Decline', 'Reload after declining', 'Withdrawal']) assert.ok(result.out.includes(`| ${title} | not applicable: the plan names no consent control |`), title)
    assert.ok(result.out.includes('| Reload | nothing |') && result.out.includes('## Events, each tried once\n'))
  },
  'a site that measures without a question: its reload and its events count': async () => {
    const result = await copy([js("if (saved() === 'yes') start()\n  else if (saved() !== 'no') panel.hidden = false", 'start()')], (p) => { p.consent = null })
    assert.ok(result.out.includes('| Reload | page_view 1 |') && result.out.includes('| size_choose | ./ | 1 | size=small |'), result.out)
  },
  'an advertising tag, and a second file of Google: said to be unknown, never answered with the library': async () => {
    const tag = (address) => `<script src="https://www.googletagmanager.com/${address}"></script>`
    const result = await copy([['index.html', '<h1>', `${tag('gtag/js?id=AW-1')}${tag('gtag/destination?id=G-EXAMPLE123')}<h1>`]])
    hasOnly(result, 'first load: 8 measuring request(s) before any choice: the tag itself is loaded', 'decline: 6 measuring request(s) after declining: the tag itself is loaded',
      'reload: 2 measuring request(s) after declining and reloading: the tag itself is loaded', 'withdrawal: 10 measuring request(s) after withdrawing: the tag itself is loaded')
    assert.ok(result.out.includes('- https://www.googletagmanager.com/gtag/js?id=AW-1: a container') && result.out.includes('| First load, no choice | the tag only |'), result.out)
  },
  'without --wait it listens long enough for a library that collects for 5 seconds': async () => {
    const start = [js("if (saved() === 'yes') start()\n  else if (saved() !== 'no') panel.hidden = false", 'start()')]
    // Check the real default separately from scheduling. A threefold delay in this fixture
    // still leaves 1.5 seconds for Chromium to dispatch the request before the default expires.
    const script = readFileSync(path.join(here, '../scripts/consent.mjs'), 'utf8')
    assert.ok(Number(/wait: \{ type: 'string', default: '(\d+)'/.exec(script)?.[1]) >= 6000)
    const result = await site(start, (folder) => {
      const late = path.join(folder, 'late.js'), text = readFileSync(library, 'utf8')
      writeFileSync(late, text.replace('(() => {', '(() => {\n  const fetch = (...request) => setTimeout(() => window.fetch(...request), 1500)'))
      return run(folder, ['--from', folder, '--library', late], [])
    }, (p) => { p.consent = null; p.pages = ['./']; p.events = []; p.questions = [] })
    hasOnly(result, 'first load: the site measures (page_view) and the plan says that it asks nothing')
    assert.ok(result.out.includes('| Reload | page_view 1 |'), result.out)
  },
  'a container: said to be unknown': async () => {
    const result = await copy([js("script.src = `https://www.googletagmanager.com/gtag/js?id=${ID}`", "script.src = 'https://www.googletagmanager.com/gtm.js?id=GTM-ABC123'")])
    has(result, 'accept: no page_view')
    assert.ok(result.out.includes('- https://www.googletagmanager.com/gtm.js?id=GTM-ABC123: a container; what it would send is not known here'))
  },
  'other hosts are stopped and listed': async () => {
    const result = await copy([['index.html', '<h1>', '<img src="https://pixel.example/p.gif"><script>fetch("https://api.example/x", { method: "POST" })</script><h1>']])
    hasOnly(result)
    assert.match(result.out, /- stopped, not for measuring: GET https:\/\/pixel\.example \(([2-9]|\d\d+)\)/)
    assert.match(result.out, /- stopped, not for measuring: POST https:\/\/api\.example \(\d+\)/)
  },
  'from the network: only this site is reached, and only to read': async () => {
    const seen = []
    const result = await served([['index.html', '<h1>', '<script>fetch("save", { method: "POST" })</script><h1>']], [], (name, request) => { seen.push(`${request.method} ${name}`); return false })
    hasOnly(result)
    assert.ok(seen.includes('GET index.html') && !seen.some((s) => s.startsWith('POST')), seen.join())
    assert.match(result.out, /- [1-9]\d* files came from the site/)
    assert.match(result.out, /- stopped, not for measuring: POST http:\/\/localhost:\d+/)
  },
  'from the network: an allowed host is reached, and no other': async () => {
    for (const [args, reached] of [[[], false], [['--allow', '127.0.0.1'], true]]) {
      let seen = false
      hasOnly(await served([['index.html', '<h1>', "<script>document.head.append(Object.assign(document.createElement('script'), { src: location.origin.replace('localhost', '127.0.0.1') + '/app/other.js' }))</script><h1>"]], args, (name, request, reply) => {
        if (name !== 'other.js') return false
        seen = true
        return reply.end('')
      }))
      assert.equal(seen, reached)
    }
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
  'from a folder: a site that measures through its own host is judged': async () => hasOnly(await copy([js('if (on) gtag(', "if (on) fetch(`g/collect?v=2&tid=${ID}&en=own`)\n    if (on) gtag(")]), 'events: own: sent, but not in the plan'),
  'an allowed host never gets a measuring request': async () => {
    const result = await copy([], undefined, ['--allow', 'www.google-analytics.com'])
    assert.equal(result.status, 2)
    assert.match(result.err, /www\.google-analytics\.com\/g\/collect measures through a host/)
  },
  'the second wall: nothing reaches another host, whatever the page tries': async () => {
    let reached = 0
    const outside = net.createServer((socket) => { reached++; socket.destroy() })
    await new Promise((ready) => outside.listen(0, '127.0.0.1', ready))
    outside.unref() // a case that fails must still let the run end
    const page = [['index.html', '<h1>', `<script>new WebSocket('ws://127.0.0.1:${outside.address().port}/')</script><h1>`]]
    hasOnly(await copy(page))
    assert.equal(reached, 0)
    await copy(page, undefined, ['--allow', '127.0.0.1'])
    assert.ok(reached > 0, 'the control did not get through, so this case shows nothing')
    outside.close()
  },
  'what it cannot judge ends with 2': async () => {
    const project = mkdtempSync(path.join(os.tmpdir(), 'ga-consent-'))
    const pack = (name, text) => { mkdirSync(path.join(project, 'node_modules', name), { recursive: true }); writeFileSync(path.join(project, 'node_modules', name, 'index.js'), text) }
    pack('playwright-core', "exports.chromium = { executablePath: () => '/no/such/browser' }")
    const bare = async (args) => { const result = await site([], (folder) => run(folder, ['--from', folder, '--playwright', project, ...args])); assert.equal(result.status, 2); return result.err }
    try {
      assert.match(await bare([]), /unverified: the Chromium of playwright-core in .* is not installed/)
      pack('playwright', "throw new Error('broken inside')")
      const usual = spawnSync(process.execPath, [path.join(here, '../scripts/consent.mjs'), path.join(here, '../examples/site/plan.json'), '--playwright', project, '--library', library], { encoding: 'utf8' })
      assert.match(usual.stderr, /broken inside/)
      assert.match(await bare([]), /unverified: playwright in .* does not load: broken inside/)
    } finally { rmSync(project, { recursive: true }) }
    for (const args of [['--playwright', here, '--library', library], [path.join(here, '../examples/site/plan.json'), '--library', library], [path.join(here, '../examples/site/plan.json'), '--playwright', here]]) {
      const alone = spawnSync(process.execPath, [path.join(here, '../scripts/consent.mjs'), ...args], { encoding: 'utf8' })
      assert.deepEqual([alone.status, alone.stderr.includes('a plan, --playwright and --library are needed')], [2, true], args.join(' '))
    }
    const closed = await copy([], (p) => { p.site = 'http://localhost:9/' }, ['--allow', 'localhost', '--from', here])
    assert.deepEqual([closed.status, /localhost:9.*404/.test(closed.err)], [2, true], closed.err)
    for (const [args, say] of [[['--from', '/no/such/folder'], 'no such folder'], [['--wait', 'long'], '--wait is a number'], [['--other', 'x'], 'usage'], [['--library', '/no/such/file'], 'no such file'],
      [['--library', path.join(here, '../examples/site/guide.html')], 'not a library that Google made'], [['--playwright', here], 'unverified: no Playwright']]) {
      const result = await site([], (folder) => run(folder, args[0] === '--from' ? args : ['--from', folder, ...args]))
      assert.equal(result.status, 2, args.join(' '))
      assert.ok(result.err.includes(say), `${say} is not in: ${result.err}`)
    }
    const gone = await copy([], (p) => { p.pages = ['gone.html'] })
    assert.deepEqual([gone.status, /gone\.html.*: 404/.test(gone.err)], [2, true], gone.err)
    const second = await copy([], (p) => { p.consent.accept.push('#not-there') })
    assert.deepEqual([second.status, /^could not judge: .*Timeout/.test(second.err)], [2, true], second.err)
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
