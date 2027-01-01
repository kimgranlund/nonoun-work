#!/usr/bin/env node
import './node-version.mjs';
// Checks the narrow-panel rules of references/equations.md section 14 in headless Chrome (T-1093, issue #245).
// A 300px panel with 16px insets holds a 400-character unbroken identifier beside its dimensions, a details line with
// the same identifier, a feedback line and an action row. The script reads, per variant, every box inside the panel
// against the panel's content box, and the action's position while the feedback goes from a short hint through
// pending, a two-line success, a two-line failure and expiry.
//   node scripts/check-narrow-panel.mjs   one line per variant; exits 0 when the rules hold (LTR and RTL) and each
//                                          negative control fails as it must, 1 otherwise, and 0 with "skip: no chrome"
//                                          when no Chrome is found (found as check-emit-browser.mjs finds it)
// Negative controls: the shrink rule removed (a plain 1fr track, no min-inline-size: 0), overflow hidden on the panel
// alone (the same layout clipped, which must still fail), and the reserved feedback room removed.
import { mkdtempSync, writeFileSync, rmSync, realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { findChrome, chromeFlags } from './check-emit-browser.mjs'

const ID = Array.from({ length: 400 }, (_, i) => 'abcdefghijklmnopqrstuvwxyz0123456789'[(i * 7) % 36]).join('')

// Each variant: its own rules (@ stands for its panel), and the fault it must show (null: none).
export const VARIANTS = [
  { key: 'rules', dir: 'ltr', expect: null },
  { key: 'rules-rtl', dir: 'rtl', expect: null },
  { key: 'no-shrink', dir: 'ltr', expect: 'overflow', css: '@ .row { grid-template-columns: 1fr auto } @ .main { min-inline-size: auto }' },
  { key: 'panel-hidden', dir: 'ltr', expect: 'overflow', css: '@ .row { grid-template-columns: 1fr auto } @ .main { min-inline-size: auto } @.panel { overflow: hidden }' },
  { key: 'no-reserve', dir: 'ltr', expect: 'moved', css: '@ .feedback { min-block-size: 0 }' },
]

const STATES = [
  ['hint', 'Name the export.'],
  ['pending', 'Saving…'],
  ['success', 'Saved.<br>The link is ready to copy.'],
  ['failure', 'Not saved.<br>Check the connection.'],
  ['expiry', 'The link expired.'],
]

const BASE = `
.panel { inline-size: 300px; padding: 16px; box-sizing: border-box; font: 14px/20px sans-serif; border: 0; margin: 0 0 24px }
.form { display: grid; gap: 8px }
.row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 8px; align-items: start }
.main { min-inline-size: 0 }
.id { white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.meta { white-space: nowrap }
.details { overflow-wrap: anywhere; margin: 0 }
.feedback { min-block-size: 40px }
.actions { display: flex; flex-wrap: wrap; gap: 8px }
button { font: inherit; block-size: 32px; padding: 0 12px }`

function page() {
  const panels = VARIANTS.map((v) => `<style>${(v.css ?? '').replaceAll('@', '#' + v.key)}</style>
<section class="panel" id="${v.key}" dir="${v.dir}"><div class="form">
  <div class="row"><div class="main"><div class="id" title="${ID}">${ID}</div><div>Export identifier</div></div><div class="meta">1920 × 1080</div></div>
  <p class="details">${ID}</p>
  <div class="feedback" role="status"></div>
  <div class="actions"><button type="button" class="primary">Save export</button></div>
</div></section>`).join('\n')
  return `<!doctype html><html><meta charset="utf-8"><style>${BASE}</style><body>
${panels}
<script>
const states = ${JSON.stringify(STATES)}, out = {}
for (const panel of document.querySelectorAll('.panel')) {
  const p = panel.getBoundingClientRect(), cs = getComputedStyle(panel)
  const left = p.left + parseFloat(cs.paddingLeft), right = p.right - parseFloat(cs.paddingRight)
  const r = out[panel.id] = { overflow: [], moved: [], lines: {} }
  const feedback = panel.querySelector('.feedback'), action = panel.querySelector('.primary')
  let first
  for (const [state, text] of states) {
    feedback.innerHTML = text
    r.lines[state] = Math.round(feedback.scrollHeight / 20)
    for (const el of panel.querySelectorAll('*')) {
      const b = el.getBoundingClientRect()
      if (b.left < left - 0.5 || b.right > right + 0.5) r.overflow.push(state + ': .' + (el.className || el.tagName.toLowerCase()) + ' spans ' + Math.round(b.left) + ' to ' + Math.round(b.right) + ', room ' + Math.round(left) + ' to ' + Math.round(right))
    }
    const a = action.getBoundingClientRect(), at = [a.left, a.top].map(Math.round)
    first ??= at
    if (at[0] !== first[0] || at[1] !== first[1]) r.moved.push(state + ': action at ' + at + ', was ' + first)
  }
}
const pre = document.createElement('pre'); pre.id = 'panel-result'; pre.textContent = JSON.stringify(out); document.body.append(pre)
</script></body></html>`
}

/** Renders every variant in Chrome and returns { key: { overflow: [..], moved: [..], lines: { state: n } } }. */
export function measure(chrome) {
  const dir = mkdtempSync(join(tmpdir(), 'geometry-panel-')), file = join(dir, 'panel.html')
  try {
    writeFileSync(file, page())
    const r = spawnSync(chrome, [...chromeFlags(), '--headless=new', '--disable-gpu', '--dump-dom', '--virtual-time-budget=5000', 'file://' + file],
      { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 120000, maxBuffer: 16 << 20 })
    const m = (r.stdout ?? '').match(/<pre id="panel-result">([\s\S]*?)<\/pre>/)
    if (!m) throw new Error(`no result in the page (chrome exit ${r.status}${r.error ? `, ${r.error.message}` : ''}): ${(r.stderr ?? '').trim().split('\n').slice(-3).join(' | ')}`)
    return JSON.parse(m[1].replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&'))
  } finally { rmSync(dir, { recursive: true, force: true }) }
}

/** The faults of one variant: a fault it shows that it must not, or the fault it must show and does not. */
export function verdict(v, got) {
  const f = []
  if (got.lines.success !== 2 || got.lines.failure !== 2) f.push(`fixture: success and failure must each take two lines, got ${got.lines.success} and ${got.lines.failure}`)
  for (const kind of ['overflow', 'moved']) {
    if (v.expect === kind && !got[kind].length) f.push(`negative control shows no ${kind}: the check cannot see it`)
    if (v.expect !== kind) f.push(...got[kind])
  }
  return f
}

const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } }
if (isMain()) {
  const chrome = findChrome()
  if (!chrome) { console.log('skip: no chrome (set GEOMETRY_CHROME to a Chrome or Chromium binary)'); process.exit(0) }
  const got = measure(chrome)
  let bad = 0
  for (const v of VARIANTS) {
    const f = verdict(v, got[v.key]); bad += f.length
    const shown = v.expect ? `${got[v.key][v.expect].length} ${v.expect} faults, as it must` : 'no overflow, action fixed'
    console.log(`${f.length ? 'FAIL' : 'ok  '} ${v.key}${v.expect ? ' (negative control)' : ''}: ${f.length ? f.length + ' faults' : shown}`)
    for (const line of f.slice(0, 10)) console.log(`FAIL   ${line}`)
  }
  process.exit(bad ? 1 : 0)
}
