import test from 'node:test'
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {mkdtempSync, readdirSync, readFileSync, rmSync, statSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {prepare, propose} from '../scripts/icon-exchange.mjs'
import {migrationExample} from '../scripts/icon-lifecycle.mjs'

const root = new URL('../', import.meta.url)
const map = 'references/icon-records.md'
const read = path => readFileSync(new URL(path, root), 'utf8')
const example = name => JSON.parse(read('references/examples/' + name + '.json'))
const links = text => [...text.matchAll(/\]\(([^)#]+)(?:#[^)]*)?\)/g)].map(m => m[1])

function checkMap(text) {
  const rows = text.split('\n').filter(line => line.startsWith('|')).slice(2)
  const names = []
  for (const row of rows) {
    const [, name, source, reader, guide] = row.split('|')
    names.push(name.trim())
    for (const [cell, suffix] of [[source, /\.(svg|json|mjs)$/], [reader, /\.mjs$/], [guide, /\.md$/]]) {
      const paths = links(cell)
      assert.ok(paths.length, row)
      for (const path of paths) {
        assert.match(path, suffix)
        assert.ok(statSync(new URL('references/' + path, root)).isFile(), path)
      }
    }
  }
  for (const name of ['Sketch','Family','Constraints','Taxonomy','Icon','Geometry','Components',
    'Brief and reply','Composition','Variations','Measurements','Proofs','Drift','Provenance','Releases'])
    assert.ok(names.includes(name), name)
}

test('Every record has a source, reader and guide', () => {
  const text = read(map)
  checkMap(text)
  for (const path of links(text)) assert.ok(statSync(new URL('references/' + path, root)).isFile(), path)
  for (const [path] of text.matchAll(/scripts\/[\w-]+\.mjs/g)) assert.ok(statSync(new URL(path, root)).isFile(), path)
  for (const path of ['examples/pickup.svg','../scripts/icon-rules.mjs','icon-geometry.md'])
    assert.throws(() => checkMap(text.replaceAll('(' + path + ')', '(missing-' + path + ')')), /ENOENT/)
})

test('Every guide is within two links of the skill', () => {
  const guides = readdirSync(new URL('references/', root), {recursive:true})
    .filter(name => name.endsWith('.md')).map(name => 'references/' + name.replaceAll('\\','/'))
  const direct = links(read('SKILL.md')).filter(path => path.endsWith('.md'))
  const reachable = new Set(direct)
  for (const path of direct) {
    for (const link of links(read(path))) {
      const target = new URL(link, new URL(path, root))
      if (target.href.startsWith(root.href)) reachable.add(target.href.slice(root.href.length))
    }
  }
  assert.deepEqual(guides.filter(path => !reachable.has(path)), [])
})

test('The local source and explicit reply format agree even with swapped family names', () => {
  const pickup = example('transport'), field = example('field-signs')
  const untagged = {...pickup}
  delete untagged.exchange
  assert.throws(() => prepare(untagged, 'electric pickup'), /"exchange": "pickup"/)
  for (const [source, intent, reply, format] of [
    [{...pickup, family:field.family}, 'electric pickup', example('pickup-reply'), 'pickup'],
    [{...field, family:pickup.family}, 'overnight camping', {...example('field-reply'), family:pickup.family}, 'paths']
  ]) {
    const brief = prepare(source, intent)
    assert.equal(brief.format, format)
    assert.equal(reply.format, format)
    const original = structuredClone(brief)
    const {format:tag, ...legacy} = reply
    for (const invalid of [legacy, {...reply, format:'other'}, {...reply, format:tag==='paths'?'pickup':'paths'}])
      assert.throws(() => propose(brief, invalid), new RegExp('"format": "' + format + '"'))
    assert.throws(() => propose(brief, {...reply, extra:true}), /malformed/)
    assert.equal(propose(brief, {...legacy, format}).length, 2)
    assert.deepEqual(brief, original)
  }
})

test('The map names real review files and leads to the simulated release', t => {
  const dir = mkdtempSync(join(tmpdir(), 'icon-map-'))
  t.after(() => rmSync(dir, {recursive:true, force:true}))
  const out = join(dir, 'review')
  execFileSync(process.execPath, ['scripts/pickup.mjs', out], {cwd:root})
  const load = file => readFileSync(join(out, file), 'utf8')
  const overlay = execFileSync(process.execPath, ['scripts/proof.mjs','--overlay',
    join(out,'catalogue.json'),'before-16','after-16'], {cwd:root, encoding:'utf8'})
  assert.match(overlay, /<svg/)
  for (const [, file] of read(map).matchAll(/`([\w.-]+\.(?:json|svg|mask|html))`/g)) {
    if (!['overlay.html','pickup.svg','pickup.mask'].includes(file)) assert.ok(load(file))
  }
  const {blocked, clean} = JSON.parse(load('migration-study.json'))
  assert.equal(blocked.ok, false)
  assert.equal(clean.ok, true)
  const release = migrationExample(load('after-32.svg')).clean
  assert.equal(release.version, 3)
  assert.equal(release.drawings[0].name, 'electric-pickup')
  assert.deepEqual(release.drawings[0].files.map(f => f.path), ['pickup.svg','pickup.mask'])
})
