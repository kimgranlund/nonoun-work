// The starter script of the example site, run on a made-up page. What it does with Google's library is in verify-consent.mjs.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import vm from 'node:vm'

const code = readFileSync(new URL('../examples/site/analytics.js', import.meta.url), 'utf8')

// A page with the controls of the example. `kept` is the saved choice, `blocked` a browser that keeps nothing.
function open({ kept = null, href = 'https://site.example/app/?mail=a@b.c', blocked = false, layer } = {}) {
  const page = { kept, scripts: [], cookies: [], reloads: 0, window: { dataLayer: layer }, heard: {} }
  const element = (more) => ({ ...more, addEventListener(type, does) { this[type] = does } })
  page.panel = element({ hidden: true })
  const parts = { '#analytics-choice': page.panel, '#analytics-yes': element(), '#analytics-no': element(), '#analytics-settings': element(), '#demo': element(), '#size': element() }
  const refuse = () => { throw new Error('blocked') }
  const url = new URL(href)
  vm.runInNewContext(code, {
    URL, Date, window: page.window,
    location: { href, origin: url.origin, pathname: url.pathname, reload: () => { page.reloads++ } },
    localStorage: blocked ? { getItem: refuse, setItem: refuse } : { getItem: () => page.kept, setItem: (key, value) => { page.kept = value } },
    document: {
      querySelector: (selector) => parts[selector] ?? null, createElement: (name) => ({ name }), head: { append: (one) => page.scripts.push(one) },
      addEventListener: (type, does) => { page.heard[type] = does }, set cookie(value) { page.cookies.push(value) },
    },
  })
  const press = (selector) => parts[selector].onclick()
  return Object.assign(page, { parts, yes: () => press('#analytics-yes'), no: () => press('#analytics-no'), settings: () => press('#analytics-settings') })
}
const sent = (page) => JSON.parse(JSON.stringify([...(page.window.dataLayer ?? [])].map((x) => [...x])))
const commands = [
  ['consent', 'default', { analytics_storage: 'granted', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' }],
  ['set', { cookie_domain: 'none', cookie_path: '/app/', cookie_flags: 'SameSite=Lax;Secure', allow_google_signals: false, page_location: 'https://site.example/app/', page_referrer: '' }],
  ['js', 'now'],
  ['config', 'G-EXAMPLE123'],
]
const started = (page) => sent(page).map((c) => (c[0] === 'js' ? ['js', 'now'] : c))
const flag = (page) => page.window['ga-disable-G-EXAMPLE123']

test('without a choice it asks, and loads nothing', () => {
  const page = open()
  assert.deepEqual([page.panel.hidden, page.scripts, sent(page), page.cookies], [false, [], [], []])
})

test('a yes loads the library with these settings and no others, once', () => {
  const page = open()
  page.yes()
  page.yes()
  assert.deepEqual([page.panel.hidden, page.kept], [true, 'yes'])
  assert.deepEqual(started(page), commands)
  assert.ok(!Number.isNaN(Date.parse(sent(page)[2][1])))
  assert.deepEqual(page.scripts, [{ name: 'script', src: 'https://www.googletagmanager.com/gtag/js?id=G-EXAMPLE123' }])
  const layer = [['earlier']]
  assert.equal(open({ kept: 'yes', layer }).window.dataLayer, layer)
})

test('a saved yes starts, a saved no stays quiet, and neither asks again', () => {
  assert.deepEqual([open({ kept: 'yes' }).scripts.length, open({ kept: 'yes' }).panel.hidden], [1, true])
  assert.deepEqual([open({ kept: 'no' }).scripts.length, open({ kept: 'no' }).panel.hidden], [0, true])
})

test('a no switches the library off and deletes its cookies where they were set', () => {
  const page = open()
  page.no()
  assert.deepEqual([page.panel.hidden, page.kept, flag(page), page.reloads, page.scripts.length], [true, 'no', true, 0, 0])
  assert.deepEqual(page.cookies, ['_ga=; Max-Age=0; Path=/app/; Secure', '_ga_EXAMPLE123=; Max-Age=0; Path=/app/; Secure'])
})

test('the choice can be changed in both directions', () => {
  const page = open({ kept: 'yes' })
  page.settings()
  assert.equal(page.panel.hidden, false)
  page.no()
  assert.deepEqual([page.reloads, flag(page), page.kept], [1, true, 'no'])
  const later = open({ kept: 'no' })
  later.no()
  later.yes()
  assert.deepEqual([flag(later), later.scripts.length], [false, 1])
})

test('a choice that the browser does not keep is a no', () => {
  const page = open({ blocked: true })
  assert.equal(page.panel.hidden, false)
  page.yes()
  assert.deepEqual([page.scripts.length, page.panel.hidden, flag(page)], [0, true, true])
})

test('no measuring outside the public address', () => {
  for (const href of ['http://localhost:8000/app/', 'https://preview.example/app/']) assert.deepEqual(open({ kept: 'yes', href }).scripts, [], href)
})

test('events go out only after a yes, with a fixed name and the parameter of the plan', () => {
  const use = (page) => {
    page.parts['#demo'].click()
    page.parts['#size'].change({ target: { value: 'large' } })
    page.heard.click({ target: { closest: (selector) => selector === 'a[href="guide.html"]' } })
    page.heard.click({ target: { closest: () => null } })
    return sent(page).filter((c) => c[0] === 'event')
  }
  assert.deepEqual(use(open({ kept: 'yes' })), [['event', 'demo_start', null], ['event', 'size_choose', { size: 'large' }], ['event', 'guide_open', null]])
  assert.deepEqual(use(open()), [])
})
