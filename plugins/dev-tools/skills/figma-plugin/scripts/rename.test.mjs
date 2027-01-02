import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'

test('the guide renames only an eligible selection and restores even a failing write', () => {
  const guide = readFileSync(new URL('../references/architecture.md', import.meta.url), 'utf8')
  const code = guide.split('## Rename selected rectangles')[1]?.match(/```js\n([\s\S]+?)```/)?.[1]
  assert.ok(code, 'missing one-shot command')
  const first = { type: 'RECTANGLE', name: 'A' }
  const last = { type: 'RECTANGLE', name: 'B', locked: true }
  function run(...selection) {
    const replies = []
    const figma = { currentPage: { selection }, closePlugin: message => replies.push(message) }
    runInNewContext(code, { figma })
    assert.equal(replies.length, 1)
    return replies[0]
  }
  assert.match(run(), /Select/)
  assert.match(run(first, last), /Select/)
  assert.match(run(first, { type: 'TEXT', name: 'B' }), /Select/)
  assert.match(run(first, { removed: true }), /Select/)
  assert.equal(first.name, 'A')
  last.locked = false
  const broken = new Proxy(last, {
    set(node, key, value) {
      node[key] = value
      if (value === 'Tile 2') throw Error('after write')
      return true
    },
  })
  assert.match(run(first, broken), /Restored/)
  assert.deepEqual([first.name, last.name], ['A', 'B'])
  const blocked = { ...last, set name(value) { throw Error('unavailable') } }
  assert.match(run(first, blocked), /partial changes/)
  assert.equal(first.name, 'A')
  assert.match(run(first, last), /Renamed/)
  assert.deepEqual([first.name, last.name], ['Tile 1', 'Tile 2'])
})
