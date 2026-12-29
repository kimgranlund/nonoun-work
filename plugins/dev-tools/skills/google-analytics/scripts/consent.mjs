#!/usr/bin/env node
// Does the site measure only after a yes? Opens its pages in a real browser and stops every request that leaves the site.
//   node consent.mjs <plan.json> --playwright <project> --library <gtag.js> [--from <folder>] [--allow <host>]... [--wait <ms>]
//   --playwright  a folder whose node_modules hold Playwright and its Chromium
//   --library     Google's library, saved once for a made-up ID: curl -o gtag.js "https://www.googletagmanager.com/gtag/js?id=G-0000000000"
//   --from        serve the site from this folder instead of the network
//   --allow       a host the page needs to work, such as the one its framework comes from; never for measuring
//   --wait        how long to wait for requests (6000; Google's library collects events for about 5 seconds)
// Ends with 0, with 1 for findings, with 2 when it could not judge.
import { existsSync, readFileSync, statSync } from 'node:fs'
import { createRequire } from 'node:module'
import { createServer } from 'node:net'
import path from 'node:path'
import { parseArgs } from 'node:util'
import { hostIn, isMeasuring, isMeasuringCookie, judge, MARK, readHits } from './judge.mjs'
import { readPlan, stop } from './plan.mjs'

const TYPES = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', png: 'image/png', webmanifest: 'application/manifest+json' }

function options() {
  try {
    const { values, positionals } = parseArgs({ allowPositionals: true, options: {
      playwright: { type: 'string' }, library: { type: 'string' }, from: { type: 'string' }, allow: { type: 'string', multiple: true, default: [] }, wait: { type: 'string', default: '6000' } } })
    if (positionals.length !== 1 || !values.playwright || !values.library || !/^\d+$/.test(values.wait)) throw new Error('a plan, --playwright and --library are needed, and --wait is a number')
    return { ...values, plan: positionals[0], wait: Number(values.wait) }
  } catch (e) { stop(`${e.message}\nusage: node consent.mjs <plan.json> --playwright <project> --library <gtag.js> [--from <folder>] [--allow <host>]... [--wait <ms>]`) }
}

function loadChromium(project) {
  const { resolve } = createRequire(path.resolve(project, 'package.json'))
  for (const name of ['playwright', 'playwright-core']) {
    try {
      const { chromium } = createRequire(import.meta.url)(resolve(name))
      if (existsSync(chromium.executablePath())) return chromium
      stop(`unverified: the Chromium of ${name} in ${project} is not installed`)
    } catch (e) { if (e.code !== 'MODULE_NOT_FOUND') throw e }
  }
  stop(`unverified: no Playwright in ${project}`)
}

const args = options()
const plan = readPlan(args.plan)
const site = new URL(plan.site)
if (args.from && !statSync(args.from, { throwIfNoEntry: false })?.isDirectory()) stop(`${args.from}: no such folder`)
if (!existsSync(args.library)) stop(`${args.library}: no such file; its curl command is at the top of ${path.basename(process.argv[1])}`)
const library = readFileSync(args.library, 'utf8')
const madeUp = library.match(/\bG-[A-Z0-9]{6,}\b/)?.[0]
if (!madeUp) stop(`${args.library}: not a library that Google made for a G- ID`)
const chromium = loadChromium(args.playwright)

// Two walls. Playwright does not see a request that a page sends while it closes, so for this browser every other host
// is this listener: it notes the host's name and hangs up.
const missed = []
const listener = createServer((socket) => {
  socket.on('error', () => {})
  socket.once('data', (bytes) => { const host = hostIn(bytes.toString('latin1')); if (host) missed.push(host); socket.destroy() })
})
await new Promise((ready) => listener.listen(0, '127.0.0.1', ready))
const reach = args.from ? args.allow : [site.hostname, ...args.allow]
const browser = await chromium.launch({ args: [`--host-resolver-rules=${[`MAP * 127.0.0.1:${listener.address().port}`, ...reach.map((h) => `EXCLUDE ${h}`)].join(', ')}`] })

const stopped = new Map(), notes = new Set()
let loaded = 0

// A closing tab may still send. That must not count for the next state.
const calm = () => new Promise((done) => setTimeout(done, 500))

async function visitor() {
  const context = await browser.newContext({ serviceWorkers: 'block' })
  context.setDefaultTimeout(3000)
  context.setDefaultNavigationTimeout(30000)
  // A site may keep its tag away from automated browsers. Without this the test would pass because nothing ran.
  await context.addInitScript(() => Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false }))
  const requests = []
  await context.route('**/*', async (route) => {
    const request = route.request(), url = new URL(request.url())
    if (isMeasuring(url.href)) {
      if (reach.includes(url.hostname)) stop(`could not judge: ${url.href.split('?')[0]} measures through a host that this browser may reach. Use --from with a copy of the site.`)
      let page = null
      try { page = request.frame().page() } catch { /* the page is gone */ }
      requests.push({ url: url.href, body: request.postData(), page })
      const id = url.searchParams.get('id')
      if (url.pathname.endsWith('/gtag/js') && id?.startsWith('G-')) return route.fulfill({ contentType: 'text/javascript', body: library.replaceAll(madeUp, id) })
      if (/\.js$|\/js$/.test(url.pathname)) notes.add(`${url.origin}${url.pathname}?id=${id}: a container; what it would send is not known here`)
      return route.fulfill({ status: 204 })
    }
    const own = url.origin === site.origin
    if (own && args.from) return serve(route, url)
    if ((own || args.allow.includes(url.hostname)) && request.method() === 'GET') { loaded++; return route.continue() }
    stopped.set(`${request.method()} ${url.origin}`, (stopped.get(`${request.method()} ${url.origin}`) ?? 0) + 1)
    return request.isNavigationRequest() ? route.fulfill({ status: 204 }) : route.abort()
  })
  const open = async (page) => {
    const tab = await context.newPage(), url = new URL(page, site)
    url.searchParams.set('check', MARK)
    const answer = await tab.goto(url.href).catch((e) => stop(`${url.href}: ${e.message.split('\n')[0]}`))
    if (!answer?.ok()) stop(`${url.href}: ${answer?.status()}`)
    return tab
  }
  const cookies = async () => (await context.cookies()).filter((c) => isMeasuringCookie(c.name)).map(({ name, domain, path }) => ({ name, domain, path }))
  // What was sent while `act` ran and in the time after it.
  const watch = async (act) => {
    const from = requests.length, fromMissed = missed.length
    const more = await act()
    await new Promise((done) => setTimeout(done, args.wait))
    return { requests: requests.slice(from), missed: missed.slice(fromMissed), cookies: await cookies(), ...more }
  }
  return { open, watch, close: () => context.close().then(calm) }
}

function serve(route, url) {
  const inside = url.pathname.startsWith(site.pathname) ? decodeURIComponent(url.pathname.slice(site.pathname.length)) : null
  const file = inside === null ? null : path.join(args.from, inside.endsWith('/') || inside === '' ? `${inside}index.html` : inside)
  if (!file || !statSync(file, { throwIfNoEntry: false })?.isFile()) return route.fulfill({ status: 404 })
  return route.fulfill({ body: readFileSync(file), contentType: TYPES[path.extname(file).slice(1)] ?? 'application/octet-stream' })
}

const press = async (tab, selectors) => { for (const s of selectors) await tab.locator(s).first().click() }
const shows = (tab, selector) => tab.locator(selector).first().isVisible()
// Asked again? Not when the choice only opens from the settings, which stay on the page.
const asks = async (tab) => plan.consent.accept[0] !== plan.consent.withdraw[0] && await shows(tab, plan.consent.accept[0])

// Opens every page once, before any choice, and looks up on which ones each event has its control. The first page stays open.
const at = new Map(plan.events.map((e) => [e.name, []]))
async function everyPage(who) {
  for (const page of plan.pages) {
    const one = await who.open(page)
    tab ??= one
    for (const e of plan.events) if (await one.locator(e.steps[0].replace(/^\S+ /, '')).count()) at.get(e.name).push(page)
  }
}

// Links and forms do not lead away, so that the request of the click can still be read.
const stay = (tab) => tab.evaluate(() => {
  addEventListener('click', (e) => { if (e.composedPath().some((n) => n.localName === 'a')) e.preventDefault() })
  addEventListener('submit', (e) => e.preventDefault())
})

// Returns what went wrong, or null.
async function perform(tab, event) {
  try {
    for (const step of event.steps) {
      const [, act, selector] = step.match(/^(\S+) ([\s\S]+)$/), target = tab.locator(selector).first()
      if (act === 'click') await target.click()
      else await target.dispatchEvent(act)
    }
    return null
  } catch (e) { return e.message.split('\n')[0] }
}

// In the tab where the choice was just made: a page that stops measuring only from its next load is caught here.
async function tryHere(tab) {
  await calm() // some sites load themselves again after a no
  await stay(tab)
  for (const event of plan.events) if (at.get(event.name).includes(plan.pages[0])) await perform(tab, event)
}

// Each event in a new tab of its own, on the first page that has its control.
async function tryEvents(who, staying) {
  const tries = []
  for (const event of plan.events) {
    const pages = at.get(event.name), one = { name: event.name, pages: pages.length, problem: null, tab: null }
    tries.push(one)
    if (!pages.length) continue
    one.tab = await who.open(pages[0])
    if (staying) await stay(one.tab)
    one.problem = await perform(one.tab, event)
  }
  return tries
}
const closeTabs = (tries) => Promise.all(tries.map((t) => t.tab?.close())).then(calm)

const states = {}
let events, tab
const tried = (list) => `${list.filter((t) => t.tab && !t.problem).length} of ${plan.events.length} events tried`
const during = async (who, name, act, { events = false, after } = {}) => {
  let tries = []
  states[name] = await who.watch(async () => {
    await act()
    if (events) tries = await tryEvents(who)
    if (after) await after()
    return events ? { tried: tried(tries) } : {}
  })
  await closeTabs(tries)
}

try {
  const undecided = await visitor()
  await during(undecided, 'first', () => everyPage(undecided), { events: plan.consent !== null })
  for (const selector of plan.consent ? [plan.consent.accept[0], plan.consent.decline[0]] : [])
    if (!await shows(tab, selector)) stop(`could not judge: before any choice ${plan.pages[0]} does not show ${selector}`)
  if (!plan.consent) await during(undecided, 'reloadAccepted', () => tab.reload())

  const yes = plan.consent ? await visitor() : undecided
  if (plan.consent) {
    await undecided.close()
    tab = await yes.open(plan.pages[0])
    await during(yes, 'accept', () => press(tab, plan.consent.accept))
    await during(yes, 'reloadAccepted', () => tab.reload())
    states.reloadAccepted.asks = await asks(tab)
  }
  const run = await yes.watch(async () => ({ tries: await tryEvents(yes, true) }))
  events = run.tries.map(({ tab: own, ...t }) => ({ ...t, missed: run.missed, requests: own ? run.requests.filter((r) => r.page === own) : [] }))
  await closeTabs(run.tries)

  if (plan.consent) {
    await during(yes, 'withdraw', async () => { await press(tab, plan.consent.withdraw); await tryHere(tab) }, { events: true, after: () => tab.reload() })
    await yes.close()
    const no = await visitor()
    tab = await no.open(plan.pages[0])
    await during(no, 'decline', async () => { await press(tab, plan.consent.decline); await tryHere(tab) }, { events: true })
    await during(no, 'reloadDeclined', () => tab.reload())
    states.reloadDeclined.asks = await asks(tab)
  }

  const findings = judge({ states, events }, plan)
  report(findings)
  process.exitCode = findings.length ? 1 : 0
} catch (e) {
  console.error(`could not judge: ${e.message}`)
  process.exitCode = 2
} finally { await browser.close(); listener.close() }

function report(findings) {
  const say = (line) => console.log(line)
  const sent = (part) => {
    const all = part.requests.flatMap(readHits).map((h) => h.name)
    return [...new Set(all)].map((n) => `${n} ${all.filter((x) => x === n).length}`).join(', ') || (part.requests.length ? 'the tag only' : part.missed.length ? 'something unread' : 'nothing')
  }
  const row = (title, part) => say(`| ${title} | ${part ? sent(part) : 'not applicable: the plan names no consent control'} | ${part?.cookies.map((c) => `${c.name} (${c.domain}${c.path})`).join(', ') || 'none'} | ${part?.tried ?? ''} |`)
  say(`# Consent and events of ${plan.site}\n`)
  say('| State | Sent (stopped here) | Measuring cookies | Events |\n|---|---|---|---|')
  row('First load, no choice', states.first)
  row('Accept', states.accept)
  row('Reload after accepting', plan.consent ? states.reloadAccepted : null)
  row('Decline', states.decline)
  row('Reload after declining', states.reloadDeclined)
  row('Withdrawal', states.withdraw)
  if (!plan.consent) row('Reload', states.reloadAccepted)
  say(`\n## Events, each tried once${plan.consent ? ' after accepting' : ''}\n\n| Event | Pages with its control | Sent | Parameters |\n|---|---|---|---|`)
  for (const e of events) {
    const own = e.requests.flatMap(readHits).filter((h) => h.name === e.name)
    say(`| ${e.name} | ${at.get(e.name).join(', ') || 'none'} | ${e.problem ? 'could not be tried' : own.length} | ${own.flatMap((h) => Object.entries(h.params).map(([k, v]) => `${k}=${v}`)).join(', ') || 'none'} |`)
  }
  say('\n## Findings')
  for (const f of findings) say(`- FOUND ${f.state}: ${f.what}`)
  if (!findings.length) say('- nothing')
  say('\n## Not looked at')
  for (const n of notes) say(`- ${n}`)
  say('- what the stream adds by itself (enhanced measurement), and every report: behind a login')
  say(`- ${args.from ? 'the public pages: the site came from a folder' : `${loaded} files came from the site and the allowed hosts`}`)
  for (const [to, n] of stopped) say(`- stopped, not for measuring: ${to} (${n})`)
}
