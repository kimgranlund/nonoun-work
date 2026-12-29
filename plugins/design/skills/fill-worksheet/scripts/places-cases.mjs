// What a spec may say about the places of a value, checked without a browser (T-1378). reconcile.test.mjs, which the
// gate runs, imports it. What the page does with a place is checked in a browser, by check.mjs.
//   node --test scripts/reconcile.test.mjs
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { page, problems } from './build.mjs'

const DEMO = JSON.parse(readFileSync(new URL('../assets/demo.worksheet.json', import.meta.url), 'utf8'))
const PLACE = { label: 'Card', width: 160, lines: 2 }
const spec = (places, templates) => ({ schema: 1, worksheet: 'w', title: 'T', round: 1, ...(templates ? { templates } : {}),
  records: [{ id: 'r', label: 'R', fields: [{ id: 'f', label: 'F', kind: 'fact', places }] }] })
const template = (html, css) => problems(spec([{ ...PLACE, template: 't' }], { t: { html, ...(css === undefined ? {} : { css }) } }))

test('the demo shows one value in two places, a plain frame and a template of the project', () => {
  assert.deepEqual(problems(DEMO), [])
  const { places } = DEMO.records[0].fields.find((f) => f.id === 'descriptor')
  assert.deepEqual(places.map((p) => [p.width, p.lines, p.template]), [[320, 2, undefined], [160, 2, 'project-card']])
})

test('the example in references/places.md builds', () => {
  const text = /```\n("templates": [\s\S]*?)```/.exec(readFileSync(new URL('../references/places.md', import.meta.url), 'utf8'))[1]
  const { templates, places } = JSON.parse(`{${text}}`)
  assert.deepEqual([problems(spec(places, templates)), places.length], [[], 2])
})

test('a place has a label, a width and a number of lines, and names a template the spec lists', () => {
  assert.deepEqual(problems(spec([PLACE, { ...PLACE, template: 't' }], { t: { html: '<p data-value></p>' } })), [])
  const one = (place, want) => { const out = problems(spec([place], {})); assert.equal(out.length, 1, String(out)); assert.match(out[0], want) }
  one({ width: 160, lines: 2 }, /missing label/); one({ label: 'Card', lines: 2 }, /missing width/); one({ label: 'Card', width: 160 }, /missing lines/)
  one({ ...PLACE, label: '' }, /label: shorter/); one({ ...PLACE, width: 0 }, /width: below 1/); one({ ...PLACE, width: '160' }, /width: expected integer/)
  one({ ...PLACE, lines: 0 }, /lines: below 1/); one({ ...PLACE, lines: 1.5 }, /lines: expected integer/); one({ ...PLACE, height: 9 }, /unknown key height/)
  one({ ...PLACE, template: 'card' }, /^r\/f: the place Card names the template card, which the spec does not list$/)
  one({ ...PLACE, template: 'constructor' }, /names the template constructor/)
  assert.match(problems(spec([]))[0], /places: fewer than 1/)
  assert.match(problems(spec([PLACE], { t: {} }))[0], /missing html/)
  assert.match(problems(spec([PLACE], { t: { html: '<p data-value></p>', js: 'x' } }))[0], /unknown key js/)
  assert.match(template('<p data-value></p>', 1)[0], /css: expected string/)
})

test('one element of a template carries data-value', () => {
  for (const html of ['<p data-value></p>', '<p class="a" data-value="">x</p>', '<P DATA-VALUE></P>', '<br/><b data-value/>', '<p data-value></p><b>a data-value here</b>', '<!-- <p data-value></p> --><p data-value></p>',
    '<textarea>x</textarea ><p data-value></p>', '<!-- <title> --><p data-value></p>', '<title-bar></title-bar><p data-value></p>', '<svg><style /></svg><p data-value></p>', '<TITLE><b data-value></TITLE><p data-value></p>', '<style>p { color: red }</style><p data-value></p><title>x</title>']) assert.deepEqual(template(html), [], html)
  for (const [html, n] of [['<p></p>', 0], ['data-value', 0], ['<p data-values></p>', 0], ['<!-- <p data-value></p> -->', 0], ['<p data-value></p><p data-value></p>', 2],
    ['<textarea data-value></textarea>', 0], ['<textarea><b></b><p data-value></p></textarea>', 0], ['<title>a</title><textarea><p data-value></p></textarea>', 0], ['<textarea class="a"><p data-value></p>', 0], ['<TextArea><p data-value></p></textarea>', 0], ...['template', 'textarea', 'title', 'style', 'noscript', 'noframes', 'noembed', 'xmp', 'plaintext'].map((x) => [`<${x}><p data-value></p></${x}>`, 0])]) {
    assert.deepEqual(template(html), [`template t: one element carries data-value, where the text goes; ${n} do (none counts in a comment or in an element such as template or textarea)`], html)
  }
})

test('a template that holds a script or loads something is refused, and the message names it', () => {
  const says = (html, css, what) => assert.deepEqual(template(html + '<p data-value></p>', css), [`template t: ${what}; a template is plain HTML and CSS that loads nothing (put an image or font in as a data: URL)`])
  says('<script>x()</script>', '', 'holds the element script'); says('<SCRIPT></SCRIPT>', '', 'holds the element SCRIPT'); says('<link rel="preconnect" href="//a.example">', '', 'holds the element link')
  says('<meta charset="utf-8">', '', 'holds the element meta'); says('<base href="/">', '', 'holds the element base'); says('<iframe></iframe>', '', 'holds the element iframe')
  says('<frame>', '', 'holds the element frame'); says('<object></object>', '', 'holds the element object'); says('<embed/>', '', 'holds the element embed')
  says('<b onclick="x()"></b>', '', 'holds the script attribute onclick'); says('<svg/onload=x()></svg>', '', 'holds the script attribute onload'); says('<b class="a"onfocus = x()></b>', '', 'holds the script attribute onfocus')
  says('<img src="a.png">', '', 'loads src="a.png'); says('<img src=//a.example/a.png>', '', 'loads src=//a.example/a.png'); says('<img srcset="a.png 2x">', '', 'loads srcset="a.png'); says("<video poster = '/p.png'></video>", '', "loads poster = '/p.png")
  says('', '@import "a.css";', 'loads @import'); says('', 'p { background: url(a.png) }', 'loads url(a.png)'); says('', 'p { background: url( "https://a.example/a.png" ) }', 'loads url( "https://a.example/a.png" )')
  says('<b style="background:url(a.png)"></b>', '', 'loads url(a.png)')
})

test('plain markup is no script and no load: a link, an image in a data: URL, a mask in the page, words that look like code', () => {
  const html = '<a href="https://a.example/" class="on-sale">Say once = more, src = path</a><img src="data:image/gif;base64,R0lGODlhAQABAAAAACw="><img src=data:image/gif;base64,R0lGODlhAQABAAAAACw=><scripted-tag></scripted-tag><p data-value></p>'
  assert.deepEqual(template(html, '@font-face { font-family: A; src: url("data:font/woff2;base64,AA") } p { background: url( data:image/png;base64,AA ); mask: url(#m) }'), [])
})

test('the page puts a template in a frame that runs no script and loads nothing', () => {
  const html = page(DEMO) // the browser cases show what each part stops; this row keeps the gate watching them
  assert.ok(html.includes("frame.setAttribute('sandbox', 'allow-same-origin');"))
  assert.ok(html.includes(`content="default-src \\'none\\'; style-src \\'unsafe-inline\\'; img-src data:; font-src data:"`))
  assert.ok(html.includes('frame.inert = true;'))
  assert.ok(html.includes("frame.setAttribute('scrolling', 'no');")) // a scroll bar would take width from the text
  assert.ok(html.indexOf('window.fwPlaces =') < html.indexOf("getElementById('fw-spec')"))
})

for (const [name, html, css] of [
  ['image-set', '', 'p { background: image-set("data:image/png;base64,AA" 1x, "a.png" 2x) }'],
  ['background', '<table background="a.png"></table>'],
  ['image', '<svg><image href="a.svg"/></svg>'],
  ['use', '<svg><use href="a.svg#part"/></svg>'],
  ['ping', '<a href="/" ping="/log">Home</a>'],
]) test('refuses and names ' + name, () => {
  const out = template(html + '<p data-value></p>', css)
  assert.equal(out.length, 1)
  assert.match(out[0], new RegExp('loads .*' + name))
})

test('internal SVG references, embedded images and ordinary links remain local or inert', () => {
  for (const html of ['<svg><use href="#part"/></svg>', '<svg><image href="data:image/png;base64,AA"/></svg>',
    '<a href="https://example.org">Link</a>', '<table background="data:image/png;base64,AA"></table>'])
    assert.deepEqual(template(html + '<p data-value></p>', 'p { background: image-set("data:image/png;base64,AA" 1x) }'), [])
})
