#!/usr/bin/env node
import './node-version.mjs';
// Checks conditions.mjs and neighbours.mjs, and what conditions.js and neighbours.js read, on real pages in Chromium:
// fixtures/conditions/, fixtures/neighbours/ and small pages.
//   node check-conditions-browser.mjs [--playwright <project>]
// Needs Playwright, which the skill does not ship: it is loaded from --playwright, the folder the command runs in, then
// NODE_PATH. Prints a line per case and how many ran. Exit 0 all pass, 1 a case failed, 2 could not run
// ("cannot check: <reason>"): a missing browser is never a pass. conditions.test.mjs and neighbours.test.mjs hold the cases without a browser.
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { RULES, readProject, tryPage, findPlaywright, openWith } from './conditions.mjs'
import { RELATIONS, proposeFor, readPairs, tryPairs } from './neighbours.mjs'

const cannot = (why) => { console.error(`cannot check: ${why}`); process.exit(2) }
const [option, project, ...rest] = process.argv.slice(2)
if (option !== undefined && (option !== '--playwright' || !project || rest.length)) cannot('the only option is --playwright <a project that has it>')
let browser, scratch
const cases = []
const here = (name) => fileURLToPath(new URL(name, import.meta.url))
const brief = (p) => p.findings.map((f) => `${f.condition} ${f.finding} ${f.element} ${f.fails} ${f.fine}`)
const fixture = (name) => pathToFileURL(here(`./fixtures/conditions/${name}.html`)).href

cases.push(['fixtures: each planted fault is found alone, at its size, and not without its rule', async () => {
  const open = openWith(browser, 50), without = (gone) => Object.fromEntries(Object.entries(RULES).filter(([k]) => k !== gone))
  for (const [name, finding, want] of [
    ['sideways', 'sideways scrolling', 'narrow-window sideways scrolling #banner 599 600'],
    ['container', 'sideways scrolling', 'narrow-container sideways scrolling #columns > p:nth-of-type(2) 499 500'],
    ['clipped', 'clipped text', 'large-text clipped text #price 163 162'],
    ['overlap', 'overlapping controls', 'long-labels overlapping controls #save 185 184'],
    ['unreachable', 'control out of reach', 'low-window control out of reach #send 379 380'],
    ['touch', 'touch areas that meet', 'narrow-window touch areas that meet #up 398 399'],
  ]) {
    const p = await tryPage(open, fixture(name))
    assert.deepEqual([brief(p), p.problems], [[want], []], name)
    assert.deepEqual(brief(await tryPage(open, fixture(name), readProject('{}'), without(finding))), [], `${name} without its rule`)
  }
  const fine = await tryPage(open, fixture('fine'))
  assert.deepEqual([fine.fine, brief(fine), fine.problems, fine.tried.length], [true, [], [], 12])
}])

cases.push(['narrow window: a fault between the defaults, then the same page with the fault repaired', async () => {
  const file = join(scratch, 'nav.html'), url = pathToFileURL(file).href, open = openWith(browser, 0)
  const write = (width) => writeFileSync(file, `<!doctype html><style>body{margin:0} #nav{min-width:${width}px} @media(width < 600px){#nav{min-width:0}}</style><nav id="nav">Menu</nav><main>Home</main>`)
  const widths = (p) => p.tried.filter((t) => t.condition === 'narrow-window').map((t) => t.had.width)
  write(700)
  const p = await tryPage(open, url)
  assert.deepEqual([brief(p), p.problems, widths(p)], [['narrow-window sideways scrolling #nav 699 700'], [], [768, 601, 600, 599, 480, 320]])
  const old = await tryPage(open, url, readProject('{"off":["narrow-window"],"add":{"narrow-window":[768,480,320]}}'))
  assert.deepEqual([old.fine, widths(old)], [true, [768, 480, 320]])
  write(600)
  const fine = await tryPage(open, url)
  assert.deepEqual([fine.fine, fine.findings, widths(fine)], [true, [], widths(p)])
}])

cases.push(['media on sheets and nested rules, font units, ranges and unreadable CSS', async () => {
  const url = 'https://page.test/', other = 'https://styles.test/theme.css', missing = 'https://page.test/missing.css'
  const imported = 'https://page.test/absent.css', aborted = 'https://page.test/aborted.css'
  const html = `<!doctype html><style media="(min-width:510px)">
    @import "absent.css"; @import "aborted.css"; @import "more.css";
    html {font-size:10px}
    @supports (display:grid) { @media (35em <= width < 40rem) { body {margin:0} } }
    @container (width < 700px) { p {color:red} }
  </style><link rel="stylesheet" href="${other}"><link rel="stylesheet" href="${missing}"><p>Hello</p>`
  const open = openWith({ async newContext(options) {
    const context = await browser.newContext(options)
    await context.route('**/*', (route) => {
      const address = route.request().url()
      if (address === missing || address === aborted) return route.abort()
      if (address === imported) return route.fulfill({ status: 404, contentType: 'text/css', body: '' })
      if (address === url) return route.fulfill({ contentType: 'text/html', body: html })
      return route.fulfill({ contentType: 'text/css', body: '@media (max-width:800px) {p{color:green}}' })
    })
    return context
  } }, 0)
  const p = await tryPage(open, url, readProject('{"off":["large-text","long-labels","narrow-container","low-window"]}'))
  assert.deepEqual([p.problems, p.findings], [[], []])
  assert.deepEqual(p.tried.slice(1).map((t) => t.had.width), [801, 800, 799, 768, 641, 640, 639, 561, 560, 559, 511, 510, 509, 480, 320])
  for (const sheet of [other, missing, imported, aborted]) assert.ok(p.notLooked.some((n) => n.includes(sheet)), sheet)
}])

cases.push(['a container is read at its own width first, with its own edge', async () => {
  const at = async (html) => { const file = join(scratch, 'container.html'); writeFileSync(file, `<!doctype html><meta charset="utf-8"><style>body { margin: 0; font: 16px Arial }</style>${html}`); return tryPage(openWith(browser, 0), pathToFileURL(file).href) }
  const wide = await at('<main style="width:400px"><p id="wide" style="width:450px">A</p></main>')
  assert.deepEqual(brief(wide), ['narrow-window sideways scrolling #wide 449 450', 'narrow-window sideways scrolling body > main 399 400', 'narrow-container sideways scrolling #wide 400 null'])
  assert.deepEqual([wide.findings[2].had.container, wide.findings[2].detail], [400, '#wide sticks out 50px'])
  assert.deepEqual(brief(await at('<main style="max-width:720px"><p id="code" style="width:900px">A</p></main>')), ['narrow-window sideways scrolling #code 899 900', 'narrow-container sideways scrolling #code 720 null'])
  assert.deepEqual(brief(await at('<main style="max-width:720px"><p id="code" style="width:700px">A</p></main>')), ['narrow-window sideways scrolling #code 699 700', 'narrow-container sideways scrolling #code 699 700'])
  const part = await at('<main style="width:33.33%"><p id="code" style="width:400px">A</p></main>')
  assert.deepEqual([brief(part).at(-1), part.problems], ['narrow-container sideways scrolling #code 399 400', []], 'a width that is not a whole number')
}])

cases.push(['faults that take turns are each named, at their own size', async () => {
  const at = async (html, off = []) => { const file = join(scratch, 'turns.html'); writeFileSync(file, `<!doctype html><meta charset="utf-8"><style>body { margin: 0; font: 16px Arial } button { font: inherit; position: absolute; left: 0; top: 0; padding: 0; border: 0; width: 20px; height: 20px }</style>${html}`); return brief(await tryPage(openWith(browser, 0), pathToFileURL(file).href, readProject(JSON.stringify({ off })))) }
  const only = (...names) => ['narrow-window', 'narrow-container', 'large-text', 'long-labels', 'low-window'].filter((n) => !names.includes(n))
  assert.deepEqual(await at('<main style="width:400px"><p id="wide" style="width:450px">A</p></main>'), ['narrow-window sideways scrolling #wide 449 450', 'narrow-window sideways scrolling body > main 399 400', 'narrow-container sideways scrolling #wide 400 null'])
  const both = (...list) => ['narrow-window', 'narrow-container'].flatMap((n) => list.map((f) => `${n} sideways scrolling ${f}`))
  assert.deepEqual(await at('<div id="p" style="min-width:500px"><p id="a" style="width:600px">A</p></div>'), both('#a 599 600', '#p 499 500'))
  assert.deepEqual(await at('<div id="c" style="min-width:500px"><div id="b" style="min-width:600px"><p id="a" style="width:700px">A</p></div></div>'), both('#a 699 700', '#b 599 600', '#c 499 500'))
  const near = (b, first = '') => `<button id="a" aria-label="A" ${first}</button><button id="b" aria-label="B" style="${b}"></button><p style="margin-top:300px">Text</p>`
  const two = (name, ...list) => ['touch areas that meet', 'overlapping controls'].map((f, i) => `${name} ${f} #a ${list[i]}`)
  assert.deepEqual((await at(near('left:calc(100vw - 560px)', '>'), only('narrow-window'))).slice(0, 2), two('narrow-window', '583 584', '578 579'))
  assert.deepEqual((await at(near('top:calc(100vh - 560px)', '>'), only('low-window'))).slice(0, 2), two('low-window', '583 584', '578 579'))
  assert.deepEqual(await at(near('top:calc(62px - 1.5em)', '>'), only('large-text')), two('large-text', '159 158', '180 179'))
  assert.deepEqual(await at(near('left:300px', `style="width:auto;font:4px Arial">${'i'.repeat(200)}`), only('long-labels')), two('long-labels', '168 167', '170 169'))
}])

cases.push(['a container that names nothing stops only its own condition', async () => {
  const p = await tryPage(openWith(browser, 0), fixture('fine'), readProject('{"container":"#none"}'))
  assert.deepEqual([p.fine, p.problems, p.tried.length], [false, [{ condition: 'narrow-container', why: 'the container "#none" names 0 elements; name one' }], 9])
}])

cases.push(['fixtures: a login and a page that keeps its own sizes are not checked', async () => {
  const open = openWith(browser, 50), login = await tryPage(open, fixture('login')), own = await tryPage(open, fixture('ignores'))
  assert.deepEqual([login.fine, login.problems[0].why], [false, 'shows a login: it has a password field'])
  assert.deepEqual([own.fine, own.problems.map((p) => p.why)], [false, ['the page did not take the size: container asked 640px, the page has 1280px', 'the page did not take the size: text asked 150 %, the page has text at 100 %']])
  assert.equal((await tryPage(open, fixture('absent'))).problems[0].why.startsWith('did not open: '), true)
}])

/** What conditions.js reads on a small page, 1280 × 800, after one change. */
const read = async (body, { set, container = null, selectors = [], html = '', doctype = '<!doctype html>' } = {}) => {
  const file = join(scratch, 'small.html'); writeFileSync(file, `${doctype}<html ${html}><meta charset="utf-8"><style>* { box-sizing: border-box } body { margin: 0; font: 16px/20px Arial } button { padding: 0; border: 0; font: inherit; width: 40px; height: 40px }</style><body>${body}</body></html>`)
  const s = await openWith(browser, 0)(pathToFileURL(file).href, container)
  try { const asked = set ? await s.set(...set) : null; const r = await s.read(selectors, !!container); return { ...r, ...r.facts, asked, box: s.box, arrival: s.arrival, control: (id) => r.facts.controls.find((c) => c.element === `#${id}`), line: (id) => r.facts.texts.find((t) => t.element === `#${id}`) } } finally { await s.close() }
}
const ids = (list) => list.map((x) => x.element)

cases.push(['in the page: what counts as shown, and the name of an element', async () => {
  const p = await read('<button id="a">A</button><button id="b" style="opacity:0">B</button><button id="c" style="visibility:hidden">C</button><div inert><button id="d">D</button></div><button id="e" style="width:0;height:9px"></button><button id="f" style="width:9px;height:0"></button><p class="x">One</p><p>Two</p><i id="twin">x</i><i id="twin">y</i><b id="1 b">z</b>')
  assert.deepEqual(ids(p.controls), ['#a']); assert.deepEqual(ids(p.texts), ['#a', 'body > p:nth-of-type(1)', 'body > p:nth-of-type(2)', 'body > i:nth-of-type(1)', 'body > i:nth-of-type(2)', '#\\31 \\ b'])
  const n = await read('<button id="a" aria-label="Close">x</button><button id="b"> Save  it </button><input id="c" value="Lamp"><a id="d" href="#">' + 'x'.repeat(40), { selectors: ['button', '#a', 'nav'] })
  assert.deepEqual(['a', 'b', 'c'].map((i) => n.control(i).name), ['Close', 'Save it', 'Lamp']); assert.equal(n.control('d').name, 'x'.repeat(30)); assert.deepEqual(n.named, [{ count: 2, element: null }, { count: 1, element: '#a' }, { count: 0, element: null }])
}])

cases.push(['in the page: what scrolling can and cannot bring back', async () => {
  const deep = '<div style="height:2000px"></div><button id="a">A</button>', at = async (body, more) => (await read(body, more)).control('a')?.reached
  assert.equal(await at(deep), true, 'the window scrolls')
  assert.equal(await at(`<style>body { overflow: hidden; height: 100vh }</style>${deep}`), false, 'body says no for the window')
  assert.equal(await at(`<style>html { overflow: hidden }</style>${deep}`), false, 'html says no')
  assert.equal(await at(`<style>html { overflow: clip }</style>${deep}`), false, 'clip is a no as well')
  assert.equal(await at(`<style>html { overflow: hidden } body { height: 100vh; overflow: auto }</style>${deep}`), true, 'body scrolls by itself')
  assert.equal(await at(`<style>html { overflow: hidden } body { height: 100vh; overflow: hidden }</style>${deep}`), false)
  assert.equal(await at('<button id="a" style="position:absolute;left:-999px">A</button>'), false, 'before the start')
  assert.equal(await at('<button id="a" style="position:fixed;top:2000px">A</button><div style="height:3000px"></div>'), false, 'fixed')
  assert.equal(await at('<style>body { overflow: hidden; height: 50px }</style><div style="height:200px"></div><button id="a">A</button>'), true, 'the window takes the overflow of body, so body cuts nothing')
  assert.deepEqual((await read('<style>html { overflow: hidden }</style><button id="a" style="margin-left:1260px">A</button>')).control('a').rects[0], [1260, 0, 20, 40], 'what shows of it in a window that does not scroll')
  assert.equal(await at('<div style="transform:translateX(0)"><button id="a" style="position:fixed;top:2000px">A</button></div>'), true, 'fixed in a moved box scrolls with it')
  assert.equal(await at(`<div style="height:100px;overflow:auto">${deep}</div>`), true, 'an inner area scrolls')
  assert.equal(await at(`<div style="height:100px;overflow:hidden">${deep}</div>`), false, 'a cut box does not')
  assert.equal(await at(`<div style="height:100px;overflow:hidden"><div style="position:absolute;top:150px"><button id="a">A</button></div></div>`), true, 'it does not hold the cut box as its own')
  assert.equal(await at(`<div style="position:fixed;inset:0;overflow:auto;display:flex;align-items:center"><div style="height:3000px"><button id="a">A</button></div></div>`), false, 'centred past the start of its scroll area')
  assert.equal(await at(`<div style="position:fixed;top:0;height:2000px;overflow:auto"><div style="height:2500px"></div><button id="a">A</button></div>`), false, 'the end of a scroll area that is itself outside')
  assert.equal(await at(`<div id="s" style="height:100px;overflow:auto"><button id="a">A</button><div style="height:900px"></div></div><script>s.scrollTop = 500</script>`), true, 'already scrolled past')
  assert.equal(await at('<div dir="rtl" style="width:100px;overflow:auto"><div style="width:900px;text-align:left"><button id="a">A</button></div></div>'), true, 'right to left')
  assert.equal(await at('<div dir="rtl" style="width:100px;overflow:auto"><div style="width:900px"><button id="a" style="position:relative;left:300px">A</button></div></div>'), false, 'right to left, before the start')
  assert.equal(await at('<div style="width:1px;height:1px;overflow:hidden;position:absolute"><button id="a">A</button></div>'), undefined, 'hidden on purpose')
  assert.equal(await at('<div><span style="overflow:hidden"><button id="a">A</button></span></div>'), true, 'overflow does nothing inline')
}])

cases.push(['in the page: nested boxes, borders, and boxes that are scrolled already', async () => {
  const a = async (body, more) => (await read(body, more)).control('a'), cut = 'overflow:hidden;', deep = '<div style="height:2000px"></div><button id="a">A</button>'
  assert.equal((await a('<button id="a" style="position:fixed;top:790px">A</button>')).reached, false, 'its middle is under the window'); assert.equal((await a('<button id="a" style="position:fixed;top:770px">A</button>')).reached, true)
  const right = await a('<button id="a" style="position:fixed;left:2000px">A</button>'); assert.deepEqual([right.reached, right.by, right.rects, right.touch], [false, 'the window', [], null], 'fixed, past the end')
  const under = await a(`<div id="box" style="height:100px;${cut}">${deep}</div>`); assert.deepEqual([under.reached, under.by, under.rects, under.touch], [false, '#box', [], null], 'nothing of it shows')
  assert.deepEqual((await a(`<div style="width:300px;${cut}"><button id="a" style="position:relative;left:300px">A</button></div>`)).rects, [], 'just past the edge'); assert.deepEqual((await a(`<div style="height:300px;${cut}"><button id="a" style="position:relative;top:300px">A</button></div>`)).rects, [])
  const edge = await a(`<div style="margin:30px 0 0 50px;border:10px solid;width:300px;height:200px;${cut}"><button id="a" style="position:relative;left:-15px;top:-12px">A</button></div>`)
  assert.deepEqual([edge.box, edge.rects[0]], [[45, 28, 40, 40], [60, 40, 25, 28]], 'cut at the inner edge of the border')
  assert.equal(await a('<div style="width:1px;height:1px;overflow:hidden"><button id="a">A</button></div>'), undefined); assert.equal((await a('<div style="width:2px;height:2px;overflow:hidden"><button id="a">A</button></div>')).reached, false, 'a small box is not a hidden one')
  assert.equal((await a(`<div id="s" style="height:100px;${cut}"><button id="a">A</button><div style="height:900px"></div></div><script>s.scrollTop = 500</script>`)).reached, false, 'moved by the page, and no one can scroll it back')
  assert.equal((await a('<div id="s" dir="rtl" style="width:100px;overflow:auto"><div style="width:900px"><button id="a">A</button></div></div><script>s.scrollLeft = -800</script>')).reached, true, 'right to left, scrolled')
  assert.equal((await a(`<div style="height:200px;${cut}"><div id="s" style="height:300px;overflow:auto"><div style="height:750px"></div><button id="a">A</button><div style="height:900px"></div></div></div><script>s.scrollTop = 500</script>`)).reached, true, 'the inner area can bring it up to where the outer box shows it')
  assert.equal((await a('<style>html { overflow-y: clip } body { overflow-y: auto }</style>'.concat(deep))).reached, false, 'html speaks for both directions')
  const quirks = { doctype: '' }; assert.equal((await a(deep, quirks)).reached, true, 'a page without a doctype'); assert.equal((await a('<button id="a" style="position:fixed;top:900px">A</button><div style="height:3000px"></div>', quirks)).reached, false, 'the window is still the window'); assert.equal((await a(`<style>html { overflow: hidden } body { overflow: auto; height: 100vh }</style>${deep}`, quirks)).reached, true)
  assert.deepEqual(ids((await read('<div id="b" style="width:1500px">B</div>', quirks)).sideways.out), ['#b'])
  const x = async (body) => (await read(body)).line('a'), all = await x('<p id="a" style="margin:0;display:inline-block;white-space:nowrap">Twenty four euros</p>'), wide = (await read('<button id="a" style="width:auto">Twenty four euros</button>')).control('a').box[2]
  assert.equal(all.x, 0); const once = await x(`<div style="width:60px;${cut}"><p id="a" style="margin:0;width:60px;${cut}white-space:nowrap">Twenty four euros</p></div>`); assert.ok(Math.abs(once.x - (wide - 60)) < 0.1, `the same cut counts once: ${once.x} of ${wide}`)
  const start = await x(`<div style="${cut}"><p id="a" style="margin:0;${cut}white-space:nowrap;text-indent:-30px">Twenty four euros</p></div>`); assert.equal(start.x, 30)
  const far = await x(`<p id="a" style="margin:0;${cut}white-space:nowrap;text-indent:-300px">A</p>`); assert.ok(far.x > 10 && far.x < 11, `no more is lost than there is: ${far.x}`); assert.equal(far.seen, false)
  const outer = await x(`<div style="width:200px;${cut}"><p id="a" style="margin:0 0 0 -30px;${cut}white-space:nowrap">Twenty four euros</p></div>`), narrow = await x(`<div style="width:60px;${cut}"><p id="a" style="margin:0;width:300px;${cut}white-space:nowrap">Twenty four euros</p></div>`)
  assert.equal(outer.x, 30, 'cut by the outer box only, at its start'); assert.ok(Math.abs(narrow.x - (wide - 60)) < 0.1, 'and at its end')
  const low = await x(`<div style="height:20px;${cut}"><p id="a" style="margin:300px 0 0">A</p></div>`); assert.ok(low.y >= 17 && low.y < 19, `${low.y}`)
  assert.equal((await x(`<p id="a" style="margin:0;${cut}text-indent:-10px">A</p>`)).seen, false, 'under 1px left of it, across'); assert.equal((await x(`<p id="a" style="margin:0;height:20px;padding-top:18px;${cut}">A</p>`)).seen, false, 'and down')
}])

cases.push(['in the page: names, areas and text of controls to the letter', async () => {
  const p = await read('Bare text<br><button id="a" style="position:absolute;left:9.123px;top:19.456px;width:41.789px">A</button><a id="b" href="#" style="position:absolute;left:300px;width:20px;height:20px"></a><button id="c" style="position:absolute;left:400px;white-space:nowrap">a label that is long</button><button id="d" style="position:absolute;left:600px">D<span style="opacity:0;position:absolute;width:300px">hidden words in here</span></button><button id="e" style="position:absolute;left:700px">E<span style="position:absolute;width:1px;height:1px;overflow:hidden">for a reader</span></button>')
  assert.ok(ids(p.texts).includes('body'), 'text of the body itself'); for (const k of ['box', 'touch']) for (const v of p.control('a')[k]) assert.equal(v, Math.round(v * 100) / 100, k)
  assert.deepEqual(p.control('a').box.map(Math.round), [9, 19, 42, 40]); assert.deepEqual(p.control('a').touch.map(Math.round), [9, 19, 42, 40]); assert.equal(p.control('b').name, '')
  assert.ok(p.control('c').rects.some((r) => r[2] > 100), 'its own text that sticks out'); assert.ok(p.control('d').rects.every((r) => r[2] <= 40), 'not text that is not shown'); assert.equal(p.control('e').rects.length, 2)
  assert.deepEqual((await read('<style>#a { position: relative; left: 9px; top: 19px } #a::after { content: ""; position: absolute; inset: 5px }</style><button id="a">A</button>')).control('a').touch, [9, 19, 40, 40], 'a smaller area takes nothing away')
  assert.equal((await read('<div id="out" style="position:fixed"><div id="in" style="position:sticky;top:0"><button id="a">A</button></div></div>')).control('a').layer, '#in')
  const page = await read('<button id="a">A</button>', { html: 'role="button"', container: 'html' }); assert.deepEqual([page.box.box, page.control('a').inside, ids(page.controls)], ['html', ['html'], ['html', '#a']])
  const most = await read('<p>twelve chars</p><p>twelve chars</p><h1 style="font-size:40px">fifteen letters</h1><h2 style="font-size:50px;white-space:pre">x                                          </h2>'); assert.deepEqual([most.had.text, most.had.width, most.had.height, most.arrival.h1], [16, 1280, 800, 'fifteen letters']); assert.equal(p.arrival.h1, '')
}])

cases.push(['in the page: cut text', async () => {
  const t = async (style, inner = 'Twenty four euros', more) => (await read(`<p id="a" style="margin:0;${style}">${inner}</p>`, more)).line('a')
  const whole = await t(''); assert.deepEqual([whole.x, whole.y, whole.seen, whole.by, whole.ellipsis, whole.size], [0, 0, true, null, false, 16])
  const across = await t('width:60px;overflow:hidden;white-space:nowrap'); assert.ok(across.x > 50 && across.y === 0 && across.seen); assert.equal(across.by, '#a')
  assert.equal((await t('width:60px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis')).ellipsis, true)
  assert.equal((await read('<p style="width:60px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis"><span id="a">Twenty four euros</span></p>')).line('a').ellipsis, true, 'the ellipsis of the box around it')
  assert.ok((await t('width:60px;overflow:auto;white-space:nowrap')).x < 1)
  const down = await t('width:60px;height:20px;overflow:hidden'); assert.ok(down.y > 16 && down.seen, 'a line that is gone whole, beside one that shows')
  assert.equal((await t('height:20px;overflow:hidden;padding-top:60px')).seen, false); assert.equal((await t('width:60px;overflow:hidden;padding-left:90px')).seen, false)
  const start = await t('overflow:hidden;white-space:nowrap;text-indent:-30px'); assert.ok(start.x > 29 && start.x < 31, 'cut at its start')
  assert.equal((await read('<div id="s" style="height:100px;overflow:auto"><p id="a">A</p><div style="height:900px"></div></div><script>s.scrollTop = 500</script>')).line('a').y, 0, 'already scrolled past')
  assert.equal(await t('width:1px;height:1px;overflow:hidden'), undefined)
}])

cases.push(['in the page: what sticks out sideways', async () => {
  const s = async (body, more) => { const r = (await read(body, more)).sideways; return [r.can, r.width > r.room, ...ids(r.out)] }
  assert.deepEqual(await s('<div id="a" style="width:1500px"><p style="width:1500px">A</p></div>'), [true, true, '#a'], 'the outermost')
  assert.deepEqual(await s('<div><p id="a" style="width:1500px">A</p></div>'), [true, true, '#a'])
  assert.deepEqual(await s(`<p id="a">${'x'.repeat(300)}</p>`), [true, true, '#a'], 'a long word')
  assert.deepEqual(await s('<div style="overflow:auto"><p style="width:1500px">A</p></div>'), [true, false])
  assert.deepEqual(await s('<p style="position:fixed;width:1500px">A</p>'), [true, false]); assert.deepEqual(await s('<div id="b" style="width:1500px">B</div><p style="position:fixed;width:1600px">A</p>'), [true, true, '#b'], 'not a fixed box')
  assert.equal((await s('<style>body { overflow-x: hidden }</style><div id="a" style="width:1500px">A</div>'))[0], false); assert.equal((await s('<style>html { overflow-x: clip }</style><div id="a" style="width:1500px">A</div>'))[0], false)
  assert.deepEqual(await s('<div id="a" style="width:1500px">A</div>', { html: 'dir="rtl"' }), [true, true, '#a'], 'right to left')
  const by = async (body, more) => (await read(body, more)).sideways.out.map((o) => o.by)
  assert.deepEqual(await by('<script>addEventListener("load", () => scrollTo(100, 0))</script><div id="a" style="width:1500px">A</div>'), [220], 'already scrolled')
  const inside = '<main id="m" style="width:200px;border-left:9px solid"><p id="a" style="width:1000px">A</p></main><p style="width:1500px">B</p>'
  assert.deepEqual(await s(inside, { container: '#m' }), [true, true, '#a']); assert.equal((await s(inside.replace('width:200px', 'width:200px;overflow:hidden'), { container: '#m' }))[0], false)
  assert.deepEqual(await by(inside, { container: '#m' }), [809], 'from the inner edge of its border'); assert.deepEqual(await by(`<style>html { overflow: hidden }</style>${inside.replace('1000px', '1500px')}`, { container: '#m' }), [1309], 'the window does not cut it')
  assert.deepEqual(await s(inside.replace('width:200px', 'width:200px;overflow:auto'), { container: '#m' }), [true, true, '#a'], 'its own edge does not cut it'); assert.deepEqual(await s(inside.replace('</main>', '<b style="position:fixed;left:0;width:1200px">C</b></main>'), { container: '#m' }), [true, true, '#a'], 'not a fixed box')
  assert.equal((await read(inside, { container: '#m' })).sideways.root, '#m'); assert.equal((await read(inside)).sideways.root, 'html')
}])

cases.push(['in the page: controls and their touch areas', async () => {
  const more = '#a::after { content: ""; position: absolute; inset: -5px }', t = async (css, body = '<button id="a">A</button>') => (await read(`<style>#a { ${css} } ${more}</style>${body}`)).control('a').touch
  assert.deepEqual(await t('position: relative; left: 9px; top: 9px'), [4, 4, 50, 50]); assert.deepEqual(await t('position: relative; border: 2px solid; left: 9px; top: 9px'), [6, 6, 46, 46])
  assert.deepEqual(await t('margin: 9px'), [9, 9, 40, 40], 'the box of another element')
  assert.deepEqual(await t('position: relative; left: 9px; top: 9px; } #a::after { pointer-events: none'), [9, 9, 40, 40]); assert.deepEqual(await t('position: relative; left: 9px; top: 9px; } #a#a::after { position: static'), [9, 9, 40, 40]); assert.deepEqual(await t('position: relative; left: 9px; top: 9px; } #a#a::after { content: none'), [9, 9, 40, 40])
  assert.deepEqual((await read('<style>#a { position: relative; left: 9px; top: 9px } #a::before { content: ""; position: absolute; inset: -5px }</style><button id="a">A</button>')).control('a').touch, [4, 4, 50, 50])
  const label = (type) => `<style>input { display: block; margin: 0; width: 13px; height: 13px } label { position: absolute; left: 0; top: 0; width: 90px; height: 30px }</style><input id="a" type="${type}"><label for="a">All</label>`
  assert.deepEqual((await read(label('checkbox'))).control('a').touch, [0, 0, 90, 30]); assert.deepEqual((await read(label('radio'))).control('a').touch, [0, 0, 90, 30]); assert.deepEqual((await read(label('text'))).control('a').touch, [0, 0, 13, 13])
  assert.equal((await read('<div style="height:20px;overflow:auto"><button id="a">A</button></div>')).control('a').touch, null); assert.equal((await read('<div style="width:20px;overflow:auto"><button id="a">A</button></div>')).control('a').touch, null)
  const c = await read('<div id="bar" style="position:sticky;top:0"><button id="a">A</button></div><div id="low" style="position:fixed;bottom:0"><button id="b">B</button></div><a id="c" href="#"><button id="d">D</button></a><p>See <a id="e" href="#">it</a> now</p><p> <a id="f" href="#">all</a> </p><p>Or <button id="g">G</button></p><input id="h"><textarea id="i"></textarea><select id="j"></select><button id="k" style="white-space:nowrap"><span>a label that is long</span></button>')
  assert.deepEqual(['a', 'b', 'c'].map((i) => c.control(i).layer), ['#bar', '#low', '']); assert.deepEqual(c.control('d').inside, ['#c'])
  assert.deepEqual(['e', 'f', 'g'].map((i) => c.control(i).inText), [true, false, false]); assert.deepEqual(['h', 'i', 'j', 'k'].map((i) => c.control(i).field), [true, true, true, false])
  assert.ok(c.control('k').rects.some((r) => r[2] > 100), 'its label counts as part of it'); assert.equal(c.control('k').box[2], 40)
  assert.equal((await read('<button id="a" style="white-space:nowrap;overflow:hidden">a label that is long</button>')).control('a').rects.every((r) => r[2] <= 40), true, 'only what shows of it')
}])

cases.push(['in the page: every kind of control is one', async () => {
  const roles = ['button', 'link', 'tab', 'checkbox', 'radio', 'switch', 'menuitem', 'option', 'slider', 'combobox']
  const p = await read(`<a href="#">A</a><a>no</a><button>B</button><input><input type="hidden"><select></select><textarea></textarea><details><summary>S</summary></details>${roles.map((r) => `<b role="${r}">${r}</b>`).join('')}<b role="note">no</b>`)
  assert.deepEqual(p.controls.map((c) => c.element.replace(/^body > |:nth-of-type\(\d+\)/g, '')), ['a', 'button', 'input', 'select', 'textarea', 'details > summary', ...roles.map(() => 'b')])
}])

cases.push(['in the page: text size, labels and container change, and are read back from the page', async () => {
  const body = '<style>h1 { font-size: 2rem } small { font-size: 10px !important } i { font-size: 0 }</style><h1>Big</h1><p>Most of the text is here</p><small>s</small><i>none</i><p hidden style="font-size:30px">' + 'Text that nobody sees. '.repeat(20)
  const plain = await read(body), big = await read(body, { set: ['large-text', 200] })
  assert.deepEqual([plain.had.text, plain.had.scale, big.had.text, big.had.scale, big.asked.scale], [16, [100, 100], 32, [200, 200], 200]); assert.deepEqual(big.texts.map((t) => t.size), [64, 32, 20])
  assert.deepEqual((await read('<style>* { transition: all 5s }</style><p>A</p>', { set: ['large-text', 200] })).had.scale, [200, 200], 'a slow transition is not waited for')
  assert.deepEqual((await read('<p>A</p><p id="b">B</p><script>new MutationObserver(() => b.remove()).observe(b, { attributes: true })</script>', { set: ['large-text', 200] })).had.scale, [200, 200], 'text the page took away')
  assert.equal((await read('<div style="width:10rem"><button id="a" style="width:100%">A</button></div>', { set: ['large-text', 200] })).control('a').box[2], 320, 'lengths in rem follow')
  assert.equal((await read('<script>const own = new CSSStyleSheet(); own.replaceSync("#a { width: 77px }"); document.adoptedStyleSheets = [own]</script><button id="a">A</button>')).control('a').box[2], 77, 'the sheets of the page stay')
  assert.equal((await read('<img alt="">', { set: ['large-text', 200] })).asked, null); assert.equal((await read('<p>no label</p>', { set: ['long-labels', 200] })).asked, null)
  assert.deepEqual((await read('<img alt="">')).had.scale, null); assert.equal((await read('<img alt="">')).had.text, null)
  const labels = '<button>Save <b>it</b></button><label>Name</label><fieldset><legend>Who</legend></fieldset><table><tr><th>Day</th><td>Cell</td></tr></table><input type="submit" value="Send"><input type="button" value="Go"><input type="reset" value="Undo"><input type="submit" value="Off" hidden><label><a href="#">Help</a></label><button><i aria-hidden="true">menu</i></button><button hidden>Off</button><p>Text</p>'
  const l = await read(labels, { set: ['long-labels', 200] }), before = await read(labels)
  assert.equal(before.had.labels, 5 + 2 + 4 + 3 + 3 + 4 + 2 + 4 + 4); assert.equal(l.had.labels, 9 + 4 + 8 + 6 + 6 + 8 + 4 + 8 + 8); assert.equal(l.asked.labels, l.had.labels); assert.equal(l.controls[0].name, 'Save Sav it i')
  const half = await read('<button id="a">Send</button><button id="b">Day</button>', { set: ['long-labels', 150] }); assert.deepEqual([half.control('a').name, half.control('b').name, half.asked.labels, half.had.labels], ['Send S', 'Day D', 11, 11]); assert.equal((await read('<input type="submit">', { set: ['long-labels', 200] })).asked, null, 'a button without a value')
  const gone = await read('<button id="a">Save</button><script>new MutationObserver(() => { a.textContent = "Save" }).observe(a, { characterData: true, subtree: true })</script>', { set: ['long-labels', 200] })
  assert.notEqual(gone.had.labels, gone.asked.labels, 'a label the page wrote anew')
  const box = async (b, more) => { const r = await read(b, { set: ['narrow-container', 300], ...more }); assert.equal(r.asked.container, 300); return [r.box.box, r.box.boxes, r.had.container] }
  assert.deepEqual(await box('<style>main { min-width: 900px !important }</style><main style="padding:20px;box-sizing:content-box">A</main>'), ['body > main', 1, 300]); assert.deepEqual(await box('<div role="main">A</div>'), ['body > div', 1, 300]); assert.deepEqual(await box('<div>A</div>'), ['body', 1, 300])
  assert.deepEqual(await box('<div style="display:flex"><main style="flex:1">A</main></div>'), ['body > div > main', 1, 300]); assert.deepEqual(await box('<main>A</main><div id="b">B</div>', { container: '#b' }), ['#b', 1, 300])
  assert.equal((await read('<p>A</p><p>B</p>', { container: 'p' })).box.boxes, 2); assert.equal((await read('<p>A</p>', { container: '#none' })).box.boxes, 0)
  const again = await read('<div id="wrap"><main id="">A</main></div><script>const m = document.querySelector("main"); new MutationObserver((l, o) => { o.disconnect(); m.before(document.createElement("main")) }).observe(m, { attributes: true })</script>', { set: ['narrow-container', 300], container: '#wrap > main' }); assert.equal(again.sideways.root, '#wrap > main', 'an element keeps its first name')
}])

cases.push(['in the page: what it shows on arrival, and what is not read', async () => {
  const a = (await read('<title>Orders</title><h1> Hello </h1><input type="password" hidden>')).arrival
  assert.deepEqual([a.title, a.h1, a.password, a.content > 0, a.status, a.url === a.asked], ['Orders', 'Hello', false, true, 200, true])
  assert.equal((await read('<input type="password">')).arrival.password, true); assert.equal((await read('<div></div><p hidden>A</p>')).arrival.content, 0); assert.equal((await read('<input>')).arrival.content, 1); assert.equal((await read('<p>A</p>')).arrival.content, 1)
  const n = await read('<iframe></iframe><div><template shadowrootmode="open">x</template></div>'); assert.deepEqual([n.frames, n.shadows], [1, 1])
}])

// ---- neighbours.mjs
const neighbours = (name) => pathToFileURL(here(`./fixtures/neighbours/${name}.html`)).href
cases.push(['neighbours: each planted fault is found, at its size, and a pair that is gone is not there', async () => {
  const open = openWith(browser, 0), pairs = readPairs(readFileSync(here('./fixtures/neighbours/pairs.json'), 'utf8')), at = (name) => tryPairs(open, neighbours(name), pairs, readProject('{}'))
  const faults = await at('faults'), fine = await at('fine'), gone = (p) => p.tried.filter((t) => t.had.states[8].state === 'not there').map((t) => `${t.condition} ${t.value}`)
  assert.deepEqual(faults.findings.map((f) => `${f.condition} ${f.finding} ${f.element} ${f.other} ${f.fails} ${f.fine} ${f.before}`), [
    'normal corner #field #list null null null', 'normal corner #card #well null null null', 'normal left-edge #title #intro null null null', 'normal right-edge #total #sum null null null', 'normal baseline #name #price null null null',
    'normal same-height #save #cancel null null null', 'normal min-distance #save #cancel null null null', 'normal min-size #up #down null null null', 'narrow-window same-height #plan #side 900 901 holds',
  ])
  assert.deepEqual(faults.findings.slice(0, 5).map((f) => f.detail), ['#list is 12px round, rounder than the 8px of #field', 'the top left corner of #well is 10.4px round and 10px fits: 16px less a distance of 6px', 'the left edge of the text is at 16px and 18px', 'the right edge of the box is at 216px and 217px', faults.findings[4].detail])
  const hidden = [600, 599, 480, 320].map((v) => `narrow-window ${v}`)
  assert.deepEqual([fine.findings, fine.problems, fine.fine, fine.tried.length, gone(fine), gone(faults)], [[], [], true, 15, hidden, hidden])
}])

cases.push(['neighbours: without its rule a relation finds nothing, and the others still do', async () => {
  const pairs = readPairs(readFileSync(here('./fixtures/neighbours/pairs.json'), 'utf8')), normal = readProject('{"off":["narrow-window","narrow-container","large-text","long-labels","low-window"]}')
  const all = ['corner #list', 'corner #well', 'left-edge #intro', 'right-edge #sum', 'baseline #price', 'same-height #cancel', 'min-distance #cancel', 'min-size #down']
  const found = async (relations) => (await tryPairs(openWith(browser, 0), neighbours('faults'), pairs, normal, relations)).findings.map((f) => `${f.finding} ${f.other}`)
  assert.deepEqual(await found(), all)
  for (const gone of ['corner', 'left-edge', 'right-edge', 'baseline', 'same-height', 'min-distance', 'min-size']) {
    const { [gone]: rule, ...rest } = RELATIONS
    assert.ok(rule, gone); assert.deepEqual(await found(rest), all.filter((x) => !x.startsWith(`${gone} `)), `without ${gone}`)
  }
}])

cases.push(['neighbours: what is read of a part', async () => {
  const write = (html) => { const file = join(scratch, 'neighbours.html'); writeFileSync(file, `<!doctype html><meta charset="utf-8"><style>body { margin: 0; font: 16px Arial } div { width: 200px; height: 40px }</style>${html}`); return pathToFileURL(file).href }
  const read = async (html, a = '#a', b = '#b') => {
    const s = await openWith(browser, 0)(write(html), null)
    try { assert.equal(s.arrival.error, undefined); await s.run(readFileSync(here('./neighbours.js'), 'utf8')); const [got] = await s.run((p) => uiGeometryNeighbours.read(p), [{ parts: [a, b] }]); assert.equal(await s.run(() => document.documentElement.children.length), 2, 'the page is left as it was'); return got } finally { await s.close() }
  }
  const round = async (style) => (await read(`<div id="a" style="border-radius:${style}">A</div>`))[0].corners
  assert.deepEqual(await round('1px 2px 3px 4px'), [[1, 1], [2, 2], [3, 3], [4, 4]]); assert.deepEqual(await round('6px / 3px'), Array(4).fill([6, 3])); assert.deepEqual(await round('10%'), Array(4).fill([20, 4]))
  assert.deepEqual(await round('999px'), Array(4).fill([20, 20]), 'as drawn'); assert.deepEqual(await round('150px 150px 0 0'), [[20, 20], [20, 20], [0, 0], [0, 0]].map((c) => c.map((v) => v * 2))); assert.deepEqual(await round('110px 110px 0 0 / 10px 10px 0 0'), [[100, 9.09], [100, 9.09], [0, 0], [0, 0]]); assert.deepEqual(await round('0 0 110px 110px / 0 0 10px 10px'), [[0, 0], [0, 0], [100, 9.09], [100, 9.09]])
  assert.deepEqual(await round('30px 0 0 30px'), [[20, 20], [0, 0], [0, 0], [20, 20]]); assert.deepEqual(await round('0 30px 30px 0'), [[0, 0], [20, 20], [20, 20], [0, 0]])
  await assert.rejects(round('calc(10% + 1px)'), /cannot read the corners of #a: calc/)
  const [box] = await read('<div id="a" style="margin:3px 0 0 5.5px"></div>'); assert.deepEqual([box.box, box.text], [[5.5, 3, 200, 40], null])
  assert.deepEqual((await read('<div id="a" style="opacity:0">A</div><div id="b" hidden>B</div>')).map((p) => p.why), ['#a is not shown', '#b is not shown'])
  assert.deepEqual((await read('<div id="a" style="visibility:hidden">A</div><div id="b" style="width:0">B</div>')).map((p) => p.why), ['#a is not shown', '#b is not shown'])
  assert.deepEqual((await read('<div id="a" style="height:0">A</div>')).map((p) => p.why), ['#a is not shown', 'no element matches #b']); await assert.rejects(read('<p>A</p><p>B</p>', 'p'), /"p" names 2 elements; name one/)
  const [lines] = await read('<div id="a"><b style="visibility:hidden">mmmmmmmmm</b><br><span style="margin-left:9px">m</span><br> <span style="margin-left:40px">mmm</span><br><span style="margin-left:20px">m</span></div>')
  assert.equal(lines.text.left, 9); assert.ok(Math.abs(lines.text.right - 79.98) < 0.1, `the ends of all lines, not of the first or the last: ${lines.text.right}`); assert.ok(lines.text.baseline > 18, 'the first line that is shown')
  assert.ok((await read('<div id="a" style="white-space:pre">   <b>A</b></div>'))[0].text.left > 10, 'spaces are not the start of a text')
  // The baseline against a mark that the page itself sets on the line.
  const mark = '<i id="b" style="display:inline-block;width:1px;height:1px"></i>', face = (more) => `<style>@font-face { font-family: Odd; src: local("Arial"); ascent-override: 60% } @font-face { font-family: Odd; ${more}; src: local("Arial"); ascent-override: 150% }</style>`
  for (const [name, html] of Object.entries({
    size: `<div><span id="a" style="font-size:31px">A</span>${mark}</div>`, family: `${face('font-weight:900')}<div><span id="a" style="font-family:Odd">A</span>${mark}</div>`, weight: `${face('font-weight:700')}<div><span id="a" style="font-family:Odd;font-weight:700">A</span>${mark}</div>`,
    italic: `${face('font-style:italic')}<div><span id="a" style="font-family:Odd;font-style:italic">A</span>${mark}</div>`, stretch: `${face('font-stretch:50%')}<div><span id="a" style="font-family:Odd;font-stretch:50%">A</span>${mark}</div>`, 'line height': `<div><span id="a" style="line-height:50px">A</span>${mark}</div>`,
    'first line of two': `<div>${mark}<span id="a">A<br><b style="font-size:40px">B</b></span></div>`, 'a rule that hides': `<style>html > span { display: none !important }</style><div><span id="a">A</span>${mark}</div>`, 'a part inside': `<div><span id="a"><b style="font-size:30px">B</b> A</span>${mark}</div>`, 'rules for every element': `<style>* { font: 9px Times !important; vertical-align: top !important; display: block !important; padding: 5px !important } #a, #b { font: 24px Arial !important; vertical-align: baseline !important; display: inline-block !important; padding: 0 !important } style { display: none !important }</style><div><span id="a">A</span>${mark}</div>`,
  })) { const [a, b] = await read(html); assert.ok(Math.abs(a.text.baseline - b.box[1] - 1) < 0.05, `${name}: ${a.text.baseline} against ${b.box[1] + 1}`) }
}])

cases.push(['neighbours: the proposals name the planted faults first, in selectors that find them', async () => {
  const open = openWith(browser, 0), p = await proposeFor(open, neighbours('faults')), said = p.proposals.map((x) => `${x.state} ${x.pair.relation} ${x.pair.parts.join(' ')}`)
  assert.deepEqual([p.why, said], [null, ['fault left-edge #title #intro', 'fault corner #field #list', 'fault corner #card #well', 'fault baseline #name #price', 'fault same-height #save #cancel', 'holds baseline #save #cancel', 'holds same-height #up #down', 'holds left-edge #total #sum', 'holds baseline #plan #side']])
  const file = join(scratch, 'proposals.html'); writeFileSync(file, '<!doctype html><button popovertarget="m" style="border-radius:4px">Open</button><div id="m" style="border-radius:9px">A</div><p><input><input style="opacity:0"></p><section>\n<b>A</b></section><section>\n<b>B</b></section>')
  const own = await proposeFor(open, pathToFileURL(file).href); assert.deepEqual(own.proposals.map((x) => [x.state, x.pair.relation, ...x.pair.parts]), [['fault', 'corner', 'body > button', '#m']], 'a section without words of its own is no text')
}])

let playwright, failed = 0
try { playwright = findPlaywright([project, process.cwd()].filter(Boolean)) } catch (e) { cannot(`playwright failed to load: ${e.message}`) }
if (!playwright) cannot(`playwright does not resolve from ${project ?? process.cwd()}; pass --playwright <a project that has it>, or set NODE_PATH to its node_modules`)
try { browser = await playwright.chromium.launch() } catch (e) { cannot(`the browser did not start: ${String(e.message).split('\n')[0]}`) }
scratch = mkdtempSync(join(tmpdir(), 'geometry-conditions-'))
for (const [name, fn] of cases) {
  try { await fn(); console.log(`ok   ${name}`) } catch (e) { failed++; console.log(`FAIL ${name}: ${String(e.stack ?? e).split('\n    at ')[0].replace(/\s+/g, ' ')}`) }
}
await browser.close()
rmSync(scratch, { recursive: true, force: true })
console.log(`${cases.length} cases ran, ${failed} failed`)
process.exitCode = failed ? 1 : 0
