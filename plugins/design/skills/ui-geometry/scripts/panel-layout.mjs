#!/usr/bin/env node
import './node-version.mjs';
// Checks a page of measured panel drawings (references/instrument-panels.md › Drawings) by its own numbers.
//   node scripts/panel-layout.mjs [page.html]   prints one line per fault; exit 1 on a fault, 0 when there is none
//                                               (default: references/examples/panel-layouts.html)
// It reads the markup, not a render: whether a text fits its part, and how a layout feels, it cannot say.
import { readFileSync, realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { PRESETS, derive } from './derive.mjs'

export const EXAMPLE = fileURLToPath(new URL('../references/examples/panel-layouts.html', import.meta.url))

const attrs = (tag) => Object.fromEntries([...tag.matchAll(/([\w-]+)="([^"]*)"/g)].map((m) => [m[1], m[2]]))
const has = (a, name) => (a.class ?? '').split(' ').includes(name)
const near = (a, b) => Math.abs(a - b) < 0.01
const box = (a) => ({ ...a, x: [+a.x, +a.x + +a.width], y: [+a.y, +a.y + +a.height] })
const size = (b, axis) => b[axis][1] - b[axis][0]
const inside = (a, b) => ['x', 'y'].every((k) => a[k][0] >= b[k][0] - 0.01 && a[k][1] <= b[k][1] + 0.01)
const overlap = (a, b) => ['x', 'y'].every((k) => Math.min(a[k][1], b[k][1]) - Math.max(a[k][0], b[k][0]) > 0.01)
const cell = (row, name) => row.match(new RegExp(`<td class="${name}">(.*?)</td>`))?.[1]

/** A sum of other lengths, such as "2 × s1 + p2", in px; NaN when it is anything else. */
function sum(text, px) {
  const plain = text.replaceAll('×', '*').replaceAll('−', '-').replace(/[a-z]\d+/g, (k) => px[k] ?? 'NaN')
  return /^(NaN|[\d\s.+*/()-])+$/.test(plain) ? Function(`return ${plain}`)() : NaN
}

/** Every fault of a page, as a line of text. */
export function check(html) {
  const out = [], page = attrs(html.match(/<html[^>]*>/)?.[0] ?? '')
  if (!Object.hasOwn(PRESETS, page['data-preset'])) return [`data-preset "${page['data-preset']}" is no preset of derive.mjs`]
  const rows = Object.fromEntries(derive({ preset: PRESETS[page['data-preset']], n: +page['data-n'], density: page['data-density'] }).map((r) => [r.id, r.px]))
  const touch = rows['controls.target.t_hit-touch']

  const lengths = [...html.matchAll(/<tr data-len="(\w+)">(.*?)<\/tr>/gs)].map((m) => ({ key: m[1], px: +cell(m[2], 'num'), kind: cell(m[2], 'kind'), from: cell(m[2], 'from') }))
  const px = Object.fromEntries(lengths.map((l) => [l.key, l.px]))
  for (const l of lengths) {
    if (l.kind === 'proposed') continue
    const want = l.kind === 'source' ? rows[l.from] : l.kind === 'computed' ? sum(l.from, px) : NaN
    if (!near(l.px, want)) out.push(`length ${l.key}: ${l.px}px, but ${l.kind} "${l.from}" gives ${want}`)
  }

  const shown = (text, tag) => [...text.matchAll(tag)].map((m) => `${m[1]}: ${m[2]}`).sort().join(', ')
  const functions = shown(html, /<tr data-fn="([\w-]+)">.*?<td class="value">(.*?)<\/td>/g)
  const layouts = [...html.matchAll(/<svg class="layout" id="([\w-]+)".*?<\/svg>/gs)]
  if (layouts.length < 2) out.push(`${layouts.length} layouts: a comparison needs two`)
  for (const [svg, id] of layouts) {
    const fault = (text) => out.push(`${id}: ${text}`)
    const values = shown(svg, /<text class="value[^"]*" data-fn="([\w-]+)"[^>]*>(.*?)<\/text>/g)
    if (values !== functions) fault(`shows ${values}; the list of functions has ${functions}`)

    const rects = [...svg.matchAll(/<rect[^>]*>/g)].map((m) => box(attrs(m[0])))
    const edge = rects.find((r) => has(r, 'edge')), parts = rects.filter((r) => has(r, 'part')), touches = rects.filter((r) => has(r, 'touch'))
    if (!edge) { fault('no outer edge'); continue }

    for (const [path] of svg.matchAll(/<path class="zero"[^>]*>/g)) {
      const a = attrs(path), key = a['data-len']
      const length = +a.d?.match(/^M[-.\d]+ [-.\d]+[hv]([.\d]+)$/)?.[1]
      if (!near(length, px[key])) fault(`zero mark is ${length}px, expected ${px[key]}px for ${key}`)
    }
    const chains = Object.create(null), measured = new Set()
    for (const [, line, label] of svg.matchAll(/(<line class="dim"[^>]*>)<text class="px"[^>]*>(.*?)<\/text>/g)) {
      const a = attrs(line), axis = a.x1 === a.x2 ? 'y' : 'x', from = +a[`${axis}1`], to = +a[`${axis}2`], [n, key] = label.split(' ')
      if (!near(+n, to - from)) fault(`"${label}" is drawn ${to - from}px long`)
      if (!near(+n, px[key])) fault(`"${label}", but the table has ${px[key]}px for ${key}`)
      const name = a['data-chain']
      const chain = chains[name] ??= { axis, total: 0, end: edge[axis][0], count: 0 }
      chain.count++
      if (axis !== chain.axis) fault(`${name} measure ${chain.count} changes axis`)
      if (!near(from, chain.end)) fault(`${name} measure ${chain.count} starts at ${from}px, expected ${chain.end}px`)
      chain.end = to
      chain.total += +n
      for (const of of (a['data-of'] ?? '').split(' ').filter(Boolean)) {
        const r = rects.find((x) => x.id === of)
        if (!r || !near(r[axis][0], from) || !near(r[axis][1], to)) fault(`"${label}" does not end at the ${axis} ends of ${of}`)
        measured.add(`${axis} ${of}`)
      }
    }
    for (const [name, c] of Object.entries(chains)) {
      if (!near(c.total, size(edge, c.axis))) fault(`${name} adds up to ${c.total}px, the outer edge is ${size(edge, c.axis)}px`)
      if (!near(c.end, edge[c.axis][1])) fault(`${name} ends at ${c.end}px, expected ${edge[c.axis][1]}px`)
    }
    for (const r of [edge, ...parts]) for (const axis of ['x', 'y']) if (!measured.has(`${axis} ${r.id}`)) fault(`${r.id} has no measure along ${axis}`)

    for (const r of parts) if (has(r, 'control') && !touches.some((t) => t['data-fn'] === r['data-fn'] && inside(r, t))) fault(`${r.id} has no touch area around it`)
    touches.forEach((t, i) => {
      if (size(t, 'x') < touch || size(t, 'y') < touch) fault(`touch area of ${t['data-fn']} is ${size(t, 'x')} by ${size(t, 'y')}px, under T_hit ${touch}px`)
      for (const u of touches.slice(i + 1)) if (overlap(t, u)) fault(`touch areas of ${t['data-fn']} and ${u['data-fn']} overlap`)
    })
  }
  return out
}

const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } }
if (isMain()) {
  const file = process.argv[2] ?? EXAMPLE, faults = check(readFileSync(file, 'utf8'))
  for (const f of faults) console.log(`FAIL ${f}`)
  console.log(faults.length ? `${faults.length} faults in ${file}` : `ok: ${file}`)
  process.exit(faults.length ? 1 : 0)
}
