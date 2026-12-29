import assert from 'node:assert/strict'
import { once } from 'node:events'
import net from 'node:net'
import test from 'node:test'
import { hostIn, isMeasuring, isMeasuringCookie, judge, MARK, readHits } from '../scripts/judge.mjs'
import { wall } from '../scripts/wall.mjs'

const ID = 'G-EXAMPLE123'
const plan = () => ({
  measurementId: ID,
  consent: { accept: ['#yes'], decline: ['#no'], withdraw: ['#no'], cookieDomain: 'site.example', cookiePath: '/app/' },
  events: [{ name: 'demo_start', params: ['size'], steps: ['click #demo'] }, { name: 'guide_open', params: [], steps: ['click #guide'] }],
})
const hit = (name, more = {}) => ({ url: `https://www.google-analytics.com/g/collect?${new URLSearchParams({ v: 2, tid: ID, dl: 'https://site.example/app/', en: name, ...more })}`, body: null })
const tag = { url: `https://www.googletagmanager.com/gtag/js?id=${ID}`, body: null }
const cookie = (name, more) => ({ name, domain: 'site.example', path: '/app/', ...more })
const nothing = () => ({ requests: [], missed: [], cookies: [] })

// A site that does everything right.
const good = () => ({
  states: {
    first: nothing(),
    accept: { requests: [tag, hit('page_view')], missed: [], cookies: [cookie('_ga'), cookie('_ga_EXAMPLE123')] },
    reloadAccepted: { requests: [tag, hit('page_view')], missed: [], cookies: [cookie('_ga')], asks: false },
    decline: nothing(),
    reloadDeclined: { ...nothing(), asks: false },
    withdraw: nothing(),
  },
  events: [
    { name: 'demo_start', pages: 1, problem: null, missed: [], requests: [hit('page_view'), hit('demo_start', { 'ep.size': 'large' })] },
    { name: 'guide_open', pages: 2, problem: null, missed: [], requests: [hit('page_view'), hit('guide_open')] },
  ],
})
const verdict = (change = () => {}) => { const trace = good(), p = plan(); change(trace, p); return judge(trace, p).map((f) => `${f.state}: ${f.what}`) }

test('a site that does everything right has no finding', () => assert.deepEqual(verdict(), []))

test('first load: nothing may go out', () => {
  assert.deepEqual(verdict((t) => { t.states.first.requests = [tag] }), ['first load: 1 measuring request(s) before any choice: the tag itself is loaded'])
  assert.deepEqual(verdict((t) => { t.states.first.requests = [tag, hit('page_view')] }), ['first load: 2 measuring request(s) before any choice: page_view'])
  assert.match(verdict((t) => { t.states.first.missed = ['www.google-analytics.com'] })[0], /^first load: a connection to www\.google-analytics\.com before any choice/)
  assert.deepEqual(verdict((t) => { t.states.first.cookies = [cookie('_ga')] }), ['first load: measuring cookies before any choice: _ga'])
})

test('accept: one page_view, and cookies where the plan says', () => {
  assert.deepEqual(verdict((t) => { t.states.accept = nothing() }), ['accept: no page_view after accepting'])
  assert.deepEqual(verdict((t) => { t.states.accept.requests.push(hit('page_view')) }), [`accept: page_view was sent 2 times to ${ID} after accepting`])
  assert.deepEqual(verdict((t) => { t.states.accept.cookies = [] }), ['accept: no measuring cookie, so every page counts as a new visitor'])
  assert.deepEqual(verdict((t) => { t.states.accept.cookies = [cookie('_ga', { path: '/' })] }), ['accept: the cookie _ga is set for site.example/, the plan says site.example/app/'])
  assert.deepEqual(verdict((t) => { t.states.accept.cookies = [cookie('_ga', { domain: '.site.example' })] }), ['accept: the cookie _ga is set for .site.example/app/, the plan says site.example/app/'])
})

test('reload: the choice is kept, a yes as well as a no', () => {
  assert.deepEqual(verdict((t) => { t.states.reloadAccepted.requests = [] }), ['reload: no page_view after accepting and reloading'])
  assert.deepEqual(verdict((t) => { t.states.reloadAccepted.requests.push(hit('page_view')) }), [`reload: page_view was sent 2 times to ${ID} after accepting and reloading`])
  assert.deepEqual(verdict((t) => { t.states.reloadAccepted.asks = true }), ['reload: the page asks again after accepting'])
  assert.deepEqual(verdict((t) => { t.states.reloadDeclined.requests = [tag] }), ['reload: 1 measuring request(s) after declining and reloading: the tag itself is loaded'])
  assert.deepEqual(verdict((t) => { t.states.reloadDeclined.asks = true }), ['reload: the page asks again after declining'])
})

test('decline and withdrawal: nothing goes out and no cookie stays', () => {
  assert.deepEqual(verdict((t) => { t.states.decline.requests = [hit('demo_start'), hit('demo_start')] }), ['decline: 2 measuring request(s) after declining: demo_start (2 times)'])
  assert.match(verdict((t) => { t.states.decline.missed = ['www.google-analytics.com', 'www.google-analytics.com'] })[0], /^decline: a connection to www\.google-analytics\.com after declining, sent while a page closed/)
  assert.deepEqual(verdict((t) => { t.states.decline.cookies = [cookie('_ga')] }), ['decline: measuring cookies after declining: _ga'])
  assert.deepEqual(verdict((t) => { t.states.withdraw.requests = [hit('page_view')] }), ['withdrawal: 1 measuring request(s) after withdrawing: page_view'])
  assert.deepEqual(verdict((t) => { t.states.withdraw.cookies = [cookie('_ga'), cookie('_ga_EXAMPLE123')] }), ['withdrawal: measuring cookies after withdrawing: _ga, _ga_EXAMPLE123'])
})

test('events: a wrong name, a duplicate, and each way to miss one', () => {
  assert.deepEqual(verdict((t) => { t.events[0].requests[1] = hit('demo_strat') }), ['events: demo_start: tried, never seen', 'events: demo_strat: sent, but not in the plan'])
  assert.deepEqual(verdict((t) => { t.states.accept.requests.push(hit('stray', { 'ep.a': 1 })) }), ['events: stray: sent, but not in the plan'])
  assert.deepEqual(verdict((t) => { t.events[0].requests.push(hit('demo_start')) }), [`events: one try of demo_start sent demo_start to ${ID} 2 times`])
  assert.deepEqual(verdict((t) => { t.events[1].requests.push(hit('demo_start'), hit('demo_start')) }), [`events: one try of guide_open sent demo_start to ${ID} 2 times`])
  assert.deepEqual(verdict((t) => { t.events[0].requests.push(hit('user_engagement'), hit('user_engagement'), hit('scroll')) }), [])
  assert.deepEqual(verdict((t) => { t.events[0].requests = [] }), ['events: demo_start: tried, never seen'])
  assert.match(verdict((t) => { t.events[0].requests = []; t.events[0].missed = ['www.google-analytics.com'] })[0], /never seen; something was sent while a page closed/)
  assert.deepEqual(verdict((t) => { Object.assign(t.events[1], { pages: 0, requests: [] }) }), ['events: guide_open: no page has its control (click #guide)'])
  assert.deepEqual(verdict((t) => { Object.assign(t.events[1], { problem: 'not visible', requests: [] }) }), ['events: guide_open: could not be tried: not visible'])
  assert.deepEqual(verdict((t, p) => { p.events[0].name = t.events[0].name = 'video_start'; t.events[0].requests = [hit('video_start'), hit('video_start')] }), [`events: one try of video_start sent video_start to ${ID} 2 times`])
})

test('requests: parameters, the stream, and the query of the address', () => {
  assert.deepEqual(verdict((t) => { t.events[0].requests[1] = hit('demo_start', { 'ep.size': 'large', 'ep.mail': 'a@b.c', 'epn.age': 4 }) }),
    ['events: demo_start: carries mail, which the plan does not allow', 'events: demo_start: carries age, which the plan does not allow'])
  assert.deepEqual(verdict((t) => { t.events[0].requests.push(hit('demo_start', { tid: 'G-OTHER12345' })) }), [`requests: events go to G-OTHER12345, the plan says ${ID}`])
  assert.deepEqual(verdict((t) => { t.states.accept.requests[1] = hit('page_view', { dl: `https://site.example/app/?check=${MARK}` }) }), ['requests: the query of the page address goes out (in dl)'])
})

test('a site that asks nothing: only a plan for that is right, and only while nothing goes out', () => {
  const silent = (change = () => {}) => verdict((t, p) => {
    p.consent = null
    p.measurementId = null
    p.events = []
    t.events = []
    t.states = { first: nothing(), reloadAccepted: nothing() }
    change(t, p)
  })
  assert.deepEqual(silent(), [])
  assert.deepEqual(silent((t) => { t.states.first.requests = [tag] }), ['first load: the site measures (the tag is loaded) and the plan says that it asks nothing', 'reload: no page_view after reloading'])
  assert.deepEqual(silent((t) => { t.states.first.requests = t.states.reloadAccepted.requests = [hit('page_view')] }),
    ['first load: the site measures (page_view) and the plan says that it asks nothing', `requests: events go to ${ID}, the plan says no ID`])
})

test('what counts as measuring', () => {
  for (const address of ['https://www.googletagmanager.com/gtag/js?id=G-1', 'https://www.google-analytics.com/g/collect', 'https://region1.google-analytics.com/g/collect', 'https://google-analytics.com/analytics.js',
    'https://analytics.google.com/g/collect', 'https://stats.g.doubleclick.net/g/collect', 'https://www.googletagmanager.com/a', 'https://analytics.google.com/x', 'https://ad.doubleclick.net/x', 'https://site.example/data/g/collect?v=2', 'https://site.example/gtag/js?id=G-1', 'https://site.example/x/gtm.js'])
    assert.equal(isMeasuring(address), true, address)
  for (const address of ['https://site.example/analytics.js', 'https://notgoogle-analytics.com.example/', 'https://site.example/collect', 'https://my-google-analytics.com/'])
    assert.equal(isMeasuring(address), false, address)
  assert.equal(hostIn('\u0016\u0003\u0001 junk \u0000www.google-analytics.com\u0000 more'), 'www.google-analytics.com')
  assert.equal(hostIn('GET / HTTP/1.1\r\nHost: fonts.example'), null)
})

test('which cookies count as measuring', () => {
  for (const name of ['_ga', '_ga_EXAMPLE123', 'ec_ga', 'ec_ga_EXAMPLE123', '_gid', '_gat_gtag_UA_1', '_gcl_au']) assert.equal(isMeasuringCookie(name), true, name)
  for (const name of ['session', 'my_game', 'analytics_choice', '_gallery', 'saga']) assert.equal(isMeasuringCookie(name), false, name)
})

test('a request with several events is read line by line', () => {
  const hits = readHits({ url: 'https://www.google-analytics.com/g/collect?v=2&tid=G-1&dl=x', body: 'en=one&ep.a=1\r\nepn.b=2&en=two\r\n', page: 'tab' })
  assert.deepEqual(hits.map((h) => [h.name, h.to, h.params, h.page]), [['one', 'G-1', { a: '1' }, 'tab'], ['two', 'G-1', { b: '2' }, 'tab']])
  assert.deepEqual(readHits({ url: 'https://www.google-analytics.com/g/collect?v=2', body: null }).map((h) => [h.name, h.to]), [['(no name)', '(no ID)']])
  assert.deepEqual(readHits({ url: 'https://www.googletagmanager.com/gtag/js?id=G-1', body: null }), [])
})

test('the wall notes the host, hangs up, and survives a line that is cut', async () => {
  const { missed, port, close } = await wall()
  const call = async (text) => { const socket = net.connect(port, '127.0.0.1'); await once(socket, 'connect'); socket.write(text); return socket }
  try {
    for (const text of ['GET / HTTP/1.1\r\nHost: www.google-analytics.com\r\n\r\n', 'nothing with a name']) await once(await call(text), 'close', { signal: AbortSignal.timeout(2000) })
    const cut = net.connect(port, '127.0.0.1')
    await once(cut, 'connect')
    cut.resetAndDestroy()
    await new Promise((done) => setTimeout(done, 50))
    assert.deepEqual(missed, ['www.google-analytics.com'])
  } finally { close() }
})
