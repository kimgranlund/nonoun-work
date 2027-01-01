import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'

test('the square guide supplies a drawable scene and a valid poster', async () => {
  const guide = readFileSync(new URL('../references/tiles.md', import.meta.url), 'utf8')
  const scene = guide.match(/```html\n([^]*?)\n```/)?.[1]
  assert.ok(scene, 'missing scene.html example')
  const [, w, h] = scene.match(/<canvas id="tile" width="(\d+)" height="(\d+)"/) ?? []
  assert.ok(w === h && Number(w) > 0 && Number(w) % 2 === 0, 'expected an even square')
  const [, seconds, fps, poster] = guide.match(/export-tile\.mjs" scene\.html \S+ (\S+) (\S+) (\S+)$/m) ?? []
  const count = Math.round(seconds * fps)
  assert.ok(Number.isInteger(+fps) && fps > 0 && Number.isSafeInteger(count) && count >= 2)
  assert.ok(Number.isInteger(+poster) && poster >= 0 && poster < count)
  const window = {}
  let strokes
  const canvas = { getContext: type => {
    assert.equal(type, '2d')
    return { fillRect: (...args) => strokes.push(args) }
  } }
  runInNewContext(scene.split('<script>')[1].split('</script>')[0], {
    window, document: { querySelector: id => id === '#tile' ? canvas : null }
  })
  async function draw(phase) {
    strokes = []
    await window.drawTile(phase)
    assert.deepEqual(strokes[0], [0, 0, +w, +h])
    return strokes
  }
  const first = await draw(0)
  assert.notDeepEqual(await draw(Math.floor(count / 2) / count), first)
  assert.deepEqual(await draw(0), first)
})
