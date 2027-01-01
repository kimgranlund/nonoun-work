// node examples/linked/build.mjs [--check | --refresh <ui-geometry/references>]
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import assert from 'node:assert/strict'

const [mode, source] = process.argv.slice(2)
const path = name => new URL(name, import.meta.url)
const put = (name, data) => {
  if (mode === '--check') assert.equal(readFileSync(path(name), 'utf8'), data, 'Rebuild ' + name)
  else writeFileSync(path(name), data)
}
const kits = ['affine', 'nowind']
const cases = ['standard-14', 'small', 'standard', 'large', 'extra-large', 'spacious', 'pill-thirds']
if (mode === '--refresh') {
  const load = name => JSON.parse(readFileSync(join(source, name + '.json')))
  const release = load('published-defaults'), next = load('linked-candidates')
  const inputs = load('linked-spacing-cases').cases
  for (const kit of kits) {
    const linked = cases.map(id => {
      const { bodyPx: labelPx, borderPx: border } = inputs.find(c => c.id === id).inputs
      const { controlRadius: radius, iconMedium: iconBox, buttonHeight, buttonStart, buttonGap, buttonEnd } = next[kit].rows[id]
      return { id, labelPx, border, radius, iconBox, buttonHeight, buttonStart, buttonGap, buttonEnd }
    })
    const defaults = ['standard-14', 'standard'].map(id => {
      const { labelPx, border, radius, iconBox, buttonHeight, buttonStart, buttonGap, buttonEnd } = release[kit].rows[id]
      return { id, labelPx, border, radius, iconBox, buttonHeight, buttonStart, buttonGap, buttonEnd }
    })
    put('../' + kit + '/spacing.json', JSON.stringify({
      published: release[kit].packages, candidate: next[kit].packages, defaults, linked
    }, null, 2) + '\n')
  }
}

const [affine, nowind] = kits.map(kit => JSON.parse(readFileSync(path('../' + kit + '/spacing.json'))))
const title = 'How much room does a button need?'
const intro = 'A taller button gives its contents more room. In the linked design, one control unit is an eighth of the height. Use two units for each side and for the gap between parts. At 40px tall, that gives you 10px in all three places.'
const origin = 'Read from the inside of the border. Start runs to the icon box, gap runs from that box to the label, and end runs from the label to the other border. Both examples measure from the plus sign’s SVG box. In published Affine, part of that space comes from centering the icon in a square cell.'
const normalized = 'Both builds use the same text size, height and plus icon. The first row uses 14px text. With 16px text, the gap between separate controls stays at 8px throughout the height sweep.'
const thirds = 'On the pill, only the text end uses thirds. Add the height and radius, then divide by three. The icon still gets 8px on its side.'
const names = ['Affine', 'Nowind']
const groups = [
  ['defaults', 'Published defaults', 'Each kit chooses its own height. The plus sign sits inside the measured icon box.'],
  ['linked', 'Linked builds', normalized + ' ' + thirds]
]
function rows(key) {
  return affine[key].map((a, i) => {
    const b = nowind[key][i]
    assert.equal(a.id, b.id)
    assert.equal(a.labelPx, b.labelPx)
    if (key === 'linked') assert.equal(a.buttonHeight, b.buttonHeight)
    const line = a.labelPx + 'px text' + (key === 'linked' ? ' · ' + a.buttonHeight + 'px tall' : '') + (a.id === 'pill-thirds' ? ' · pill' : '')
    return { line, pair: [a, b] }
  })
}
const summary = r => r.buttonHeight + 'px tall · ' + [r.buttonStart, r.buttonGap, r.buttonEnd].join(' / ') + 'px'
const sources = [affine, nowind].map((kit, i) => names[i] + ' ' + kit.published[0].version).join(' and ') +
  ' are the npm releases. The linked builds are local candidates. These illustrations reproduce measurements with one typeface and color palette.'
const md = ['# ' + title, intro, origin, 'Each cell gives the height, then start / gap / end.']
for (const [key, name, note] of groups) {
  md.push('## ' + name, note, ['| Setting | Affine | Nowind |', '|---|---|---|',
    ...rows(key).map(({ line, pair }) => '| ' + [line, ...pair.map(summary)].join(' | ') + ' |')].join('\n'))
}
md.push(sources, '[Affine records](../affine/spacing.json) · [Nowind records](../nowind/spacing.json) · [Visual comparison](index.html)')
put('index.md', md.join('\n\n') + '\n')

function specimen(r, i) {
  const { labelPx, border, radius, iconBox, buttonHeight, buttonStart, buttonGap, buttonEnd } = r
  const style = 'font-size:' + labelPx + 'px;height:' + buttonHeight + 'px;border-width:' + border +
    'px;border-radius:' + radius + 'px;padding-inline:' + buttonStart + 'px ' + buttonEnd + 'px;gap:' + buttonGap + 'px'
  return `<figure><figcaption>${names[i]}</figcaption>
<div class="sample"><button type="button" disabled style="${style}"><span style="width:${iconBox}px">
<svg aria-hidden="true" viewBox="0 0 20 20"><path d="M3 10h14M10 3v14"/></svg></span>Add</button></div>
<div class="metric">${summary(r)}</div></figure>`
}
const sections = groups.map(([key, name, note]) => `<section id="${key}"><h2>${name}</h2><p>${note}</p>
${rows(key).map(({ line, pair }) => `<article><h3>${line}</h3><div class="pair">${pair.map(specimen).join('')}</div></article>`).join('\n')}</section>`)
put('index.html', `<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title}</title>
<style>
:root{color-scheme:light dark;--page:#fafafc;--ink:#191b28;--muted:#51586b;--paper:#fff;--rule:#d6d9e5;--accent:#353bb8;--wash:#ededff}
@media(prefers-color-scheme:dark){:root{--page:#17191f;--ink:#f4f5fb;--muted:#bec3d5;--paper:#242831;--rule:#45495b;--accent:#b6bcff;--wash:#292f4c}}
*{box-sizing:border-box}body{background:var(--page);color:var(--ink);margin:auto;padding:4vw;max-width:960px;font:16px/1.55 system-ui}
nav,footer{display:flex;gap:1rem;flex-wrap:wrap}a{color:var(--accent);text-underline-offset:.25em}
h1,h2,h3{line-height:1.12;letter-spacing:-.035em;margin:1em 0 .5em}h1{font-size:clamp(2.3rem,6vw,4.3rem);max-width:17ch}
p{color:var(--muted);max-width:72ch}article,section,footer{border-top:1px solid var(--rule);margin:2rem 0}
h2{font-size:1.85rem}h3{font-size:1rem;letter-spacing:0;margin-bottom:1em}
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
figure{background:var(--paper);border-radius:14px;text-align:center;padding:18px 4px;margin:0}
#linked figure{background:var(--wash)}figcaption{font-weight:600}.sample{height:78px;display:grid;place-items:center}
button,span{display:inline-flex;align-items:center;justify-content:center}button{border:solid transparent;color:var(--page);background:var(--ink);font:500 1em/1.25 system-ui;padding-block:0;opacity:1}
#linked button{background:var(--accent)}svg{width:1.25em;height:1.25em;stroke:currentColor;stroke-width:1.7}
.metric{font-size:.9rem;font-variant-numeric:tabular-nums;color:var(--muted)}footer{padding-top:1em}
@media(max-width:520px){.pair{gap:6px}.metric{font-size:.82rem}figure{padding:12px 2px}}
@media(max-width:275px){.pair{grid-template-columns:1fr}}
</style>
<body><main><nav><a href="#defaults">Published defaults</a><a href="#linked">Linked builds</a><a href="index.md">Markdown</a></nav>
<h1>${title}</h1><p>${intro}</p><p>${origin}</p><strong>Height · Start / Gap / End</strong>
${sections.join('\n')}<p>${sources}</p></main>
<footer><a href="../affine/spacing.json">Affine records</a><a href="../nowind/spacing.json">Nowind records</a></footer></body></html>
`)
