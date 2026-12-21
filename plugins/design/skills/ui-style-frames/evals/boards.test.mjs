import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import test from 'node:test'

const dir = new URL('../references/element-capture/', import.meta.url)
const index = readFileSync(new URL('index.md', dir), 'utf8')
const links = new Set(Array.from(index.matchAll(/\]\(([^)]+)\)/g), match => match[1]))

test('the index reaches each contact sheet and each standalone board', () => {
  for (const [edition, count] of [['portfolio', 12], ['artwork', 6], ['posters', 6]]) {
    const sheet = edition + '.png'
    assert.ok(links.has(sheet), sheet)
    const header = readFileSync(new URL(sheet, dir))
    assert.equal(header.toString('ascii', 1, 4), 'PNG', sheet)
    const boards = readdirSync(new URL(edition + '/', dir)).filter(name => name.endsWith('.webp'))
    assert.equal(boards.length, count, edition)
    for (const name of boards) {
      const path = edition + '/' + name
      assert.ok(links.has(path), path)
      const image = readFileSync(new URL(path, dir))
      assert.equal(image.toString('ascii', 8, 12), 'WEBP', path)
      assert.equal(image.readUInt32LE(4) + 8, image.length, path)
    }
  }
})

test('artwork and titled posters share the same territory numbers and names', () => {
  const names = edition => readdirSync(new URL(edition + '/', dir)).filter(n => n.endsWith('.webp')).sort()
  assert.deepEqual(names('artwork'), names('posters'))
})
