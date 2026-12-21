// Run the actual starter entry against a small Figma test double. No network or document access.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { runInNewContext } from 'node:vm'

const source = readFileSync(new URL('../templates/editable-label/code.js', import.meta.url), 'utf8')
const request = { type: 'create', id: 1, value: '  Ready  ' }
function host(fault) {
  const prior = { id: 'prior' }
  const page = { id: 'A', selection: [prior] }
  const state = { nodes: [], removed: [], replies: [], commits: 0, page, prior }
  let loaded = false
  function make(type) {
    assert.ok(loaded, 'No creation before font readiness')
    const node = {
      type, width: 80, height: 30, removed: false,
      remove() { this.removed = true; state.removed.push(type) },
      appendChild(child) { this.child = child; child.textAutoResize = 'NONE' },
    }
    state.nodes.push(node)
    return node
  }
  const figma = {
    currentPage: page, viewport: { center: { x: 100, y: 100 } },
    showUI(html, options) { assert.equal(html, 'bundled'); assert.equal(options.themeColors, true) },
    ui: { postMessage(reply) {
      if (fault === 'reply') throw Error('Disconnected')
      state.replies.push(reply)
    } },
    async loadFontAsync(face) {
      assert.equal(face.family, 'Inter')
      if (fault === 'font') throw Error('No font')
      if (fault === 'page') figma.currentPage = { id: 'B' }
      loaded = true
    },
    createFrame() { return make('FRAME') },
    createText() {
      const node = make('TEXT')
      if (fault === 'setter') Object.defineProperty(node, 'characters', { set() { throw Error('Host rejected write') } })
      return node
    },
    commitUndo() {
      if (fault === 'commit') throw Error('Commit failed')
      state.commits++
    },
  }
  runInNewContext(source, { figma, __html__: 'bundled' })
  return { ...state, send: figma.ui.onmessage, commits: () => state.commits }
}

test('creates editable text, reapplies sizing after attachment and commits once', async () => {
  const h = host()
  await h.send(request)
  const [frame, text] = h.nodes
  assert.equal(frame.child, text)
  assert.equal(text.characters, 'Ready')
  assert.equal(text.textAutoResize, 'WIDTH_AND_HEIGHT')
  assert.equal(frame.layoutMode, 'HORIZONTAL')
  assert.equal(frame.primaryAxisSizingMode, 'AUTO')
  assert.equal(frame.counterAxisSizingMode, 'AUTO')
  assert.equal(h.page.selection[0], frame)
  assert.equal(h.commits(), 1)
  assert.equal(h.replies[0].ok, true)
  assert.equal(h.replies[0].id, 1)
})

test('invalid messages cannot create nodes and a corrected request works', async () => {
  const h = host()
  for (const msg of [null, {}, { ...request, type: 'other' }, { ...request, id: '1' }]) await h.send(msg)
  for (const [i, value] of [null, '  ', 'x'.repeat(61), 'a\nb'].entries())
    await h.send({ ...request, id: i + 1, value })
  assert.equal(h.replies.length, 4)
  assert.ok(h.replies.every(r => r.ok === false && r.reason === 'input'))
  assert.equal(h.nodes.length, 0)
  await h.send({ ...request, id: 5 })
  assert.equal(h.commits(), 1)
})

test('simultaneous and replayed requests produce a single write', async () => {
  const h = host()
  await Promise.all([h.send(request), h.send(request)])
  await h.send(request)
  assert.equal(h.replies.length, 1)
  assert.equal(h.commits(), 1)
})

for (const fault of ['page', 'font', 'setter', 'commit']) test('safe failure at ' + fault, async () => {
  const h = host(fault)
  await h.send(request)
  assert.equal(h.commits(), 0)
  assert.equal(h.page.selection[0], h.prior)
  assert.deepEqual(h.removed, ['page', 'font'].includes(fault) ? [] : ['TEXT', 'FRAME'])
  assert.ok(h.nodes.every(node => node.removed))
  assert.equal(h.replies[0].ok, false)
})

test('a lost acknowledgement cannot roll back or repeat a committed label', async () => {
  const h = host('reply')
  await assert.rejects(h.send(request), /Disconnected/)
  await h.send(request)
  assert.equal(h.commits(), 1)
  assert.equal(h.removed.length, 0)
})

test('a distinct request during font loading gets a terminal reply and cannot replay later', async () => {
  const h = host()
  const first = h.send(request)
  const second = { ...request, id: 2 }
  await h.send(second)
  await first
  const rejected = h.replies.find(r => r.id === 2)
  assert.equal(rejected?.reason, 'busy')
  assert.equal(rejected.ok, false)
  assert.equal(h.replies.find(r => r.id === 1)?.ok, true)
  await h.send(second)
  assert.equal(h.commits(), 1)
  await h.send({ ...request, id: 3 })
  assert.equal(h.commits(), 2)
})
