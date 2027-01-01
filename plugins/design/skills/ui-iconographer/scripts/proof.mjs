import './node-version.mjs';
// Offline drawing proof. Input is geometry data only, never arbitrary SVG markup.
import { fileURLToPath } from 'node:url'
import { readFileSync, realpathSync, existsSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { parseArgs } from 'node:util'
import { escape, positive, requireValue } from './input.mjs'
import { fromMarkings } from './markings.mjs'
import { typeSpecimen } from './type-specimen.mjs'

function tuples(values, count) {
  requireValue(Array.isArray(values) && values.every(v => Array.isArray(v) && v.length === count &&
    v.every(Number.isFinite)), 'Invalid construction coordinates')
  return values
}

function keyline(guide, w, h, zoom) {
  if (!guide) return ''
  const {shape, width, height} = guide
  requireValue(positive(width) && positive(height) && ['ellipse','rect'].includes(shape), 'Invalid keyline')
  const mark = shape === 'ellipse'
    ? `<ellipse cx="${w/2}" cy="${h/2}" rx="${width/2}" ry="${height/2}"/>`
    : `<rect x="${(w-width)/2}" y="${(h-height)/2}" width="${width}" height="${height}"/>`
  return `<g stroke="#58748e" stroke-dasharray="${3/zoom}">${mark}</g>`
}

// Several drawings of one ID, each for exact `sizes` or for a range. `from` is included in the range, `below` is not.
const limits = ({name, sizes, from, below}) => name + ' (' + (sizes ? 'exactly ' + sizes.join(', ') + ' px'
  : [from && `from ${from} px`, below && `below ${below} px`].filter(Boolean).join(', ') || 'no sizes of its own') + ')'
const spans = ({sizes, from, below}) => sizes ? sizes.map(size => ({low:size, high:size, exact:true}))
  : from || below ? [{low:from ?? 0, high:below ?? Infinity}] : []

export function checkDrawings({ id, drawings, fallback, ...entry }) {
  requireValue(Array.isArray(drawings) && drawings.length, id + ': expected a list of drawings')
  const loose = ['box', 'step', 'paths', 'dots', 'guides'].filter(key => key in entry)
  requireValue(!loose.length, `${id}: move ${loose.join(', ')} into one of the drawings`)
  const names = new Set()
  for (const drawing of drawings) {
    const {name, sizes, from, below, paths} = drawing ?? {}
    requireValue(typeof name === 'string' && name.trim() && !names.has(name), `${id}: missing or duplicate drawing name ${name}`)
    names.add(name)
    requireValue(sizes === undefined
      ? [from, below].every(v => v === undefined || positive(v)) && !(from >= below)
      : Array.isArray(sizes) && sizes.length && sizes.every(positive) && from === undefined && below === undefined,
    `${id}: ${name} needs exact sizes, or from and below with from smaller, not ${JSON.stringify({sizes, from, below})}`)
    requireValue(spans(drawing).length || name === fallback, `${id}: ${name} has no sizes and is not the fallback`)
    requireValue(Array.isArray(paths) && paths.length, `${id}: missing paths for ${limits(drawing)}`)
  }
  requireValue(fallback === undefined || names.has(fallback),
    `${id}: the fallback ${fallback} is not one of ${drawings.map(limits).join(', ')}`)
  const all = drawings.flatMap(drawing => spans(drawing).map(span => ({...span, drawing}))).sort((a, b) => a.low - b.low)
  all.slice(1).forEach((b, i) => {
    const a = all[i], pair = `${limits(a.drawing)} and ${limits(b.drawing)}`
    requireValue(b.low >= a.high && !(a.exact && b.low === a.high), `${id}: sizes overlap in ${pair}`)
    // Two exact sizes are separate slots. Next to a range, an open space is a forgotten size.
    requireValue(b.low === a.high || (a.exact && b.exact) || fallback !== undefined,
      `${id}: no drawing between ${a.high} px and ${b.low} px, in ${pair}`)
  })
}

export function pick({ id, group, note, size:target, drawings, fallback }, size) {
  const fits = drawings.find(d => spans(d).some(({low, high, exact}) => exact ? size === low : size >= low && size < high))
  const taken = fits ?? drawings.find(d => d.name === fallback)
  requireValue(taken, `${id}: no drawing for ${size} px, only ${drawings.map(limits).join(', ')}`)
  // A box or dots left out must not come from the drawing of the other row.
  return { drawing:{ group, note, box:[32,32], dots:[], ...taken, id, size:target, master:true },
    caption:limits(taken) + (fits ? '' : ', fallback outside every range'),
    name:limits(taken) + (fits ? '' : `, the fallback for ${size} px`) }
}

function specimen({ id, box = [32,32], size: target, step, paths, dots = [], guides = {}, note = '', group = '', master, referenceDrawing }, reference, size = target, gridCells, names) {
  requireValue(Array.isArray(box) && box.length === 2 && box.every(positive) && positive(target) && positive(size), 'Invalid dimensions or grid for ' + id)
  const [w, h] = box
  if (step === undefined && w === h) step = w / 32
  requireValue(positive(step) && Math.max(w,h) / step <= 128, 'Invalid grid for ' + id)
  if (gridCells !== undefined) {
    requireValue(w === h, 'A square grid overlay needs a square box for ' + id)
    step = w / gridCells
  }
  const zoom = 184 / Math.max(w, h)
  requireValue(Array.isArray(paths) && paths.length, 'Missing paths for ' + id)
  // Reference and reused sizes keep the base stroke. Enlarge the selected specimen unchanged.
  const weight = (path, fitted) => fitted ? path.nativeStroke ?? path.stroke : path.stroke
  const draw = (fitted, strokes = paths, pins = dots) => strokes.map(path => {
    const {d, cap = 'round', join = 'round', rule = 'nonzero'} = path
    const stroke = weight(path, fitted)
    if (path.nativeStroke !== undefined)
      requireValue(positive(path.stroke) && positive(path.nativeStroke), 'Invalid native stroke for ' + id)
    requireValue(typeof d === 'string' && /^[Mm][0-9AaCcHhLlMmQqSsTtVvZzEe.,+\s-]+$/.test(d) &&
      ['round', 'square', 'butt'].includes(cap) && ['round', 'bevel', 'miter'].includes(join) &&
      ['nonzero', 'evenodd'].includes(rule), 'Invalid path data or style for ' + id)
    if (stroke === undefined) return `<path fill="currentColor" fill-rule="${rule}" d="${d}"/>`
    requireValue(positive(stroke), 'Invalid stroke for ' + id)
    return `<path fill="none" stroke="currentColor" stroke-width="${stroke}" stroke-linecap="${cap}" stroke-linejoin="${join}" d="${d}"/>`
  }).join('') + tuples(pins, 3).map(([x,y,r]) => {
    requireValue(positive(r), 'Invalid dot radius for ' + id)
    return `<circle fill="currentColor" cx="${x}" cy="${y}" r="${r}"/>`
  }).join('')
  const ink = draw(size === target)
  const line = ([x,y,u,v]) => `<line x1="${x}" y1="${y}" x2="${u}" y2="${v}"/>`
  const dot = (x,y,r) => `<circle cx="${x}" cy="${y}" r="${r / zoom}"/>`
  const axes = [line([w/2,0,w/2,h]),line([0,h/2,w,h/2])]
  const grid = []
  const cols = gridCells ?? w / step, rows = gridCells ?? h / step
  for (let i = 0; i <= cols; i++) grid.push(line([i*step,0,i*step,h]))
  for (let i = 0; i <= rows; i++) grid.push(line([0,i*step,w,i*step]))
  const guidesSVG = `<g fill="none" stroke-width="${1/zoom}">
    <g stroke="#deded9">${grid.join('')}</g><g stroke="#a1acb7">${axes.join('')}</g>
    ${keyline(guides.keyline,w,h,zoom)}
    <g opacity=".8">${ink}</g>
    <g stroke="#da460b" fill="#fff">${tuples(guides.handles ?? [], 4).map(p => line(p)+dot(p[2],p[3],2)).join('')}</g>
    <g stroke="#2365bc" fill="#fff">${tuples(guides.radii ?? [], 4).map(p => line(p)+dot(p[0],p[1],2)).join('')}
    ${tuples(guides.points ?? [], 2).map(([x,y]) => dot(x,y,2.5)).join('')}</g></g>`
  const svg = (content, scale, [x,y] = box) => `<svg aria-hidden="true" viewBox="0 0 ${x} ${y}" width="${x*scale}" height="${y*scale}">${content}</svg>`
  const pair = (art, px, label, frame = box) => {
    requireValue(Array.isArray(frame) && frame.length === 2 && frame.every(positive), 'Invalid proof box for ' + id)
    const width = px * frame[0] / frame[1]
    const small = svg(art, px/frame[1], frame)
    return `<div class="pair native" style="--dx:${(width%2)/2}px;--dy:${(px%2)/2}px"><div>${small}</div><div>${small}</div></div>
      <p>${label} · ${+width.toFixed(2)} × ${px} CSS px</p>`
  }
  const styles = paths.map(path => {
    const stroke = weight(path, size === target)
    return stroke ? stroke + ' units → ' + +(stroke*size/h).toFixed(3) + ' px' : 'solid'
  })
  const common = draw(false, referenceDrawing?.paths, referenceDrawing?.dots)
  const caption = note && !master && size !== target ? `Target note (${target} px) · ${note}` : note
  const html = `<article><small>${escape(group)}</small><h2>${escape(id)}</h2>
    ${names ? `<p>Drawing · ${escape(names[0])}<br>Reference drawing · ${escape(names[1])}</p>
    ` : ''}${pair(ink, size, master ? 'Optical master' : size === target ? 'Target' : 'Reuse')}
    ${pair(common, reference, 'Reference', referenceDrawing?.box)}
    <div class="pair large"><div>${svg(guidesSVG,zoom)}</div><div>${svg(ink,zoom)}</div></div>
    <p>${w} × ${h} units · ${+cols.toFixed(3)} × ${+rows.toFixed(3)} cells · step ${+step.toFixed(4)}<br> ${[...new Set(styles)].join(' + ')}</p>${escape(caption)}</article>`
  return { html, ink, svg, zoom, box, size }
}

function compare([a, b], ids) {
  requireValue(ids.length === 2 && a.size === b.size && a.box.every((n,i) => n === b.box[i]),
    'Overlay requires two IDs with the same box and output size')
  const layers = `<g color="#dc4912">${a.ink}</g><g color="#1467ce" style="mix-blend-mode:multiply">${b.ink}</g>`
  return `<article><small>Registered overlay</small><h2>Difference</h2>
    <p>Orange · ${escape(ids[0])}<br>Blue · ${escape(ids[1])}<br>Dark · shared ink</p>
    <div class="overlay">${a.svg(layers,a.zoom)}</div>
    ${a.ink === b.ink ? 'Identical drawing data.' : 'Compare the outlines here, then check the actual pixels in context.'}</article>`
}

// Import the size selector without running the proof command.
if (process.argv[1] && existsSync(process.argv[1]) && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) main()

function main() {
const { positionals: [input, ...ids], values } = parseArgs({
  allowPositionals:true, options:{ overlay:{type:'boolean'}, size:{type:'string'}, grid:{type:'string'} }
})
requireValue(input, 'Usage: node scripts/proof.mjs [--overlay] [--size px] [--grid cells] drawings.json [id ...] > proof.html')
const data = JSON.parse(readFileSync(input, 'utf8'))
const size = values.size === undefined ? undefined : Number(values.size)
const { title, icons, credit, referencePx = 32 } = data.name === 'NOISE Markings' ? fromMarkings(data, size) : data
const gridCells = values.grid === undefined ? undefined : Number(values.grid)
requireValue(gridCells === undefined || (Number.isInteger(gridCells) && gridCells > 0 && gridCells <= 128),
  'Expected a grid of 1 to 128 cells')
requireValue(positive(referencePx), 'Invalid reference size')
requireValue(typeof title === 'string' && Array.isArray(icons) && icons.length, 'Expected title and icons')
const byId = new Map()
for (const icon of icons) {
  requireValue(typeof icon.id === 'string' && icon.id.trim() && !byId.has(icon.id), 'Missing or duplicate ID ' + icon.id)
  if (icon.drawings !== undefined) checkDrawings(icon)
  byId.set(icon.id, icon)
}
const selection = ids.length ? ids : [...byId.keys()]
const draw = (id, cells) => {
  requireValue(byId.has(id), 'Unknown ID ' + id)
  const icon = byId.get(id)
  if (icon.drawings === undefined) return specimen(icon, referencePx, size, cells)
  // Each row takes its own drawing: the first one by its size, the second one by the reference size.
  const own = pick(icon, size ?? icon.size), other = pick(icon, referencePx)
  const result = specimen({ ...own.drawing, referenceDrawing:other.drawing }, referencePx, size, cells, [own.name, other.name])
  return { ...result, caption:own.caption }
}
const proofs = selection.map(id => draw(id, gridCells))
const rows = proofs.map(p => p.html)
if (values.overlay) rows.push(compare(proofs,ids))
const type = data.typeSpecimen === undefined ? { css:'', html:'', overlays:[] }
  : typeSpecimen(data.typeSpecimen, id => draw(id), file => resolve(dirname(input), file))
rows.unshift(...type.overlays.map(pair => compare(pair.map(id => draw(id)), pair)))
console.log(`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escape(title)}</title><style>
*{box-sizing:border-box}body{margin:24px;background:#f0efe9;color:#202020;font:15px/22px system-ui}
h1,h2{line-height:1.2;letter-spacing:-.045em;margin:0 0 12px}h1{font-size:clamp(28px,4vw,56px);line-height:60px}h2{font-size:24px;line-height:30px}
main{display:grid;width:round(down,100%,24px);max-width:1608px;grid-template-columns:repeat(auto-fit,minmax(min(100%,416px),1fr));gap:32px 24px}
article{border-top:1px solid;padding-top:10px;overflow-wrap:anywhere}
p,small{font:13px/20px ui-monospace,monospace}small{letter-spacing:.12em;text-transform:uppercase}
.pair{display:grid;grid-template-columns:1fr 1fr;background:#fff}
.pair div{display:grid;place-items:center;padding:12px 0;min-height:64px}
.native svg{position:relative;left:var(--dx);top:var(--dy)}
.overlay{display:grid;place-items:center;background:white;padding:12px;margin-bottom:12px;isolation:isolate}
.native div:nth-child(2){background:#202020;color:#f0efe9}
.large svg{max-width:100%;height:auto}.large div:first-child{background:#f9f9f7}
@media(max-width:460px){body{margin:12px}h1{line-height:34px}.large{grid-template-columns:1fr}}
@media print{article{break-inside:avoid}.native{print-color-adjust:exact}}
${type.css}</style><h1>${escape(title)}</h1>
<p>Inspect at 100% · light and dark at the labelled sizes. Enlargements preserve the first row’s weight.<br>
Blue marks anchors and radii. Orange marks Bézier handles. Dashed lines show supplied keylines.</p>
${type.html}<main>${rows.join('\n')}</main>${credit ? `<footer><p>${escape(credit)}</p></footer>` : ''}</html>`)
}
