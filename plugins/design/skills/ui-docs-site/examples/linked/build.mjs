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
const read = name => readFileSync(path(name), 'utf8')
const names = ['Affine', 'Nowind']
const title = 'Sizing in steps'
const intro = 'At 16px text, one text step is 4px. Raise a linked control from 32px to 40px and its default padding and part gap grow from 8px to 10px. The gap between controls stays at 8px.'
const origin = 'Height includes both borders. Measure padding from the inside of the border to the first or last part. Measure the part gap from the SVG box to the label box, and the control gap between outside borders. Classic Affine centers the icon in a cell, so some of the measured space comes from that cell.'
const thirds = 'Adaptive padding uses (height + radius) ÷ 3 only where text touches an end. Cap the radius at half the height. At 32px, square corners give 10.67px and a pill gives 16px. Icon ends and gaps keep their own settings.'
const exceptions = 'Affine’s inline text action keeps flush ends. In the Affine candidate, new designs start linked. Older designs without a profile stay classic. In Nowind at 16px, choosing Roomy (1.25×) increases the control gap from 8px to 10px. The fixed gap-2 utility stays at 8px. A 12px form gap leaves 4px between label and field, even in a wrapper. Setting row-gap directly to 12px leaves 16px below a direct label. In both kits, treat height as a minimum for wrapping text.'
const versions = (k, key) => names[k] + ' ' + [affine, nowind][k][key][0].version
const sources = [0, 1].map(k => versions(k, 'published')).join(' and ') + ' are published npm baselines. Linked measurements use local candidates (' +
  [0, 1].map(k => versions(k, 'candidate')).join(', ') + '). Nowind’s site has linked controls. The Affine site and npm packages still use earlier builds.'
const groups = [
  ['defaults', 'Published defaults', 'Both kits choose their own height and spacing. Read each example as height · start padding / part gap / end padding.'],
  ['linked', 'Linked builds', 'These opt-in candidates agree at the same type size and height. The last pair uses a 2px border and adaptive padding at the text end.']
]
function rows(key) {
  return affine[key].map((a, i) => {
    const b = nowind[key][i]
    assert.equal(a.id, b.id)
    assert.equal(a.labelPx, b.labelPx)
    if (key === 'linked') assert.deepEqual(a, b, 'Update linked comparison for differing measurements')
    const line = a.labelPx + 'px text' + (key === 'linked' ? ' · ' + a.buttonHeight + 'px tall' : '') + (a.id === 'pill-thirds' ? ' · pill' : '')
    return { line, pair: [a, b] }
  })
}
const summary = r => r.buttonHeight + 'px tall · ' + [r.buttonStart, r.buttonGap, r.buttonEnd].join(' / ') + 'px'
const small = affine.linked.find(r => r.id === 'standard-14')
const type = 'At ' + small.labelPx + 'px, a 1.25 label line is ' + small.iconBox + 'px. The small, medium and large icons measure ' +
  [small.labelPx, small.iconBox, small.labelPx * 1.5].join(' / ') + 'px. The ' + small.buttonHeight + 'px height includes a ' + small.border + 'px border. Centering the medium icon leaves 5.25px to the outside edge and 4.25px to the inside.'
const rules = 'Divide type size by four for a text step. One control unit is height divided by eight. Use two control units for padding and each part gap. Multiply one text step by layout density for a layout unit. Two layout units separate controls.'
const md = ['# ' + title, '[Interactive guide](index.html) · [Print or save a PDF](index.html#print)', sources, intro, rules, type, origin, thirds]
for (const [key, name, note] of groups) {
  md.push('## ' + name, note, ['| Setting | Affine | Nowind |', '|---|---|---|',
    ...rows(key).map(({ line, pair }) => '| ' + [line, ...pair.map(summary)].join(' | ') + ' |')].join('\n'))
}
md.push('## Try one region', exceptions,
  'Use `class="scope"` with `data-profile="linked"` in Affine or `data-spacing="linked"` in Nowind. Set `--control-height-steps: 10` at 16px for a 40px control. [Copy either example](index.html#code).',
  '[Affine records](../affine/spacing.json) · [Nowind records](../nowind/spacing.json)')
put('index.md', md.join('\n\n') + '\n')

const plus = '<svg aria-hidden="true" viewBox="0 0 20 20"><path d="M3 10h14M10 3v14"/></svg>'
function specimen(r, i) {
  const { labelPx, border, radius, iconBox, buttonHeight, buttonStart, buttonGap, buttonEnd } = r
  const style = 'font-size:' + labelPx + 'px;height:' + buttonHeight + 'px;border-width:' + border +
    'px;border-radius:' + radius + 'px;padding-inline:' + buttonStart + 'px ' + buttonEnd + 'px;gap:' + buttonGap + 'px;--icon:' + iconBox + 'px'
  return `<figure><figcaption>${names[i]}</figcaption>
<button disabled class="sample" style="${style}">${plus}<span>Add</span></button>
<div class="metric">${summary(r)}</div></figure>`
}
const sections = groups.map(([key, name, note]) => `<section id="${key}"><h2>${name}</h2><p>${note}</p>
${rows(key).map(({ line, pair }) => `<article><h3>${line}</h3>${pair.map(specimen).join('')}</article>`).join('\n')}</section>`)
const records = JSON.stringify({ defaults: [affine.defaults, nowind.defaults], linked: affine.linked }).replaceAll('<', '\\u003c')
const values = { title, sources, intro, origin, thirds, exceptions, type, rules, plus, records,
  sections: sections.join('\n'), css: read('guide.css'), script: read('guide.js') }
put('index.html', read('guide.html').replace(/{{(\w+)}}/g, (_, key) => {
  assert.ok(Object.hasOwn(values, key), key)
  return values[key]
}))
