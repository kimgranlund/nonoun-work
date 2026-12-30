// The first part of a proof: drawings at real size beside real type, in their slots and on a selected surface.
import { readFileSync } from 'node:fs'
import { escape, positive, requireValue } from './input.mjs'

const isPair = v => Array.isArray(v) && v.length === 2 && v.every(positive)
const isText = v => typeof v === 'string' && v.trim() !== ''
// The first four bytes of TrueType, OpenType, WOFF and WOFF2.
const SIGNATURES = ['00010000', '4f54544f', '774f4646', '774f4632']
const GUIDES = [['baseline', 'Baseline (solid)'], ['x-height', 'x-height (dashed)'], ['cap-height', 'Cap height (dotted)'],
  ['slot', 'Slot (solid box)'], ['target', 'Target (dashed box)']]

function loadFont(font, locate) {
  requireValue(isText(font?.family) && isText(font.file), 'Type specimen: expected a font family and a font file')
  requireValue(positive(font.weight) && font.weight <= 1000 && positive(font.size) && positive(font.lineHeight) &&
    Number.isFinite(font.letterSpacing), 'Type specimen: invalid font weight, size, letterSpacing or lineHeight')
  let bytes
  try { bytes = readFileSync(locate(font.file)) } catch {
    throw new Error('Type specimen: cannot read the font file ' + locate(font.file))
  }
  requireValue(SIGNATURES.includes(bytes.toString('hex', 0, 4)),
    'Type specimen: not a TrueType, OpenType, WOFF or WOFF2 file: ' + locate(font.file))
  return bytes.toString('base64')
}

// Runs in the page. It waits for the one font, measures its letters and only then frees the three type guides.
const script = `(async () => {
  const root = document.querySelector('.type'), status = root.querySelector('.font-status')
  try {
    const [face] = document.fonts
    await face.load()
    const css = getComputedStyle(root.querySelector('.text')), pen = document.createElement('canvas').getContext('2d')
    pen.font = [css.fontWeight, css.fontSize, css.fontFamily].join(' ')
    root.style.setProperty('--x-height', pen.measureText('x').actualBoundingBoxAscent + 'px')
    root.style.setProperty('--cap-height', pen.measureText('H').actualBoundingBoxAscent + 'px')
    for (const input of root.querySelectorAll('input:disabled')) input.disabled = false
    status.textContent = status.dataset.loaded
    status.classList.remove('warning')
  } catch { status.textContent = status.dataset.failed }
})()`

const css = (font, data) => {
  const family = '"' + font.family.replace(/[^\p{L}\p{N} _-]/gu, c => '\\' + c.codePointAt(0).toString(16) + ' ') + '"'
  return `@font-face{font-family:${family};font-weight:${font.weight};src:url(data:font/sfnt;base64,${data})}
.type{margin:24px 0 48px}.type h3{font-size:18px;line-height:24px;margin:32px 0 8px}
.type .light{--fg:#202020;--bg:#fff;--line:#c23d0a;--box:#2365bc}.type .dark{--fg:#f0efe9;--bg:#202020;--line:#ff8a5c;--box:#7db4ff}
.band{display:grid;grid-template-columns:repeat(3,1fr);width:round(down,100%,24px);background:var(--bg);color:var(--fg);print-color-adjust:exact}
.cell{display:flex;align-items:center;gap:8px;padding:12px 8px;overflow:clip}
.target,.slot,.surface{display:grid;place-items:center;flex:none}
.text{font:${font.weight} ${font.size}px/${font.lineHeight}px ${family};letter-spacing:${font.letterSpacing}px}
.mark{display:inline-block;position:relative}
.mark i{display:none;position:absolute;left:-2000px;width:4000px;border-top:1px solid var(--line)}
.mark .x-height{top:calc(-1px - var(--x-height));border-top-style:dashed}
.mark .cap-height{top:calc(-1px - var(--cap-height));border-top-style:dotted}
#guide-baseline:checked~.row .baseline{display:block}
#guide-x-height:checked~.row .x-height{display:block}
#guide-cap-height:checked~.row .cap-height{display:block}
#guide-slot:checked~.row .slot{outline:1px solid var(--box)}
#guide-target:checked~.row .target{outline:1px dashed var(--box)}
.type p{margin:4px 0}.type p.cell{overflow-wrap:anywhere;min-width:0}.type h4{margin:16px 0 4px}.type label{margin-right:16px}.font-status.warning{background:#8f1d0c;color:#fff;padding:8px 12px}
.slots .slot{background:color-mix(in srgb,var(--fg) 14%,var(--bg))}
.selected{color:var(--bg);background:var(--fg)}
@media(max-width:860px){.band{grid-template-columns:1fr}}
`
}

const ROLES = ['current', 'trial', 'neighbour']

function row(spec, draw) {
  requireValue(isText(spec?.label), 'Type specimen: a row needs a label')
  const [slot, other] = Array.isArray(spec.slots) ? spec.slots : []
  requireValue(isPair(slot) && isPair(other) && slot.join() !== other.join() && spec.slots.length === 2,
    'Type specimen: expected two different slots, each [width, height] in CSS px')
  requireValue(isPair(spec.target), 'Type specimen: expected a target [width, height] in CSS px')
  // A new meaning has no current drawing. The other two are required.
  const art = Object.fromEntries(ROLES.map(role => {
    if (role === 'current' && spec.current === undefined) return [role, null]
    const drawing = draw(spec[role])
    return [role, { ...drawing, native: drawing.svg(drawing.ink, drawing.size / drawing.box[1]) }]
  }))
  const size = ([w, h]) => `width:${w}px;height:${h}px`
  const inSlot = (role, box) => art[role] ? `<div class="slot" style="${size(box)}">${art[role].native}</div>` : 'No current drawing'
  const both = (name, cells) => ['light', 'dark'].map(theme =>
    `<div class="band ${name} ${theme}">${cells.map(c => `<div class="cell">${c}</div>`).join('')}</div>`).join('')
  const captions = lines => `<div class="band">${lines.map(line => `<p class="cell">${line}</p>`).join('')}</div>`
  const names = ROLES.map(role => {
    if (!art[role]) return 'current · none'
    const { size, caption } = art[role]
    return `${role} · ${escape(spec[role])} · ${size} CSS px high · ${escape(caption ?? 'single drawing, no range specified')}`
  })
  const lines = '<i class="baseline"></i><i class="x-height"></i><i class="cap-height"></i>'
  const text = `<div class="text"><span class="mark">${lines}</span>${escape(spec.label)} HOx 0123456789</div>`
  const facts = [['Correction', spec.correction], ['Stays fixed', spec.keptFixed], ['Note', spec.note]]
    .filter(([, value]) => value !== undefined).map(([name, value]) => `<p>${name}: ${escape(value)}</p>`).join('')
  const html = `<div class="row"><h3>${escape(spec.label)} · ${escape(spec.trial)}</h3>
${both('beside', ROLES.map(role => art[role] ? `<div class="target" style="${size(spec.target)}">${inSlot(role, slot)}</div>${text}` : inSlot(role)))}
${captions(names)}${facts}
<h4>Two drawings, one slot</h4>${both('slots same-slot', ['current', 'trial'].map(role => inSlot(role, slot)))}
<p>${escape(spec.current ?? 'none')} and ${escape(spec.trial)}, both in ${slot.join(' × ')} CSS px</p>
<h4>One drawing, two slots</h4>${both('slots same-drawing', [slot, other].map(box => inSlot('trial', box)))}
<p>${escape(spec.trial)}, unchanged, in ${slot.join(' × ')} and ${other.join(' × ')} CSS px</p>
<h4>Selected surface</h4>${both('sample', ROLES.map(role => art[role]
    ? `<div class="surface" style="${size(spec.target)}">${art[role].native}</div><div class="surface selected" style="${size(spec.target)}">${art[role].native}</div>` : inSlot(role)))}
<p>Sample, not a control. At rest, then selected: the same drawing with foreground and surface reversed.</p></div>`
  const { current, trial } = art
  const registered = current?.size === trial.size && current.box.join() === trial.box.join()
  return { html, overlay: registered ? [spec.current, spec.trial] : null }
}

export function typeSpecimen({ font, rows }, draw, locate) {
  const data = loadFont(font, locate)
  requireValue(Array.isArray(rows) && rows.length, 'Type specimen: expected at least one row')
  const parts = rows.map(spec => row(spec, draw))
  const name = escape(font.family)
  const setting = `${name}, weight ${font.weight}, ${font.size}/${font.lineHeight} px, letter spacing ${font.letterSpacing} px`
  const inputs = GUIDES.map(([id, label], i) =>
    `<input type="checkbox" id="guide-${id}" autocomplete="off"${i < 3 ? ' disabled' : ''}><label for="guide-${id}">${label}</label>`)
  const html = `<section class="type"><h2>Beside real type</h2>
<p class="font-status warning" data-loaded="Font loaded: ${setting}." data-failed="The font ${name} did not load. The text below is in another font. Do not judge the icons against it.">The font ${name} was not checked, because the script of this page has not run. The text below can be in another font.</p>
${inputs.join('\n')}
${parts.map(part => part.html).join('\n')}</section>
<script>${script}</script>
`
  return { css: css(font, data), html, overlays: parts.map(part => part.overlay).filter(Boolean) }
}
