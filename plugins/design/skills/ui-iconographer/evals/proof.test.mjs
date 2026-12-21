import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const skill = fileURLToPath(new URL('../', import.meta.url))
const file = join(skill, 'references/noise-icons/catalogue.json')
const { icons } = JSON.parse(readFileSync(file))
function render(input, ...ids) {
  return spawnSync(process.execPath, [join(skill,'scripts/proof.mjs'),input,...ids], {encoding:'utf8'})
}
function fixture(t, icons) {
  const dir = mkdtempSync(join(tmpdir(), 'proof-'))
  t.after(() => rmSync(dir, {recursive:true}))
  const path = join(dir, 'input.json')
  writeFileSync(path, JSON.stringify({title:'<test>',icons}))
  return path
}

test('all specimens have actual-size light and dark views, construction and clean ink', () => {
  const {status,stdout,stderr} = render(file)
  assert.equal(status, 0, stderr)
  const rows = stdout.split('<article>').slice(1)
  assert.equal(rows.length, icons.length)
  icons.forEach(({id,box:[w,h],size,paths},index) => {
    const row = rows[index]
    assert.ok(row.includes('<h2>'+id+'</h2>'))
    assert.equal(row.split('<svg ').length - 1,4)
    assert.equal(row.split(`width="${w*size/h}" height="${size}"`).length - 1,2)
    for (const {d} of paths) assert.equal(row.split(' d="'+d+'"').length - 1,4)
    assert.doesNotMatch(row.slice(row.lastIndexOf('<svg')), /<line/)
  })
  assert.match(stdout,/stroke="#da460b"/)
  assert.match(stdout,/fill="currentColor" fill-rule="nonzero"/)
})

test('turns reflect anchors and handles together, trial isolates one variable', () => {
  const lookup = id => icons.find(i=>i.id===id)
  const a=lookup('undo'), b=lookup('redo'), heavy=lookup('undo-heavy')
  for (const group of ['points','handles']) {
    const mirror = point => point.map((x,i)=>i%2 ? x : a.box[0]-x)
    assert.deepEqual(a.guides[group].map(mirror), b.guides[group])
  }
  assert.equal(a.paths[0].d,heavy.paths[0].d)
  assert.notEqual(a.paths[0].stroke,heavy.paths[0].stroke)
  const {stdout,status}=render(file,'redo','undo')
  assert.equal(status,0)
  assert.deepEqual([...stdout.matchAll(/<h2>(.*?)<\/h2>/g)].map(m=>m[1]),['redo','undo'])
})

test('other families retain their dimensions, strokes, fills and text', t => {
  const icon={id:'A & B',box:[10,12],step:1,size:24,note:'<script>',paths:[
    {d:'M1 5h8v7H1z'},{d:'M3 5V3H7V5',stroke:1.6,cap:'butt',join:'miter'}
  ]}
  const {stdout,status}=render(fixture(t,[icon]))
  assert.equal(status,0)
  assert.match(stdout,/width="20" height="24"/)
  assert.match(stdout,/stroke-width="1.6" stroke-linecap="butt" stroke-linejoin="miter"/)
  assert.match(stdout,/A &amp; B/)
  assert.match(stdout,/&lt;script&gt;/)
  assert.doesNotMatch(stdout,/<script>/)
})

test('bad IDs, paths and grids fail before emitting a proof', t => {
  const a=icons[0]
  for (const result of [render(file,'no-such-id'),render(fixture(t,[a,a])),
    render(fixture(t,[{...a,paths:[{d:'M1 2"/><script>'}]}])),
    render(fixture(t,[{...a,step:0}]))]) {
    assert.notEqual(result.status,0)
    assert.equal(result.stdout,'')
  }
})

test('overlay preserves the original origin and rejects mismatched drawings', () => {
  const output = render(file,'--overlay','undo-heavy','undo')
  assert.equal(output.status,0)
  assert.match(output.stdout,/mix-blend-mode:multiply/)
  assert.match(output.stdout,/Orange · undo-heavy/)
  assert.match(render(file,'--overlay','undo','undo').stdout,/Identical drawing data/)
  assert.notEqual(render(file,'--overlay','undo','play').status,0)
  assert.notEqual(render(file,'--overlay','undo').status,0)
})
