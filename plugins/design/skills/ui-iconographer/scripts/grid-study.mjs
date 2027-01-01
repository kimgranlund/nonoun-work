import './node-version.mjs';
// Original teaching artwork. Coordinates below are in specimen CSS pixels.
// Scale into the master before applying the grid and cabinet keylines.
import { realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

const ink = '#20211f', paper = '#f6f4ea', red = '#f34c23', blue = '#2947ab'
const repeat = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join('')
const box = (x, y, w, h, r, c) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}"/>`
const disc = (x, y, r, c) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`
const shape = (d, c) => `<path d="${d}" fill="${c}"/>`
const pen = (d, w, c) => `<path d="${d}" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>`

// Each keyline bounds the main cabinet, excluding antenna, feet and scenery.
export const tiers = [
  ['Micro symbol', 32, 32, 8, [0, 3, 8, 5], 'Keep the antenna and one open speaker. Check the diagonal still meets the box.'],
  ['Symbol', 32, 32, 12, [1, 4, 10, 7], 'Add a tuning slit. Keep a full pixel of ink between the slit and the speaker.'],
  ['Glyph', 32, 32, 16, [1, 5, 14, 10], 'Open the case into an outline. Keep the tuning mark and dial separate.'],
  ['Icon', 32, 32, 24, [2, 8, 20, 14], 'Separate the band and dial. Balance a round speaker against straight slots.'],
  ['Detailed icon', 32, 32, 32, [2, 10, 28, 20], 'Cut the grille into slots and add feet. Keep the smallest gap clear at 1×.'],
  ['Pictogram', 64, 512, 64, [4, 20, 56, 38], 'Group perforations under one circular contour. The red cabinet carries the silhouette.'],
  ['Spot illustration', 128, 1024, 128, [10, 46, 99, 68], 'Turn the cabinet to show its depth. Use the shadow to seat it and arcs to suggest reception.'],
  ['Editorial illustration', 256, 2048, 256, [28, 111, 166, 114], 'Place the receiver in a city at dusk. Follow the antenna back to the broadcast tower.']
].map(([name, cells, master, px, cabinet, note]) => ({
  name, cells, master, step: master / cells, px, cabinet, note
}))

// At 16, 24 and 32 px the antenna starts on the upper-left quadratic,
// tangent to its centreline. The equal-width rim contains the entire round cap.
function small(i) {
  const k = 'currentColor', p = 'var(--stock, #f6f4ea)'
  switch (i) {
    case 0: return pen('M1.5 3.5l5-3', 1, k) + box(0, 3, 8, 5, 1, k) + disc(2.5, 5.5, 1.5, p)
    case 1: return pen('M2 4.5l7-4', 1, k) + box(1, 4, 10, 7, 1, k) + disc(4.5, 7.5, 2, p) + box(8, 6, 2, 1, 0, p)
    case 2: return pen('M2.12159 5.69039L11.5 0.5 M3 5.5h10q1.5 0 1.5 1.5v6q0 1.5-1.5 1.5H3q-1.5 0-1.5-1.5V7q0-1.5 1.5-1.5Z', 1, k)
      + disc(6, 10, 3, k) + box(10, 7, 3, 1, 0, k) + disc(11.5, 11.5, 1.5, k)
    case 3: return pen('M3.62532 9.06856L17 1 M5 8.75h14q2.25 0 2.25 2.25v8q0 2.25-2.25 2.25H5q-2.25 0-2.25-2.25v-8Q2.75 8.75 5 8.75Z', 1.5, k)
      + disc(8.5, 15, 4, k) + pen('M14.5 12h4 M14.5 15h4', 1.5, k) + disc(15, 18.25, 1, k) + disc(18.25, 18.25, 1, k)
    case 4: return pen('M3.84451 11.24527L21 2 M5 11h22q2 0 2 2v14q0 2-2 2H5q-2 0-2-2V13q0-2 2-2Z M6 30h3 M23 30h3', 2, k)
      + [6, 10, 12, 10, 6].map((h, j) => box(6 + j * 2.5, 20 - h / 2, 1.5, h, .75, k)).join('')
      + box(20, 14, 6, 3, .5, k) + disc(23, 23, 3, k) + box(22.5, 20.5, 1, 2, .5, p)
  }
}

function grille(x, y, r, n) {
  const pitch = r / (n + .5)
  let holes = ''
  for (let a = -n; a <= n; a++) {
    for (let b = -n; b <= n; b++) {
      if (Math.hypot(a, b) <= n) holes += disc(a, b, .28, '#575650')
    }
  }
  return disc(x, y, r, ink) + `<g transform="translate(${x} ${y}) scale(${pitch})">${holes}</g>`
}

function pictogram() {
  return pen('M10 21L40 4', 2, ink) + disc(40, 4, 2, ink) + box(8, 56, 9, 5, 1, ink)
    + box(47, 56, 9, 5, 1, ink) + box(43, 17, 10, 4, 1, ink) + box(4, 20, 56, 38, 5, red)
    + grille(23, 39, 14, 4) + box(41, 26, 14, 6, 1, ink) + box(49, 26, 2, 6, 0, paper)
    + disc(48, 44, 7, paper) + pen('M48 44l3-3', 2, ink)
}

function cabinet() {
  return shape('M10 51L23 40H119L109 52Z', '#ff9163') + shape('M104 46l15-6v66l-13 8Z', '#a72e19')
    + box(10, 46, 99, 68, 5, red) + box(17, 114, 13, 4, 1, ink) + box(89, 114, 13, 4, 1, ink)
    + box(77, 37, 16, 6, 1, ink) + pen('M21 43L74 10', 2.5, ink) + disc(74, 10, 2.5, ink)
    + box(17, 40, 9, 5, 1, ink) + grille(46, 80, 28, 7) + box(79, 55, 24, 10, 1, ink)
    + repeat(11, i => box(81 + 2 * i, 56, .7, i % 5 ? 2 : 4, 0, paper)) + box(94, 55, 1.5, 10, 0, red)
    + disc(91, 85, 11, ink) + disc(91, 83, 11, paper) + pen('M91 83l5-5', 2, ink)
    + repeat(2, i => disc(85 + 12 * i, 103, 4, ink) + disc(85 + 12 * i, 102, 3, paper))
    + repeat(6, i => pen(`M112 ${68 + i * 4}l4-2`, 1.5, ink))
}

function waves(x, y, colour) {
  return `<g transform="translate(${x} ${y})">` + [8, 14, 20].map(r =>
    pen(`M${r * .8} ${-r * .6}a${r} ${r} 0 0 1 0 ${r * 1.2}`, 2, colour)).join('') + '</g>'
}

function editorial() {
  return box(0, 0, 256, 256, 0, '#f5d4a4') + disc(185, 67, 52, red)
    + pen('M166 134L195 47l29 87M178 100h34l-27-22h20l-27 22 35 30M195 47V28', 2, ink)
    + disc(195, 28, 4, ink) + waves(195, 28, ink) + '<g transform="translate(390 0) scale(-1 1)">' + waves(195, 28, ink) + '</g>'
    + repeat(17, i => {
      const y = 78 + (i * 19 % 34) + (i > 8 ? 30 : 0)
      return box(i * 15, y, 16, 190 - y, 0, blue) + repeat(3, j => box(4 + i * 15, y + 6 + j * 6, 6, 2, 0, '#f5d4a4'))
    })
    + box(0, 161, 256, 95, 0, paper) + shape('M0 230l30-25h176l-25 31H0Z', blue)
    + pen('M196 198c67 0 63 45 12 45h-41', 3, ink) + box(154, 239, 18, 8, 2, ink)
    + box(143, 241, 12, 4, 0, ink) + '<g transform="translate(11 34) scale(1.675)">' + cabinet() + '</g>'
}

function drawing(i) {
  if (i < 5) return small(i)
  if (i === 5) return pictogram()
  if (i === 6) return shape('M2 123l21-15h100l-21 15Z', blue) + waves(89, 18, blue) + cabinet()
  return editorial()
}

function specimen(i, width, guides = false) {
  const { name, cells, master, step, px, cabinet } = tiers[i]
  const scale = master / px
  const lines = guides ? `<g class="grid" stroke="#456075" opacity=".32" stroke-width="${master / 700}">` +
    repeat(cells + 1, j => `<path d="M${j * step} 0V${master}M0 ${j * step}H${master}"/>`) + '</g>' +
    `<g class="keyline" fill="none" stroke="#008ba8" stroke-width="${master / 235}" stroke-dasharray="${master / 55} ${master / 100}">` +
    `<rect x="${cabinet[0] * scale}" y="${cabinet[1] * scale}" width="${cabinet[2] * scale}" height="${cabinet[3] * scale}"/></g>` : ''
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${width}" viewBox="0 0 ${master} ${master}" role="img" aria-label="Radio · ${name}">` +
    `<g transform="scale(${scale})">${drawing(i)}</g>${lines}</svg>`
}

const number = i => String(i + 1).padStart(2, '0')
function sheet() {
  function label(x, y, text, size = 15, face = 'monospace') {
    return `<text x="${x}" y="${y}" font-size="${size}" font-family="${face}" fill="${ink}">${text}</text>`
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 820" color="${ink}" width="1200" height="820" role="img" aria-label="Portable radio drawn in eight tiers at a common scale">` +
    box(0, 0, 1200, 820, 0, paper) + label(32, 38, 'UI ICONOGRAPHER   /   01     +     COMMON SCALE') +
    label(32, 99, 'One radio, eight drawings', 54, 'Arial, sans-serif') + label(904, 94, 'CELLS   /   INTENDED SIZE') +
    repeat(8, i => {
      const t = tiers[i]
      return `<g transform="translate(${32 + (i % 4) * 288} ${130 + Math.floor(i / 4) * 340})">` +
        box(0, 0, 272, 1, 0, ink) + label(0, 25, number(i) + '   /   ' + t.cells + ' × ' + t.cells + '    ' + t.px + ' px') +
        '<g transform="translate(34 47)">' + specimen(i, 204) + '</g>' +
        label(0, 298, t.name, 24, 'Arial, sans-serif') + '</g>\n'
    }) + '</svg>'
}

// Simplified silhouettes for checking composition only. Keep all artwork unmasked.
function launcher(tv = false) {
  const w = tv ? 800 : 1024, h = tv ? 480 : 1024
  const pose = tv ? 'translate(164 4) scale(.46)' : 'translate(0 0)'
  return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="App icon sketch of a radio">` +
    box(0, 0, w, h, 0, red) + `<g transform="${pose}">` +
    '<g class="case">' + shape('M223 420L713 137Q742 121 756 147Q768 170 743 185L263 461Z', ink) +
    box(144, 350, 736, 466, 88, ink) + '</g><g class="face">' +
    disc(395, 583, 167, paper) + box(617, 445, 176, 57, 18, paper) +
    disc(705, 638, 93, paper) + '</g></g></svg>'
}

function page() {
  return `<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>One radio, eight drawings · UI Iconographer</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:${paper};color:${ink};font:16px/1.42 Arial,sans-serif}
main{max-width:1280px;margin:auto;padding:0 clamp(16px,4vw,52px) 64px}
header,.bar,.tools,.item,.native,.pair{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
header,.bar{border-bottom:1px solid;padding:16px 0}
small,button,.meta,a{font:12px/1.4 ui-monospace,monospace}
small{text-transform:uppercase;letter-spacing:.13em}a{color:inherit;text-underline-offset:3px}
h1,h2,h3{font-weight:600;line-height:1;letter-spacing:-.055em}
h1{font-size:clamp(42px,6vw,84px);margin:.5em 0 .22em}
h2{font-size:clamp(32px,4vw,56px);margin:.45em 0}
h3{font-size:26px;margin:.5em 0}
p{max-width:62ch;margin:0 0 16px}
button{background:#e4e2d9;border:0;color:inherit;border-radius:7px;padding:5px 8px;min-height:28px;cursor:pointer}
button:hover{background:#dad7cc}button[aria-pressed=true]{background:${ink};color:${paper}}
button:focus-visible,a:focus-visible{outline:3px solid ${blue};outline-offset:3px}
.cards,.masks{display:grid;grid-template-columns:repeat(4,1fr);gap:22px 14px;margin:16px 0}
.card{background:none;border-radius:0;text-align:left;border-top:1px solid #aaa99f;padding:8px 0;min-width:0}
.card:hover{--stock:#dad7cc}.card[aria-current=true]{border-color:${red};box-shadow:0 -3px ${red}}
.card[aria-current=true] b{color:#b43312}
.card strong{font:600 clamp(16px,1.6vw,22px)/1.2 Arial,sans-serif;letter-spacing:-.04em;display:block}
.preview{display:grid;place-items:center;height:clamp(180px,16vw,210px);margin:8px 0}
body:not(.actual) .preview svg{width:min(92%,180px);height:auto}
body.actual .preview{height:266px;overflow:auto}
body.actual .preview svg{max-width:none}
body.actual .cards{grid-template-columns:repeat(auto-fit,minmax(min(100%,266px),1fr))}
section{padding-top:26px;margin-top:28px;border-top:1px solid}
.inspector{display:grid;grid-template-columns:1fr 1fr;gap:5%;align-items:center;margin:24px 0}
.board{width:100%;max-width:520px;margin:auto}
.board svg{display:block;width:100%;height:auto;overflow:visible}
.hide-grid .grid,.hide-key .keyline{display:none}
.native{padding:20px 8px;justify-content:center;gap:18px;background:#eeebe1;min-height:94px;margin:12px 0;overflow:auto}
.native:not(.dark){--stock:#eeebe1}
.dark{background:${ink};color:${paper};--stock:${ink}}
article .item{border-top:1px solid #c7c5bd;padding:7px 0}
.fits{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:24px;margin-top:18px}
.samples{display:grid;grid-template-columns:1fr 1fr;gap:6px;text-align:center}
.samples canvas{display:block;width:128px;height:auto;image-rendering:pixelated;margin:auto}
.samples div{min-width:0;overflow:auto;background:${paper};padding:8px 0;border-top:1px solid #c7c5bd}
.samples svg{display:block;margin:14px auto}
.masks{grid-template-columns:1fr 1fr 1fr 1.667fr;align-items:end}
.masks svg{width:100%;display:block;margin-bottom:14px}
.round svg{border-radius:23%}.circle svg{border-radius:50%}.tv svg{border-radius:6% / 10%}
.masks.raw svg{border-radius:0}
.masks[data-plane="background"] g,.masks[data-plane="case"] .face,.masks[data-plane="face"] .case{display:none}
.masks[data-plane="case"] svg>rect,.masks[data-plane="face"] svg>rect{fill:#ccc9bf}
@media(max-width:800px){.cards,.masks{grid-template-columns:repeat(2,1fr)}.inspector{grid-template-columns:1fr;gap:14px}.preview{height:clamp(130px,42vw,200px)}.tv{grid-column:span 2}.card .meta{font-size:11px}}
</style>
<main>
<header><small>UI Iconographer &nbsp; / &nbsp; Study 01</small><div class="tools"><a href="#proof">construction</a><a href="#fit">pixel fit</a><a href="#app">app icons</a></div></header>
<h1>One radio, eight drawings</h1>
<p>The first five drawings share a 32 × 32 grid. Follow the antenna, speaker and tuning dial as the size changes. Select a drawing to inspect its grid or switch to actual size at 100% browser zoom.</p>
<div class="bar"><small>01 &nbsp; / &nbsp; Detail tiers</small><div class="tools"><button id="common" aria-pressed="true">equal boxes</button><button id="actual" aria-pressed="false">actual size</button></div></div>
<div class="cards">${repeat(8, i => {
    const t = tiers[i]
    return `<button class="card" aria-controls="proof" aria-current="${i === 3}" data-px="${t.px}">
<span class="pair meta"><b>${number(i)}</b> ${t.cells} × ${t.cells} cells · ${t.px} px</span>
<span class="preview">${specimen(i, 180)}</span><strong>${t.name}</strong></button>`
  })}</div>
<section id="proof">
<div class="pair"><small>02 &nbsp; / &nbsp; Construction</small>
<div class="tools"><button id="prev" aria-label="Previous drawing">←</button><button id="next" aria-label="Next drawing">→</button>
<button id="grid" aria-pressed="true">grid</button><button id="key" aria-pressed="true">cabinet keyline</button></div></div>
<div aria-live="polite">${repeat(8, i => {
    const t = tiers[i]
    return `<article ${i === 3 ? '' : 'hidden'} id="tier-${i + 1}"><div class="inspector">
<div class="board">${specimen(i, 480, true)}</div>
<div><small>${number(i)} &nbsp; / &nbsp; ${t.px} CSS px</small><h2>${t.name}</h2><p>${t.note}</p>
<div class="meta">${[['master', t.master + ' × ' + t.master + ' units'], ['grid', t.cells + ' × ' + t.cells + ' cells'], ['step', t.step + (t.step === 1 ? ' unit' : ' units')], ['one cell', t.px / t.cells + ' CSS px'], ['cabinet · x y w h', t.cabinet.join(' ') + ' px']].map(([k, v]) => '<div class="item">' + k + '<span>' + v + '</span></div>').join('')}</div>
<div class="native">${specimen(i, t.px)}</div><div class="native dark">${specimen(i, t.px)}</div>
<small>actual size · light / dark</small></div></div></article>`
  })}</div></section>
<section id="fit"><small>03 &nbsp; / &nbsp; Pixel fit</small><h2>Shrink or redraw?</h2>
<p>Look for the two dials closing up. Each pair uses the same CSS size. The top row is live vector artwork. The enlargement below it shows the browser’s raster at the chosen density. Each source pixel fills a whole number of CSS pixels.</p>
<div class="bar"><small>Sample density</small><div class="tools"><button data-density="1" aria-pressed="true">1×</button><button data-density="2" aria-pressed="false">2×</button></div></div>
<div class="fits">${repeat(3, i => {
    const size = tiers[i].px
    return `<div><h3>${size} px</h3><div class="samples">
${[3, i].map(j => `<div><span class="meta">${j === 3 ? 'from 24 px' : 'redrawn'}</span>
${specimen(j, size)}<canvas role="img" aria-label="Enlarged pixel sample of ${tiers[j].name} at ${size} CSS pixels"></canvas></div>`).join('')}
</div></div>`
  })}</div></section>
<section id="app"><small>04 &nbsp; / &nbsp; Apple app icons</small><h2>Keep the signal clear</h2>
<p>The case, speaker and tuning controls carry the identity. Inspect the full square, then check the antenna in the circle and the sides in the TV composition.</p>
<div class="bar"><div class="tools">${['all','background','case','face'].map(p => `<button data-layer="${p}" aria-pressed="${p === 'all'}">${p}</button>`).join('')}</div><button id="mask" aria-pressed="true">preview masks</button></div>
<div class="masks">${['source','round','circle','tv'].map((c,i) => `<div class="${c}">${launcher(i === 3)}<span class="meta">${['unmasked source','iPhone · iPad · Mac','Watch · Vision Pro','Apple TV'][i]}</span></div>`).join('')}</div>
<p>These masks approximate the silhouettes. Grey shows transparent space in isolated layers. Check the platform templates, lighting and motion in Apple’s tools.</p>
<a href="https://developer.apple.com/design/human-interface-guidelines/app-icons">Apple Human Interface Guidelines ↗</a></section></main>
<script>
const get = id => document.getElementById(id)
const cards = [...document.querySelectorAll('.card')]
const press = (button, active) => button.setAttribute('aria-pressed', String(active))
let selected = 3
function select(i) {
  selected = (i + cards.length) % cards.length
  cards.forEach((card, j) => {
    card.setAttribute('aria-current', String(j === selected))
    get('tier-' + (j + 1)).hidden = j !== selected
  })
  alignSamples()
}
cards.forEach((card, i) => card.onclick = () => {
  select(i)
  get('proof').scrollIntoView()
  get('prev').focus({preventScroll: true})
})
get('prev').onclick = () => select(selected - 1)
get('next').onclick = () => select(selected + 1)
for (const id of ['common','actual']) get(id).onclick = () => {
  document.body.classList.toggle('actual', id === 'actual')
  for (const key of ['common','actual']) press(get(key), id === key)
  for (const card of cards) {
    const svg = card.querySelector('svg')
    svg.style.translate = ''
    for (const a of ['width','height']) svg.setAttribute(a, id === 'actual' ? card.dataset.px : 180)
  }
  alignSamples()
}
for (const id of ['grid','key']) get(id).onclick = () => press(get(id), !get('proof').classList.toggle('hide-' + id))
// Draw into an explicit device-pixel buffer. Keep the SVG's optical master fixed.
const densities = document.querySelectorAll('[data-density]')
let revision = 0
function rasterize(density) {
  const current = ++revision
  for (const button of densities) press(button, Number(button.dataset.density) === density)
  for (const canvas of document.querySelectorAll('.samples canvas')) {
    const source = canvas.previousElementSibling.cloneNode(true)
    source.removeAttribute('style')
    const size = Number(source.getAttribute('width')) * density
    source.setAttribute('width', size)
    source.setAttribute('height', size)
    source.setAttribute('color', '${ink}')
    const img = new Image()
    img.onload = () => {
      if (revision !== current) return
      canvas.width = canvas.height = size
      canvas.style.width = Math.floor(128 / size) * size + 'px'
      const context = canvas.getContext('2d')
      context.fillStyle = '${paper}'
      context.fillRect(0, 0, size, size)
      context.drawImage(img, 0, 0)
    }
    img.onerror = () => {
      if (revision === current) canvas.replaceWith('Preview unavailable')
    }
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(source))
  }
}
for (const button of densities) button.onclick = () => rasterize(Number(button.dataset.density))
rasterize(1)
// Isolate pixel fitting from fractional placement in the surrounding page.
function alignSamples() {
  const nodes = document.querySelectorAll('.actual .card svg, article:not([hidden]) .native svg, .samples svg')
  for (const node of nodes) node.style.translate = ''
  const rects = Array.from(nodes, node => node.getBoundingClientRect())
  nodes.forEach((node, i) => {
    const { x, y } = rects[i]
    node.style.translate = (Math.round(x) - x) + 'px ' + (Math.round(y) - y) + 'px'
  })
}
window.addEventListener('resize', alignSamples)
alignSamples()
const masks = document.querySelector('.masks')
get('mask').onclick = () => press(get('mask'), !masks.classList.toggle('raw'))
const layers = document.querySelectorAll('[data-layer]')
for (const button of layers) button.onclick = () => {
  masks.dataset.plane = button.dataset.layer
  for (const b of layers) press(b, b === button)
}
</script></html>`
}

const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } }
if (isMain()) {
  const mode = process.argv[2]
  if (mode && !['--sheet', '--json'].includes(mode)) throw new Error('Expected --sheet, --json or no option')
  console.log(mode === '--sheet' ? sheet() : mode === '--json' ? JSON.stringify(tiers, null, 2) : page())
}
