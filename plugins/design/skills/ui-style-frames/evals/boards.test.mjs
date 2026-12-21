import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import test from 'node:test'

for (const [project, editions] of Object.entries({
  'element-capture': { portfolio: 12, artwork: 6, posters: 6 },
  maison: { portfolio: 4 },
  noise: { portfolio: 12 }
})) {
  test(project + ' links every contact sheet and board', () => {
    const dir = new URL('../references/' + project + '/', import.meta.url)
    const index = readFileSync(new URL('index.md', dir), 'utf8')
    const links = new Set(Array.from(index.matchAll(/\]\(([^)]+)\)/g), match => match[1]))
    for (const [edition, count] of Object.entries(editions)) {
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
}

test('artwork and titled posters share the same territory numbers and names', () => {
  const dir = new URL('../references/element-capture/', import.meta.url)
  const names = edition => readdirSync(new URL(edition + '/', dir)).filter(n => n.endsWith('.webp')).sort()
  assert.deepEqual(names('artwork'), names('posters'))
})

for (const [project, source, squareFormat, squareDir = 'squares'] of [
  ['element-capture', 'artwork', 'png'],
  ['element-capture', 'portfolio', 'webp', 'portfolio-square'],
  ['maison', 'portfolio', 'png'],
  ['noise', 'portfolio', 'webp']
]) {
  test(project + ' ' + source + ' pairs stills with the matching loops and links each file', () => {
    const dir = new URL('../references/' + project + '/', import.meta.url)
    const index = readFileSync(new URL('index.md', dir), 'utf8')
    const links = new Set(Array.from(index.matchAll(/\]\(([^)]+)\)/g), match => match[1]))
    const sheet = squareDir + '.png'
    assert.ok(links.has(sheet), sheet)
    assert.equal(readFileSync(new URL(sheet, dir)).toString('ascii', 1, 4), 'PNG')
    const stems = readdirSync(new URL(source + '/', dir)).filter(n => n.endsWith('.webp')).map(n => n.slice(0, -5))
    const formats = { [squareDir]: squareFormat, [source]: 'webp' }
    for (const [edition, ext] of Object.entries(formats)) {
      const folder = new URL(edition + '/', dir)
      const pairs = stems.flatMap(stem => [stem + '.' + ext, stem + '.mp4'])
      assert.deepEqual(readdirSync(folder).filter(n => !n.startsWith('.')).sort(), pairs.sort())
      for (const file of pairs) {
        const path = edition + '/' + file
        assert.ok(links.has(path), path)
        const data = readFileSync(new URL(path, dir))
        if (file.endsWith('.png')) {
          assert.equal(data.toString('ascii', 1, 4), 'PNG', path)
          assert.deepEqual([data.readUInt32BE(16), data.readUInt32BE(20)], [1080, 1080], path)
        } else if (file.endsWith('.webp')) {
          assert.equal(data.toString('ascii', 8, 12), 'WEBP', path)
          assert.equal(data.readUInt32LE(4) + 8, data.length, path)
        } else {
          assert.equal(data.toString('ascii', 4, 8), 'ftyp', path)
          assert.ok(data.includes('moov') && data.includes('mdat'), path)
        }
      }
    }
  })
}
