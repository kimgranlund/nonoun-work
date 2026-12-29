// The rules of the consent test. No browser here: consent.mjs only records, this file decides.
import { GOOGLE_NAMES } from './plan.mjs'

export const MARK = 'ga-check-private' // put into the address of every page opened, to see whether it goes out

const HOSTS = /([a-z0-9-]+\.)*(googletagmanager\.com|google-analytics\.com|analytics\.google\.com|doubleclick\.net)/
// The first bytes of a connection name its host, also when the rest is encrypted.
export const hostIn = (bytes) => bytes.match(HOSTS)?.[0] ?? null

// Google's own hosts, and the same paths on a server of the project's own.
export function isMeasuring(address) {
  const url = new URL(address)
  return hostIn(url.hostname) === url.hostname || /\/(g\/collect|gtag\/js|gtm\.js)$/.test(url.pathname)
}

// One request can carry several events, one per line of its body.
export function readHits({ url, body, page }) {
  const query = new URL(url).searchParams
  if (!/\/collect$/.test(new URL(url).pathname)) return []
  const rows = (body ?? '').split('\n').filter((line) => /(^|&)en=/.test(line)).map((line) => new URLSearchParams(line))
  return (rows.length ? rows : [query]).map((row) => {
    const all = new Map([...query, ...row])
    return {
      name: all.get('en') ?? '(no name)', to: all.get('tid') ?? '(no ID)', page,
      params: Object.fromEntries([...all].filter(([k]) => /^epn?\./.test(k)).map(([k, v]) => [k.replace(/^epn?\./, ''), v])),
      leaks: [...all].filter(([, v]) => v.includes(MARK)).map(([k]) => k),
    }
  })
}

export const isMeasuringCookie = (name) => /_g(a|id|at|cl)(_|$)/.test(name)

const count = (list) => list.reduce((map, x) => map.set(x, (map.get(x) ?? 0) + 1), new Map())
const names = (part) => [...count(part.requests.flatMap(readHits).map((h) => h.name))].map(([n, c]) => (c > 1 ? `${n} (${c} times)` : n)).join(', ')

// trace.states: { first, accept, reloadAccepted, decline, reloadDeclined, withdraw }, each { requests, missed, cookies, asks, tried }.
// `missed` holds the hosts of requests that nobody could read, because the page was closing.
// trace.events: [{ name, pages: how many pages have the control, problem, requests, missed }]
export function judge(trace, plan) {
  const found = []
  const say = (state, what) => found.push({ state, what })
  const { states } = trace

  const quiet = (state, part, when) => {
    if (part.requests.length) say(state, `${part.requests.length} measuring request(s) ${when}: ${names(part) || 'the tag itself is loaded'}`)
    if (part.missed.length) say(state, `a connection to ${[...new Set(part.missed)].join(', ')} ${when}, sent while a page closed or opened ahead of time, so its content is not known`)
    if (part.cookies.length) say(state, `measuring cookies ${when}: ${part.cookies.map((c) => c.name).join(', ')}`)
  }
  const once = (state, part, when) => {
    const views = part.requests.flatMap(readHits).filter((h) => h.name === 'page_view')
    if (!views.length) say(state, `no page_view ${when}`)
    for (const [to, n] of count(views.map((h) => h.to))) if (n > 1) say(state, `page_view was sent ${n} times to ${to} ${when}`)
  }

  if (plan.consent) {
    quiet('first load', states.first, 'before any choice')
    if (!states.first.asks) say('first load', 'the page does not offer to accept and to decline')

    once('accept', states.accept, 'after accepting')
    if (states.accept.requests.length && !states.accept.cookies.length) say('accept', 'no measuring cookie, so every page counts as a new visitor')
    for (const c of states.accept.cookies)
      if (c.domain !== plan.consent.cookieDomain || c.path !== plan.consent.cookiePath)
        say('accept', `the cookie ${c.name} is set for ${c.domain}${c.path}, the plan says ${plan.consent.cookieDomain}${plan.consent.cookiePath}`)

    once('reload', states.reloadAccepted, 'after accepting and reloading')
    if (states.reloadAccepted.asks) say('reload', 'the page asks again after accepting')
    quiet('decline', states.decline, 'after declining')
    quiet('reload', states.reloadDeclined, 'after declining and reloading')
    if (states.reloadDeclined.asks) say('reload', 'the page asks again after declining')
    quiet('withdrawal', states.withdraw, 'after withdrawing')
  } else if (states.first.requests.length) {
    say('first load', `the site measures (${names(states.first) || 'the tag is loaded'}) and the plan says that it asks nothing`)
    once('reload', states.reloadAccepted, 'after reloading')
  }

  const planned = new Map(plan.events.map((e) => [e.name, e]))
  const hits = [...Object.values(states).flatMap((s) => s?.requests ?? []), ...trace.events.flatMap((e) => e.requests)].flatMap(readHits)
  for (const event of trace.events) {
    const sent = event.requests.flatMap(readHits), own = sent.filter((h) => h.name === event.name)
    if (!event.pages) say('events', `${event.name}: no page has its control (${planned.get(event.name).steps[0]})`)
    else if (event.problem) say('events', `${event.name}: could not be tried: ${event.problem}`)
    else if (!own.length) say('events', `${event.name}: tried, never seen${event.missed.length ? '; something was sent while a page closed and could not be read' : ''}`)
    for (const [name, n] of count(sent.filter((h) => !GOOGLE_NAMES.includes(h.name) || h.name === event.name).map((h) => `${h.name} to ${h.to}`)))
      if (n > 1) say('events', `one try of ${event.name} sent ${name} ${n} times`)
  }
  for (const name of new Set(hits.map((h) => h.name))) if (!planned.has(name) && !GOOGLE_NAMES.includes(name)) say('events', `${name}: sent, but not in the plan`)
  for (const h of hits) for (const p of Object.keys(h.params)) if (planned.has(h.name) && !planned.get(h.name).params.includes(p)) say('events', `${h.name}: carries ${p}, which the plan does not allow`)
  for (const to of new Set(hits.map((h) => h.to))) if (to !== plan.measurementId) say('requests', `events go to ${to}, the plan says ${plan.measurementId ?? 'no ID'}`)
  const leaks = [...new Set(hits.flatMap((h) => h.leaks))]
  if (leaks.length) say('requests', `the query of the page address goes out (in ${leaks.join(', ')})`)

  return [...new Map(found.map((f) => [f.state + f.what, f])).values()]
}
