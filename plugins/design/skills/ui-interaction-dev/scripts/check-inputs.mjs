#!/usr/bin/env node
import './node-version.mjs';
// Which control, action and value an interaction owns, proved with real browser input on offline pages.
//
//   node scripts/check-inputs.mjs <project-with-playwright> [all|shadow|escape|copy|save|plane] [chromium,webkit,firefox]
//
// The first argument only supplies Playwright and its browsers: a project folder, or its node_modules/playwright.
// The default is every case in Chromium. Each case holds one page built from a variant: the good ones follow the rule
// and must meet every check; each broken one has one behaviour changed and must fail at least the checks listed for it
// (the negative control). A throw, a timeout or a page error is never a control's failure: it stops the run as BAD.
//   shadow  shadow.composed-target     one activation per click on a control, none on blank space, open and closed root
//   escape  overlay.escape-innermost, overlay.escape-unsent-edit     one held press dismisses one layer or one draft
//   copy    mode.copy-owner            the Copy shortcut goes to the tool only for its object, else stays native
//   save    async.prepared-result      a failed copy leaves the reviewed bytes to save or retry
//   plane   drag.untouched-axis        a straight drag keeps the other axis; runs the code block in drag-and-drop.md
// Simulated, not real: the clipboard write and its NotAllowedError (save), and the keydown during composition (copy).
// The copy event is counted and cancelled, so nothing reaches the clipboard. Touch runs in Chromium only (CDP).
// Exit 0: every check held and every control failed. 1: not so. 2: no Playwright, no browser or a wrong argument.
import { createRequire } from 'node:module'
import { existsSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..')

/** the plane code printed in the guide, so the guide itself is what is tested */
function guideCode() {
  const text = readFileSync(join(ROOT, 'references', 'drag-and-drop.md'), 'utf8')
  const code = text.match(/<!-- check-inputs: plane -->\n```js\n([\s\S]*?)```/)?.[1]
  if (!code) throw new Error('references/drag-and-drop.md holds no "check-inputs: plane" code block')
  return code
}

// ---- shadow ------------------------------------------------------------------------------------------------------
// Two hosts, one per root mode: a button holding an icon, a button holding a slotted label, a light-DOM button slotted
// beside them (not the component's own), and blank space. The consumer counts the component's `activate` events.
function shadowPage(variant) {
  document.body.innerHTML = '<style>body{margin:0}.host{display:block;width:400px;height:100px}</style>'
  window.log = []
  for (const mode of ['open', 'closed']) {
    const host = document.body.appendChild(document.createElement('div'))
    host.className = 'host'; host.id = mode
    host.innerHTML = '<span slot="label" style="display:block;width:60px;height:40px">Send</span><button slot="extra" style="width:60px;height:40px">Guest</button>'
    const root = host.attachShadow({ mode })
    root.innerHTML = `<style>#row{display:flex;gap:20px;height:100px}button{width:80px;height:50px;padding:0}</style>
      <div id="row"><button id="save" data-action="save"><span id="icon" style="display:block;width:60px;height:40px">Save</span></button>
      <button id="send" data-action="send"><slot name="label"></slot></button><slot name="extra"></slot></div>`
    const fire = (button) => host.dispatchEvent(new CustomEvent('activate', { detail: button.dataset?.action ?? 'unknown' }))
    if (variant === 'delegated') root.addEventListener('click', (event) => {
      const path = event.composedPath()
      const own = path.slice(0, path.indexOf(event.currentTarget)).find((n) => n.getRootNode?.() === root && n.matches?.('button[data-action]'))
      if (own) fire(own)
    })
    if (variant === 'direct') for (const b of root.querySelectorAll('button')) b.addEventListener('click', () => fire(b))
    if (variant === 'host-path-0') host.addEventListener('click', (event) => { const n = event.composedPath()[0]; if (n.matches?.('button')) fire(n) })
    if (variant === 'host-path-find') host.addEventListener('click', (event) => { const n = event.composedPath().find((n) => n.matches?.('button')); if (n) fire(n) })
    if (variant === 'host-any-press') host.addEventListener('click', () => fire(root.querySelector('button')))
    host.addEventListener('activate', (event) => {
      window.log.push(event.detail)
      window.leaked ||= event.target !== host || event.composedPath()[0] !== host || typeof event.detail !== 'string'
    })
    host.addEventListener('click', (event) => { window.origin = event.composedPath()[0].id })
  }
}
async function shadowRun(page, t) {
  const seen = {}
  for (const [mode, top] of [['open', 0], ['closed', 100]]) {
    const click = async (x, y) => { await page.evaluate(() => { log.length = 0 }); await page.mouse.click(x, top + y); return page.evaluate(() => [...log]) }
    t.is(`${mode}: icon`, await click(30, 20), ['save'])
    seen[mode] = [await page.evaluate(() => origin)]
    t.is(`${mode}: slotted label`, await click(130, 20), ['send'])
    t.is(`${mode}: a button that is not its own`, await click(230, 20), [])
    t.is(`${mode}: blank space`, await click(350, 80), [])
    seen[mode].push(await page.evaluate(() => origin))
  }
  t.is('no private node reaches the consumer', await page.evaluate(() => !!window.leaked), false)
  t.note(`path[0] at the host, icon then blank: open ${seen.open.join(', ')}; closed ${seen.closed.join(', ')}`)
}

// ---- escape ------------------------------------------------------------------------------------------------------
// A modal dialog with a picker, and a modal editor with a typed draft. The handler is on the document, in capture.
function escapePage(variant) {
  document.body.innerHTML = `<dialog id="dialog"><button id="trigger">Pick</button><div id="picker" role="menu" hidden>
      <button role="menuitem">One</button><button role="menuitem">Two</button><button role="menuitem">Three</button><button role="menuitem">Four</button></div></dialog>
    <dialog id="editor"><input id="field"></dialog><input id="outside">`
  const $ = (id) => document.getElementById(id)
  const items = [...$('picker').children]
  const saved = 'saved'
  window.open_ = (what) => {
    for (const d of document.querySelectorAll('dialog')) d.close()
    $('picker').hidden = true
    if (what === 'picker') { $('dialog').showModal(); $('picker').hidden = false; items[0].focus() }
    if (what === 'editor') { $('editor').showModal(); $('field').value = saved; $('field').focus() }
    if (what === 'none') $('outside').focus()
  }
  window.state = () => ({ dialog: $('dialog').open, picker: !$('picker').hidden, editor: $('editor').open, field: $('field').value,
    focus: document.activeElement.id || document.activeElement.textContent })
  $('picker').addEventListener('keydown', (event) => {
    if (event.key !== 'ArrowDown') return
    event.preventDefault(); items[Math.min(items.length - 1, items.indexOf(document.activeElement) + 1)].focus()
  })
  /** dismiss one layer or one draft; false when nothing is open */
  const dismissOne = () => {
    if (!$('picker').hidden) { $('picker').hidden = true; $('trigger').focus(); return true }
    if ($('editor').open && $('field').value !== saved) { $('field').value = saved; $('field').focus(); return true }
    const top = document.querySelector('dialog[open]')
    if (top) { top.close(); return true }
    return false
  }
  let spent = false // this physical press has already dismissed something
  document.addEventListener('keydown', (event) => {
    if (variant === 'swallow-every-repeat' && event.repeat) { event.preventDefault(); event.stopImmediatePropagation(); return }
    if (event.key !== 'Escape') return
    if (variant === 'claim-every-escape') event.preventDefault()
    if (event.repeat && variant !== 'per-event') {
      if (spent && variant !== 'repeat-default-left') { event.preventDefault(); event.stopImmediatePropagation() }
      return
    }
    spent = dismissOne() // a fresh press starts over, so a keyup lost to another window cannot leave it stuck
    if (spent) { event.preventDefault(); event.stopImmediatePropagation() }
  }, true)
  document.addEventListener('keydown', (event) => { (window.keys ??= []).push([event.key, event.repeat, event.defaultPrevented]) })
}
async function escapeRun(page, t) {
  const state = () => page.evaluate(() => state()), key = page.keyboard
  await page.evaluate(() => open_('picker'))
  await key.down('Escape')
  t.is('picker: the press closes the picker only', await state(), { dialog: true, picker: false, editor: false, field: '', focus: 'trigger' })
  await key.down('Escape'); await key.down('Escape')
  t.is('picker: holding keeps the dialog open and the trigger focused', await state(), { dialog: true, picker: false, editor: false, field: '', focus: 'trigger' })
  await key.up('Escape')
  t.is('picker: the release changes nothing', (await state()).dialog, true)
  await key.press('Escape')
  t.is('picker: a fresh press closes the dialog', (await state()).dialog, false)

  await page.evaluate(() => open_('editor'))
  await key.type(' draft')
  await key.down('Escape'); await key.down('Escape')
  const held = await state()
  t.is('editor: holding reverts the draft and keeps the editor open', [held.editor, held.field, held.focus], [true, 'saved', 'field'])
  await key.up('Escape'); await key.press('Escape')
  t.is('editor: a fresh press closes it', (await state()).editor, false)

  await page.evaluate(() => open_('picker'))
  await key.down('ArrowDown'); await key.down('ArrowDown'); await key.down('ArrowDown'); await key.up('ArrowDown')
  t.is('a held arrow keeps moving', (await state()).focus, 'Four')
  await page.evaluate(() => { open_('none'); window.keys = [] })
  await key.down('a'); await key.down('a'); await key.up('a')
  t.is('a held letter keeps typing', await page.evaluate(() => outside.value), 'aa')
  await page.evaluate(() => { window.keys = [] })
  await key.down('Escape'); await key.down('Escape'); await key.up('Escape')
  t.is('with nothing open Escape is left alone', await page.evaluate(() => keys), [['Escape', false, false], ['Escape', true, false]])
}

// ---- copy --------------------------------------------------------------------------------------------------------
// A tool with a selected object beside native text. Each broken variant drops one guard; `unguarded` drops them all.
function copyPage(variant) {
  document.body.innerHTML = `<textarea id="area">some text</textarea><p id="para" style="width:200px">paragraph</p>
    <div id="tool" role="group" aria-label="Shape tool"><button id="button">Shape</button><p id="label" tabindex="0" style="width:200px">caption</p>
      <div id="rich" contenteditable="true"><b id="nested">nested</b></div><div id="widget"></div><button id="inner">Inner</button></div>
    <div id="blank" style="height:80px"></div>`
  document.getElementById('widget').attachShadow({ mode: 'open' }).innerHTML = '<input id="composed" value="composed">'
  window.object = 'circle'; window.log = []
  document.addEventListener('copy', (event) => { event.preventDefault(); log.push('native') })
  document.getElementById('inner').addEventListener('keydown', (event) => { if (event.key.toLowerCase() === 'c' && (event.metaKey || event.ctrlKey)) { event.preventDefault(); log.push('inner') } })
  // WebKit on macOS does not focus a button that is pressed with the mouse, so the tool takes focus itself
  if (variant !== 'no-focus-on-press') document.getElementById('button').addEventListener('click', (event) => event.currentTarget.focus())
  const mac = /mac/i.test(navigator.platform)
  const guard = (name) => variant !== 'unguarded' && variant !== `no-${name}-guard`
  document.addEventListener('keydown', (event) => {
    if (event.key.toLowerCase() !== 'c' || !(event.metaKey || event.ctrlKey)) return
    if (guard('modifier') && (event.shiftKey || event.altKey || (mac ? event.ctrlKey : event.metaKey))) return
    if (guard('claimed') && event.defaultPrevented) return
    if (guard('composition') && event.isComposing) return
    const path = event.composedPath()
    const editing = variant === 'target-only' ? event.target.matches('textarea, input')
      : variant === 'outer-target' ? event.target.matches('textarea, input') || event.target.isContentEditable
      : path.some((n) => n.matches?.('textarea, input') || n.isContentEditable)
    if (guard('editing') && editing) return
    if (variant !== 'target-only') {
      if (guard('selection') && !getSelection().isCollapsed) return
      if (guard('context') && !path.includes(document.getElementById('tool'))) return
    }
    if (guard('object') && !window.object) return
    event.preventDefault()
    if (event.repeat && guard('repeat')) return
    log.push('tool')
  })
}
async function copyRun(page, t) {
  const COPY = 'ControlOrMeta+c'
  const press = async (keys = COPY) => { await page.evaluate(() => { log.length = 0 }); await page.keyboard.press(keys); return page.evaluate(() => [...log]) }
  const clear = async () => { await page.click('#blank'); await page.evaluate(() => getSelection().removeAllRanges()) }
  const focus = async (id) => { await clear(); await page.evaluate((id) => document.getElementById(id).focus(), id) }
  const sequence = []
  await page.click('#area'); await page.keyboard.press('ControlOrMeta+a')
  sequence.push(...await press())
  await page.dblclick('#para', { position: { x: 20, y: 8 } })
  t.is('the double click selected a word', await page.evaluate(() => getSelection().toString().trim()), 'paragraph')
  sequence.push(...await press())
  await clear(); await page.click('#button')
  sequence.push(...await press())
  t.is('field text, a word, the tool', sequence, ['native', 'native', 'tool'])
  t.note(`field text, a word, the tool: ${sequence.join(', ')}`)

  await page.dblclick('#label', { position: { x: 15, y: 8 } })
  t.is('a word selected inside the tool', await press(), ['native'])
  await clear(); await page.click('#nested')
  t.is('a caret in nested editable content', await press(), ['native'])
  await clear(); await page.click('#composed')
  t.is('a caret in a field inside a shadow root', await press(), ['native'])
  await clear()
  t.is('focus outside the tool', await press(), ['native'])
  await focus('inner')
  t.is('an inner control that claimed the key', await press(), ['inner'])
  await focus('button')
  for (const extra of ['Shift', 'Alt']) t.is(`an extra ${extra}`, (await press(`ControlOrMeta+${extra}+c`)).includes('tool'), false)
  await page.evaluate(() => { log.length = 0; const mac = /mac/i.test(navigator.platform)
    document.getElementById('button').dispatchEvent(new KeyboardEvent('keydown', { key: 'c', metaKey: mac, ctrlKey: !mac, isComposing: true, bubbles: true, composed: true, cancelable: true })) })
  t.is('during composition (synthetic keydown)', await page.evaluate(() => [...log]), [])
  await page.evaluate(() => { log.length = 0 })
  await page.keyboard.down('ControlOrMeta'); await page.keyboard.down('c'); await page.keyboard.down('c'); await page.keyboard.up('c'); await page.keyboard.up('ControlOrMeta')
  t.is('a held shortcut exports once', await page.evaluate(() => [...log]), ['tool'])
  await page.evaluate(() => { window.object = null })
  t.is('no object selected', await press(), ['native'])
}

// ---- save --------------------------------------------------------------------------------------------------------
// Preview prepares one result; Copy and Save deliver it. The clipboard write is a stub that rejects or resolves on demand.
function savePage(variant) {
  document.body.innerHTML = `<button id="open">Open</button><section id="panel"><input id="live" value="original">
    <select id="format"><option>txt</option><option>md</option></select><button id="preview">Preview</button><pre id="shown"></pre>
    <button id="copy" disabled>Copy</button><button id="save" disabled>Save</button><button id="close">Close</button><p id="status" role="status"></p></section>`
  const $ = (id) => document.getElementById(id)
  window.said = []; window.written = []; window.clipboard = 'reject'
  const write = (blob) => new Promise((ok, no) => {
    const settle = async (how) => { if (how === 'reject') no(new DOMException('Write permission denied.', 'NotAllowedError')); else { written.push(await blob.text()); ok() } }
    if (window.clipboard === 'hold') window.settle = settle; else settle(window.clipboard)
  })
  const say = (text) => { $('status').textContent = text; if (text) said.push(text) }
  let ready = null // the reviewed result: { blob, name }; replaced whole, never edited
  const show = (next, text) => { ready = next; $('shown').textContent = text; $('copy').disabled = $('save').disabled = !next }
  const prepare = () => {
    const text = $('live').value, format = $('format').value
    if (!text) throw new Error('nothing to export')
    return { text, result: { blob: new Blob([text], { type: 'text/plain' }), name: `export.${format}` } }
  }
  $('preview').onclick = () => {
    say('')
    try { const { text, result } = prepare(); if (!ready || variant !== 'kept-on-replace') show(result, text) } catch (error) {
      if (variant !== 'kept-after-failed-prepare') show(null, '')
      say(`Could not prepare: ${error.message}`)
    }
  }
  $('copy').onclick = async () => {
    const mine = ready
    const owner = () => ready === mine || variant === 'late-failure-shown'
    try { await write(mine.blob); if (owner()) say('Copied') } catch {
      if (!owner()) return
      if (variant === 'false-success') say('Copied')
      else say('Copy failed. The preview is unchanged: copy again or save it.')
      if (variant === 'cleared-on-failure') show(null, '')
    }
  }
  $('save').onclick = () => {
    const { blob, name } = variant === 'regenerated' ? prepare().result : ready
    const url = URL.createObjectURL(blob)
    const a = Object.assign(document.createElement('a'), { href: url, download: name })
    document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 10000)
  }
  $('close').onclick = () => { $('panel').hidden = true; if (variant !== 'kept-after-close') show(null, ''); say('') }
  $('open').onclick = () => { $('panel').hidden = false }
}
async function saveRun(page, t) {
  const fresh = async (live = 'original', format = 'md') => { await page.fill('#live', live); await page.selectOption('#format', format); await page.click('#preview'); await page.evaluate(() => { said.length = 0 }) }
  const at = () => page.evaluate(() => ({ shown: shown.textContent, format: format.value, said: [...said] }))
  /** a real press on Save, then the downloaded file read back from disk; null when Save is not available */
  const save = async () => {
    if (await page.isDisabled('#save')) return null
    const [file] = await Promise.all([page.waitForEvent('download'), page.click('#save')])
    return { name: file.suggestedFilename(), bytes: readFileSync(await file.path()) }
  }
  const text = (file) => file && file.bytes.toString('utf8')
  await fresh(); await page.click('#copy')
  await page.waitForFunction(() => said.length > 0)
  const failed = await at()
  t.is('a failed copy keeps the preview and the format', [failed.shown, failed.format], ['original', 'md'])
  t.is('a failed copy says so and claims no success', [failed.said.length, /failed/.test(failed.said.join()), failed.said.includes('Copied')], [1, true, false])
  await page.fill('#live', 'changed')
  const file = await save()
  t.is('Save delivers the reviewed bytes', file && [file.name, file.bytes.equals(Buffer.from('original'))], ['export.md', true])
  t.note(`saved after the live input changed: ${text(file)}`)
  await page.evaluate(() => { window.clipboard = 'resolve'; said.length = written.length = 0 })
  if (await page.isEnabled('#copy')) { await page.click('#copy'); await page.waitForFunction(() => said.length > 0) }
  t.is('a retry copies the reviewed bytes and then reports success', await page.evaluate(() => [[...written], [...said]]), [['original'], ['Copied']])

  await page.click('#preview')
  t.is('a new preview replaces the result', text(await save()), 'changed')
  await page.evaluate(() => { window.clipboard = 'hold' })
  await fresh('first'); await page.click('#copy'); await fresh('second')
  await page.evaluate(async () => { settle('reject'); await new Promise((r) => setTimeout(r, 50)) })
  t.is('a failure of the replaced result is not reported over the new one', (await at()).said, [])
  await fresh(); await page.fill('#live', ''); await page.click('#preview')
  t.is('a failed preparation leaves nothing to save', [text(await save()), (await at()).said], [null, ['Could not prepare: nothing to export']])
  await fresh(); await page.click('#close'); await page.click('#open')
  t.is('a closed panel leaves nothing to save', text(await save()), null)
}

// ---- plane -------------------------------------------------------------------------------------------------------
// A 100 by 96px plane: x is 20 to 20000 on a log taper, y is 0 to 1 upwards. `guide` is the code printed in the guide.
function planePage({ variant, code }) {
  document.body.innerHTML = `<style>body{margin:0}#plane{position:relative;width:100px;height:96px;background:#ddd;touch-action:none;user-select:none}
      #thumb{position:absolute;width:16px;height:16px;margin:-8px;border-radius:50%;background:#333}#controls{margin-top:40px}</style>
    <div id="plane"><div id="thumb"></div></div><div id="controls"><input id="sx" type="range" aria-label="Cutoff" min="20" max="20000" step="any">
    <input id="sy" type="range" aria-label="Resonance" min="0" max="1" step="any" tabindex="-1">
    <input id="nx" type="number" aria-label="Cutoff value" step="any"><input id="ny" type="number" aria-label="Resonance value" step="any">
    <output id="shown"></output><button id="undo">Undo</button></div>`
  const $ = (id) => document.getElementById(id), plane = $('plane')
  const dragPair = new Function(`${code}\nreturn dragPair`)()
  const axes = {
    x: { toUnit: (v) => Math.log(v / 20) / Math.log(1000), fromUnit: (u) => 20 * 1000 ** u, snap: (v) => Math.round(v) },
    y: { toUnit: (v) => v, fromUnit: (u) => u, snap: (v) => Number(v.toFixed(3)) },
  }
  const label = { x: (v) => `${v} Hz`, y: (v) => (Number(v.toFixed(3)) === v ? v.toFixed(3) : String(v)) }
  let model, history, drag = null
  const paint = () => {
    $('thumb').style.left = `${axes.x.toUnit(model.x) * 100}px`; $('thumb').style.top = `${(1 - axes.y.toUnit(model.y)) * 96}px`
    for (const k of ['x', 'y']) { $(`s${k}`).value = model[k]; $(`s${k}`).setAttribute('aria-valuetext', label[k](model[k])); $(`n${k}`).value = model[k] }
    $('shown').textContent = `${label.x(model.x)}, ${label.y(model.y)}`
  }
  const set = (next) => { model = { ...next }; paint() }
  const commit = (before) => {
    if (before.x === model.x && before.y === model.y) return
    history.push(before)
    if (variant === 'undo-per-axis') history.push({ x: model.x, y: before.y })
    commits.push({ ...model })
  }
  window.reset = (pair) => { history = []; window.commits = []; drag = null; set(pair) }
  window.read = () => ({ model: { ...model }, shown: $('shown').textContent, fields: [$('nx').value, $('ny').value].map(Number),
    sliders: ['sx', 'sy'].map((id) => [Number($(id).value), $(id).getAttribute('aria-valuetext')]) })
  const local = (event) => { const b = plane.getBoundingClientRect(); return { x: event.clientX - b.left, y: event.clientY - b.top } }
  const box = { width: 100, height: 96 }
  const place = (p) => ({ x: axes.x.snap(axes.x.fromUnit(p.x / 100)), y: axes.y.snap(axes.y.fromUnit(1 - p.y / 96)) })
  plane.addEventListener('pointerdown', (event) => {
    event.preventDefault(); $('sx').focus(); plane.setPointerCapture(event.pointerId)
    const from = local(event), before = { ...model }
    if (event.target !== $('thumb')) set(variant === 'track-one-axis' ? { ...place(from), y: model.y } : place(from))
    drag = { before, at: dragPair(axes, { ...model }, from, box) }
  })
  plane.addEventListener('pointermove', (event) => {
    if (!drag) return
    const to = local(event), next = drag.at(to)
    if (variant === 'pixels') set(place(to))
    else if (variant === 'snaps-both') set({ x: axes.x.snap(next.x), y: axes.y.snap(next.y) })
    else set(next)
    if (variant === 'commits-each-move') commit(drag.before)
  })
  plane.addEventListener('pointerup', () => { if (!drag) return; const { before } = drag; drag = null; if (variant !== 'commits-each-move') commit(before) })
  const cancel = () => {
    if (!drag) return
    const { before } = drag; drag = null
    if (variant === 'cancel-commits') return commit(before)
    set(variant === 'cancel-one-axis' ? { x: before.x, y: model.y } : before)
  }
  plane.addEventListener('pointercancel', (event) => { window.cancelled = event.pointerType; cancel() })
  document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && drag) { event.preventDefault(); cancel() } })
  for (const id of ['sx', 'sy']) $(id).addEventListener('keydown', (event) => {
    const step = { ArrowRight: ['x', 0.01], ArrowLeft: ['x', -0.01], ArrowUp: ['y', 0.01], ArrowDown: ['y', -0.01] }[event.key]
    if (!step) return
    event.preventDefault()
    const [k, by] = step, before = { ...model }, a = axes[k]
    const next = { ...model, [k]: a.snap(a.fromUnit(Math.min(1, Math.max(0, a.toUnit(model[k]) + by)))) }
    set(variant === 'keys-snap-both' ? { x: axes.x.snap(next.x), y: axes.y.snap(next.y) } : next)
    commit(before)
  })
  for (const k of ['x', 'y']) $(`n${k}`).addEventListener('change', (event) => { const before = { ...model }; set({ ...model, [k]: Number(event.target.value) }); commit(before) })
  $('undo').onclick = () => { if (history.length) set(history.pop()) }
}
async function planeRun(page, t, { engine }) {
  const START = { x: 850, y: 0.36 }, BETWEEN = { x: 853.7, y: 0.3604 } // BETWEEN: stored values that sit between two steps
  const reset = (pair = START) => page.evaluate((pair) => reset(pair), pair)
  const read = () => page.evaluate(() => read()), commits = () => page.evaluate(() => [...commits])
  const down = async (x, y) => { await page.mouse.move(x, y); await page.mouse.down() }
  const drag = async (from, ...to) => { await down(...from); for (const p of to) await page.mouse.move(...p, { steps: 5 }); await page.mouse.up() }
  /** the axis as the model, the output, the number field, the slider and the accessibility tree hold it */
  const cdp = engine === 'chromium' ? await page.context().newCDPSession(page) : null
  const everywhere = async (k) => {
    const s = await read(), i = k === 'x' ? 0 : 1
    const out = [s.model[k], s.shown.split(', ')[i], s.fields[i], ...s.sliders[i]]
    if (cdp) {
      const { nodes } = await cdp.send('Accessibility.getFullAXTree')
      const node = nodes.find((n) => n.role?.value === 'slider' && n.name?.value === (k === 'x' ? 'Cutoff' : 'Resonance'))
      out.push(node.properties.find((p) => p.name === 'valuetext').value.value, Number(node.value.value))
    }
    return out
  }
  // Chromium's tree gives a native range its own number as text, in 32-bit precision, not its aria-valuetext
  const X = [850, '850 Hz', 850, 850, '850 Hz', ...(cdp ? ['850', 850] : [])]
  const Y = [0.36, '0.360', 0.36, 0.36, '0.360', ...(cdp ? ['0.36', Math.fround(0.36)] : [])]
  const changed = async (k) => { const s = await read(); return s.model[k] !== START[k] }

  await reset(); await drag([54, 61], [54, 41])
  t.is('straight up keeps x', await everywhere('x'), X); t.is('straight up moves y', await changed('y'), true)
  const up = (await read()).model
  await reset(); await drag([54, 61], [74, 61])
  t.is('straight right keeps y', await everywhere('y'), Y); t.is('straight right moves x', await changed('x'), true)
  const right = (await read()).model
  t.note(`from 850 / 0.360: up gives ${up.x} / ${up.y.toFixed(3)}, right gives ${right.x} / ${right.y.toFixed(3)}`)
  await reset(); await drag([59, 58], [59, 38]); t.is('an off-centre grab keeps x', await everywhere('x'), X)
  await reset(); await drag([59, 58], [79, 58]); t.is('an off-centre grab keeps y', await everywhere('y'), Y)
  await reset(); await drag([59, 58]); t.is('a press on the thumb changes and commits nothing', [(await read()).model, await commits()], [START, []])
  await reset(BETWEEN); await drag([54, 61], [54, 41]); t.is('a value between two steps survives on x', (await read()).model.x, BETWEEN.x)
  await reset(BETWEEN); await drag([54, 61], [74, 61]); t.is('a value between two steps survives on y', (await read()).model.y, BETWEEN.y)
  await reset(); await drag([54, 61], [74, 41], [54, 41]); t.is('an axis moved back is the starting value', (await read()).model.x, START.x)

  await reset(); await drag([54, 61], [74, 41])
  t.is('a diagonal moves both', [await changed('x'), await changed('y')], [true, true])
  t.is('the release commits the pair once', await commits(), [(await read()).model])
  await page.click('#undo'); t.is('one undo restores both', (await read()).model, START)
  await reset(); await drag([20, 24])
  t.is('a press on the plane places both', (await read()).model, { x: Math.round(20 * 1000 ** 0.2), y: 0.75 })
  t.is('a press on the plane commits once', (await commits()).length, 1)

  for (const [name, from] of [['the thumb', [54, 61]], ['the plane', [20, 24]]]) {
    await reset(); await down(...from); await page.mouse.move(74, 41, { steps: 5 }); await page.keyboard.press('Escape')
    await page.mouse.move(80, 30); await page.mouse.up()
    t.is(`Escape restores both, from ${name}`, [(await read()).model, await commits()], [START, []])
  }
  await reset(); await page.focus('#sx')
  await page.keyboard.press('ArrowUp'); t.is('an arrow for y keeps x', await everywhere('x'), X); t.is('an arrow for y moves y', await changed('y'), true)
  await reset(); await page.keyboard.press('ArrowRight'); t.is('an arrow for x keeps y', await everywhere('y'), Y); t.is('an arrow for x moves x', await changed('x'), true)
  await reset(BETWEEN); await page.keyboard.press('ArrowUp'); await page.keyboard.press('ArrowDown'); t.is('arrows keep a value between two steps', (await read()).model.x, BETWEEN.x)
  await reset(); await page.fill('#nx', '440'); await page.keyboard.press('Tab')
  t.is('a typed value sets its own axis', (await read()).model, { x: 440, y: START.y })

  if (!cdp) return t.note('touch pointercancel not run: it needs CDP')
  await reset()
  await cdp.send('Emulation.setTouchEmulationEnabled', { enabled: true })
  const touch = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: x === undefined ? [] : [{ x, y }] })
  await touch('touchStart', 54, 61); await touch('touchMove', 64, 51); await touch('touchMove', 74, 41)
  t.is('touch: the drag is live', [await changed('x'), await changed('y')], [true, true])
  await touch('touchCancel')
  await page.waitForFunction(() => window.cancelled === 'touch')
  t.is('pointercancel restores both', [(await read()).model, await commits()], [START, []])
}

// ---- cases -------------------------------------------------------------------------------------------------------
const CASES = {
  shadow: { page: shadowPage, run: shadowRun, good: ['delegated', 'direct'], broken: {
    'host-path-0': ['open: icon', 'closed: icon'],
    'host-path-find': ['open: a button that is not its own', 'closed: icon'],
    'host-any-press': ['open: blank space', 'closed: blank space'],
  } },
  escape: { page: escapePage, run: escapeRun, good: ['one-per-press'], broken: {
    'per-event': ['picker: holding keeps the dialog open and the trigger focused', 'editor: holding reverts the draft and keeps the editor open'],
    'repeat-default-left': ['picker: holding keeps the dialog open and the trigger focused', 'editor: holding reverts the draft and keeps the editor open'],
    'swallow-every-repeat': ['a held arrow keeps moving', 'a held letter keeps typing'],
    'claim-every-escape': ['with nothing open Escape is left alone'],
  } },
  copy: { page: copyPage, run: copyRun, good: ['guarded'], broken: {
    unguarded: ['field text, a word, the tool', 'no object selected'],
    'target-only': ['field text, a word, the tool', 'a word selected inside the tool', 'a caret in nested editable content'],
    'outer-target': ['a caret in a field inside a shadow root'],
    'no-selection-guard': ['a word selected inside the tool'],
    'no-context-guard': ['focus outside the tool'],
    'no-object-guard': ['no object selected'],
    'no-claimed-guard': ['an inner control that claimed the key'],
    'no-modifier-guard': ['an extra Shift', 'an extra Alt'],
    'no-composition-guard': ['during composition (synthetic keydown)'],
    'no-repeat-guard': ['a held shortcut exports once'],
    'no-focus-on-press': ['field text, a word, the tool'],
  }, only: { 'no-focus-on-press': 'webkit' } }, // the other engines focus the pressed button, so there it breaks nothing
  save: { page: savePage, run: saveRun, good: ['kept'], broken: {
    regenerated: ['Save delivers the reviewed bytes'],
    'false-success': ['a failed copy says so and claims no success'],
    'cleared-on-failure': ['a failed copy keeps the preview and the format', 'Save delivers the reviewed bytes'],
    'kept-on-replace': ['a new preview replaces the result'],
    'late-failure-shown': ['a failure of the replaced result is not reported over the new one'],
    'kept-after-failed-prepare': ['a failed preparation leaves nothing to save'],
    'kept-after-close': ['a closed panel leaves nothing to save'],
  } },
  plane: { page: planePage, input: (variant) => ({ variant, code: guideCode() }), run: planeRun, good: ['guide'], broken: {
    pixels: ['straight up keeps x', 'straight right keeps y', 'an off-centre grab keeps x', 'an off-centre grab keeps y'],
    'snaps-both': ['a value between two steps survives on x', 'a value between two steps survives on y'],
    'keys-snap-both': ['arrows keep a value between two steps'],
    'track-one-axis': ['a press on the plane places both'],
    'commits-each-move': ['the release commits the pair once'],
    'undo-per-axis': ['one undo restores both'],
    'cancel-commits': ['Escape restores both, from the thumb', 'Escape restores both, from the plane'],
    'cancel-one-axis': ['Escape restores both, from the thumb', 'Escape restores both, from the plane'],
  } },
}

const usage = (why) => { console.error(`${why}\nusage: node scripts/check-inputs.mjs <project-with-playwright> [all|${Object.keys(CASES).join('|')}] [chromium,webkit,firefox]`); process.exit(2) }
const [project, wanted = 'all', engines = 'chromium'] = process.argv.slice(2)
if (!project) usage('no Playwright project given')
if (wanted !== 'all' && !Object.hasOwn(CASES, wanted)) usage(`no case "${wanted}"`)
const names = engines.split(',')
if (names.some((n) => !['chromium', 'webkit', 'firefox'].includes(n))) usage(`no engine "${engines}"`)
let pw
{
  const dir = resolve(project), req = createRequire(join(dir, 'package.json'))
  for (const id of ['playwright', 'playwright-core', ...(existsSync(join(dir, 'index.js')) ? [dir] : [])]) { try { pw = req(id) } catch { continue } if (pw?.chromium) break }
  if (!pw?.chromium) usage(`no Playwright in ${dir}`)
}

let bad = 0
const say = (ok, line) => { if (!ok) bad++; console.log(`${ok ? 'ok  ' : 'BAD '} ${line}`) }
for (const engine of names) {
  let browser
  try { browser = await pw[engine].launch() } catch (error) { console.error(`no ${engine} to run: ${error.message.split('\n')[0]}`); process.exit(2) }
  console.log(`${engine} ${browser.version()} on ${process.platform}, real mouse and keyboard, no network`)
  /** one variant on a fresh page: { failed: [[name, got]], count, notes, error } */
  const trial = async (c, variant) => {
    const context = await browser.newContext({ acceptDownloads: true, viewport: { width: 800, height: 600 } })
    await context.route(/^(https?|wss?):/, (route) => route.abort()) // not `offline`: under it WebKit cannot read a Blob either
    const failed = [], notes = [], errors = []
    let count = 0
    const t = { note: (s) => notes.push(s), is: (name, got, want) => { count++; if (JSON.stringify(got) !== JSON.stringify(want)) failed.push([name, `${JSON.stringify(got)}, not ${JSON.stringify(want)}`]) } }
    try {
      const page = await context.newPage()
      page.setDefaultTimeout(10000)
      page.on('pageerror', (e) => errors.push(e.message))
      await page.setContent('<!doctype html><html lang="en"><head><title>fixture</title></head><body></body></html>')
      await page.evaluate(c.page, c.input ? c.input(variant) : variant)
      if (c.page === planePage) await page.evaluate(() => reset({ x: 850, y: 0.36 }))
      await c.run(page, t, { engine })
    } catch (e) { errors.push(e.message.split('\n')[0]) }
    await context.close()
    return { failed, notes, count, error: errors.join('; ') }
  }
  for (const [name, c] of Object.entries(CASES)) {
    if (wanted !== 'all' && wanted !== name) continue
    for (const variant of c.good) {
      const r = await trial(c, variant)
      say(!r.error && !r.failed.length, `${name} ${variant}: ${r.count - r.failed.length} of ${r.count} checks hold${r.error ? `; stopped: ${r.error}` : ''}`)
      for (const [n, got] of r.failed) console.log(`       ${n}: ${got}`)
      for (const n of r.notes) console.log(`       ${n}`)
    }
    for (const [variant, expected] of Object.entries(c.broken)) {
      if (c.only?.[variant] && c.only[variant] !== engine) continue
      const r = await trial(c, variant), hit = new Map(r.failed), missed = expected.filter((n) => !hit.has(n))
      say(!r.error && !missed.length, `${name} control ${variant}: ${r.error ? `stopped: ${r.error}` : missed.length ? `not caught by "${missed.join('", "')}"` : 'caught'}`)
      for (const n of expected) if (hit.has(n)) console.log(`       ${n}: ${hit.get(n)}`)
    }
  }
  await browser.close()
}
console.log(bad ? `check-inputs: ${bad} finding(s)` : 'check-inputs: every check held and every control was caught')
process.exit(bad ? 1 : 0)
