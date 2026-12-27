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
    assert.equal(row.split('<svg ').length - 1,6)
    assert.equal(row.split(`width="${w*size/h}" height="${size}"`).length - 1,2)
    for (const {d} of paths) assert.equal(row.split(' d="'+d+'"').length - 1,6)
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

test('a fresh drawing inherits the 32-cell starter grid and keeps its actual slot', t => {
  const { defaults } = JSON.parse(readFileSync(join(skill, 'references/family.template.json')))
  assert.deepEqual(defaults.box, [32, 32])
  assert.deepEqual(defaults.origin, [0, 0])
  assert.deepEqual(defaults.cells, [32, 32])
  assert.equal(defaults.step, 1)
  assert.equal(defaults.sizing.referencePx, 32)
  const drawing = { id:'a', size:16, paths:[{d:'M5 16H27',stroke:2}] }
  const result = render(fixture(t,[drawing]))
  const [native,,,,guide] = views(result)
  assert.match(native,/viewBox="0 0 32 32" width="16" height="16"/)
  assert.match(result.stdout,/Reference · 32 × 32 CSS px/)
  assert.match(result.stdout,/2 units → 1 px/)
  assert.equal(guide.match(/<line /g).length, 66 + 2)
  const rows = JSON.parse(gridStudy('--json'))
  for (const tier of rows.slice(0,5)) assert.equal(tier.master, defaults.box[0])
})

test('a 32-cell overlay leaves source coordinates and resolved ink intact', t => {
  for (const side of [16,256]) {
    const path = fixture(t,[{id:'a',box:[side,side],step:side/16,size:11,
      paths:[{d:'M2 3L8 8',stroke:side/16,nativeStroke:side/11}]}])
    const base = views(render(path))
    const trial = views(render(path,'--grid','32'))
    assert.equal(base[4].match(/<line /g).length, 34 + 2)
    assert.equal(trial[4].match(/<line /g).length, 66 + 2)
    for (const i of [0,1,2,3,5]) assert.equal(trial[i],base[i])
    for (const grid of ['0','3.5','129','bad']) assert.notEqual(render(path,'--grid',grid).status,0)
  }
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

test('family example resolves its reference row, roles and masters in the teaching catalogue', () => {
  const read = name => JSON.parse(readFileSync(join(skill, 'references', name)))
  const blank = read('family.template.json')
  const example = read('noise-icons/family.example.json')
  const byId = new Map(icons.map(icon => [icon.id, icon]))
  const masters = new Map(example.masters.map(master => [master.id, master]))
  assert.equal(example.defaults.sizing.referencePx, read('noise-icons/catalogue.json').referencePx)
  assert.equal(example.source.registry, 'catalogue.json')
  assert.deepEqual(Object.keys(example).sort(), Object.keys(blank).sort())
  assert.deepEqual(example.entryTemplate, blank.entryTemplate)
  assert.equal(blank.entryTemplate.decision, 'pending')
  assert.ok(Object.values(blank.referenceRow).every(id => id === ''))
  assert.deepEqual(Object.keys(example.referenceRow).sort(), Object.keys(blank.referenceRow).sort())
  for (const id of Object.values(example.referenceRow)) {
    assert.ok(byId.has(id), 'Missing reference ' + id)
    assert.notEqual(id, 'undo-heavy')
  }
  for (const role of example.roles) {
    assert.ok(example.taxonomy.detail.includes(role.detail))
    assert.ok(example.taxonomy.mark.includes(role.mark))
    const master = masters.get(role.master)
    assert.ok(master, 'Missing master ' + role.master)
    assert.ok(role.neighbours.length)
    for (const id of role.neighbours) {
      const icon = byId.get(id)
      assert.ok(icon, 'Missing neighbour ' + id)
      assert.deepEqual(icon.box, master.box)
      assert.equal(icon.size, master.sizePx)
      assert.equal(icon.paths[0].stroke ?? null, master.stroke)
      const override = example.exceptions.find(item => item.id === id)?.nativeStroke
      assert.equal(icon.paths[0].nativeStroke, override ?? master.nativeStroke)
      if (master.arch) assert.equal(icon.paths[1].nativeStroke, master.arch.nativeStroke)
    }
  }
  for (const {compare} of example.techniques) {
    for (const id of compare) assert.ok(byId.has(id), 'Missing comparison ' + id)
  }
})

test('a blank entry has a place for the decision, the correction and what is still open', () => {
  const { entryTemplate } = JSON.parse(readFileSync(join(skill, 'references/family.template.json')))
  assert.deepEqual(entryTemplate.filledVersion, { suitable: null, reason: '' })
  assert.deepEqual(entryTemplate.reviews, [{
    sizePx: null, state: '', change: '', reason: '', correction: '', keptFixed: '',
    measured: [], seen: { drawing: '', type: '' }, recognition: 'open'
  }])
  assert.deepEqual(entryTemplate.openChecks, [])
})

function views(output) {
  assert.equal(output.status,0,output.stderr)
  return [...output.stdout.matchAll(/<svg .*?<\/svg>/gs)].map(m=>m[0])
}

test('the target and its enlargement share the fitted weight, reference and reuse use the base', () => {
  const [light,dark,ref,reverse,construction,clean] = views(render(file,'caret'))
  assert.equal(light,dark)
  assert.equal(ref,reverse)
  for (const view of [light,construction,clean]) assert.match(view,/stroke-width="23.2727"/)
  assert.match(ref,/width="24" height="24".*stroke-width="16"/)
  assert.match(construction,/<rect x="48" y="48" width="160" height="160"/)
  assert.doesNotMatch(clean,/<rect|<line/)
  const field = render(file,'--size','16','connector')
  assert.match(field.stdout,/Target note \(18 px\)/)
  const [reuse] = views(field)
  assert.match(reuse,/width="16" height="16".*stroke-width="16"/)
  assert.doesNotMatch(reuse,/14\.2222/)
  assert.match(views(render(file,'clasp'))[0],/<path fill="currentColor".*<path fill="none".*stroke-width="21.3333"/)
})

test('Markings v2 preserves individual dots, mixed paths, retained weights and a native solid grid', t => {
  const path=fixture(t,[])
  const base={size:18,d:'M2 4L10 4'}
  const icons=[
    {...base,id:'round',nativeStroke:14.2222,dots:[[3,4]],dotRadius:11,keyline:'circle'},
    {...base,id:'mixed',size:12,shackle:{d:'M3 4V2H9V4',stroke:16,nativeStroke:21.3333}},
    {...base,id:'mask',filled:true,grid:16,size:16,keyline:'square'},
    {...base,id:'retained',stroke:24,dots:[[3,4]]}
  ]
  const book={name:'NOISE Markings',version:2,grid:256,step:16,referencePx:24,stroke:16,
    dotRadius:12,keylines:{circle:[216,216],square:[192,192]},icons}
  writeFileSync(path,JSON.stringify(book))
  const [ring,,common,,guide]=views(render(path,'round'))
  assert.match(ring,/stroke-width="14.2222".*r="11"/)
  assert.match(common,/stroke-width="16".*r="11"/)
  assert.match(guide,/<ellipse cx="128" cy="128" rx="108" ry="108"/)
  const [mixed,,mixedRef]=views(render(path,'mixed'))
  assert.match(mixed,/<path fill="currentColor".*<path fill="none".*stroke-width="21.3333"/)
  assert.match(mixedRef,/stroke-width="16"/)
  const [solid,,,,guides]=views(render(path,'mask'))
  assert.match(solid,/viewBox="0 0 16 16"/)
  assert.doesNotMatch(solid,/stroke-width|transform/)
  assert.match(guides,/<rect x="2" y="2" width="12" height="12"/)
  assert.match(views(render(path,'retained'))[0],/stroke-width="24".*r="12"/)
  writeFileSync(path,JSON.stringify({...book,version:1}))
  assert.notEqual(render(path).status,0)
})

test('rejects invalid size, fitted strokes on fills and non-numeric keylines', t => {
  const a=icons[0]
  for (const result of [render(file,'--size','0'),render(file,'--size','bad'),
    render(fixture(t,[{...a,paths:[{d:'M0 0Z',nativeStroke:1}]}])),
    render(fixture(t,[{...a,paths:[{...a.paths[0],nativeStroke:-1}]}])),
    render(fixture(t,[{...a,guides:{keyline:{shape:'rect',width:'bad',height:1}}}]))]) {
    assert.notEqual(result.status,0)
    assert.equal(result.stdout,'')
  }
})

function gridStudy(...args) {
  const result = spawnSync(process.execPath, [join(skill, 'scripts/grid-study.mjs'), ...args], { encoding: 'utf8' })
  assert.equal(result.status, 0, result.stderr)
  return result.stdout
}

test('eight radio tiers resolve to the documented grids, keylines and sizes', () => {
  const rows = JSON.parse(gridStudy('--json'))
  const guide = readFileSync(join(skill, 'references/grid-and-size.md'), 'utf8')
  assert.deepEqual(rows.map(t => t.px), [8, 12, 16, 24, 32, 64, 128, 256])
  assert.deepEqual(rows.map(t => t.cells), [32, 32, 32, 32, 32, 64, 128, 256])
  for (const { name, cells, master, step, px, cabinet } of rows) {
    assert.equal(cells * step, master)
    assert.ok(guide.includes(`| ${name} | ${cells} × ${cells} | ${master} × ${master} | ${step} | ${px} |`), name)
    const [x, y, w, h] = cabinet
    assert.ok(x >= 0 && y >= 0 && w > 0 && h > 0 && x + w <= px && y + h <= px, name)
  }
})

test('the published plate matches the generator and the inspector preserves fitted sizes', () => {
  const sheet = gridStudy('--sheet')
  assert.equal(sheet, readFileSync(join(skill, 'references/radio.svg'), 'utf8'))
  const html = gridStudy()
  const drawings = new Set()
  const articles = html.match(/<article [\s\S]*?<\/article>/g)
  assert.equal(articles.length, 8)
  JSON.parse(gridStudy('--json')).forEach(({ px, master, cells }, i) => {
    const article = articles[i]
    const native = `width="${px}" height="${px}" viewBox="0 0 ${master} ${master}"`
    assert.equal(article.split(native).length - 1, 2)
    const art = article.match(/<g transform="scale\([^)]+\)">.*?<\/g>(?=<g class="grid")/)[0]
    assert.ok(sheet.includes(art))
    drawings.add(art)
    assert.equal(article.split('class="grid"')[1].split('</g>')[0].split('<path ').length, cells + 2)
    assert.ok(article.includes('class="keyline"'))
  })
  assert.equal(drawings.size, 8)
  assert.equal(html.match(/<canvas /g).length, 6)
  assert.equal(html.match(/aria-label="App icon sketch of a radio"/g).length, 4)
  assert.doesNotMatch(html, /<script[^>]+src=|<image |\b(?:NaN|Infinity|undefined)\b/)
})

function lookup(...terms) {
  return spawnSync(process.execPath, [join(skill, 'scripts/read.mjs'), ...terms], {encoding: 'utf8'})
}

test('lookup finds the requested section without its neighbours', () => {
  const index = lookup().stdout.trim().split('\n')
  for (const [doc, query] of [['drawing', 'curves'], ['apple-app-icons', 'canvas'], ['grid-and-size', 'master changes'], ['family', 'angles']]) {
    assert.ok(index.includes(doc + '.md'))
    const source = readFileSync(join(skill, 'references', doc + '.md'), 'utf8')
    const sections = source.split(/^## /m).slice(1)
    const found = sections.find(s => s.split('\n')[0].toLowerCase().includes(query))
    assert.ok(found)
    assert.equal(lookup(doc, query).stdout.trim(), '## ' + found.trim())
    assert.ok(lookup(doc).stdout.length < source.length)
  }
  for (const args of [['drawing', 'a'], ['drawing', 'missing'], ['../SKILL.md']]) {
    const error = lookup(...args)
    assert.equal(error.status, 1)
    assert.equal(error.stdout, '')
  }
})

test('catalogue lookup lists IDs and returns only the selected record or field', () => {
  const path = ['noise-icons/catalogue.json', 'icons']
  assert.deepEqual(lookup(...path, '--list').stdout.trim().split('\n'), icons.map(i => i.id))
  const entry = icons.find(i => i.id === 'caret')
  assert.deepEqual(JSON.parse(lookup(...path, entry.id).stdout), entry)
  assert.equal(JSON.parse(lookup(...path, entry.id, 'size').stdout), entry.size)
  assert.equal(lookup(...path, 'unknown').status, 1)
  assert.equal(lookup(...path, entry.id, 'size', '--list').status, 1)
})

test('radio antenna caps meet the rounded cabinet on a shared tangent', () => {
  const sheet = gridStudy('--sheet')
  // Upper-left corner B(t) = (left + r t², top + r (1−t)²) in specimen pixels.
  for (const [name, left, top, r, tipX, tipY] of [
    ['Glyph', 1.5, 5.5, 1.5, 11.5, .5],
    ['Icon', 2.75, 8.75, 2.25, 17, 1],
    ['Detailed icon', 3, 11, 2, 21, 2]
  ]) {
    const art = sheet.split('aria-label="Radio · ' + name + '"')[1].split('</svg>')[0]
    const start = art.match(/<path d="M([\d.]+) ([\d.]+)([Ll])([\d.]+) (-?[\d.]+)/)
    const [x, y, u, v] = [start[1], start[2], start[4], start[5]].map(Number)
    const relative = start[3] === 'l'
    assert.equal(relative ? x + u : u, tipX)
    assert.equal(relative ? y + v : v, tipY)
    const t = Math.sqrt((x - left) / r)
    assert.ok(t > 0 && t < 1 && Math.abs(top + r * (1 - t) ** 2 - y) < .0001, name + ' cap on rim')
    const cross = (tipX - x) * (t - 1) - (tipY - y) * t
    assert.ok(Math.abs(cross) < .0001, name + ' continuous direction')
  }
})

test('32 px selects a distinct master while the comparison keeps its own geometry', t => {
  const path = fixture(t, [])
  const master = {
    d:'M6 9H26', dots:[[8,12]], dotRadius:1.5, keyline:'wide', change:'redrawn',
    construction:{points:[[6,9],[26,9]]}
  }
  const source = {size:18, d:'M32 72H224', nativeStroke:14.2222, dots:[[64,96]]}
  const book = {
    name:'NOISE Markings', version:2, grid:256, step:8, stroke:16, dotRadius:12, referencePx:24,
    optical:{size:32, grid:32, step:1, stroke:2, keylines:{wide:[28,20]}},
    icons:[{id:'bar', ...source, master}]
  }
  writeFileSync(path, JSON.stringify(book))
  const [large,,reference,,guides,ink] = views(render(path,'--size','32','bar'))
  assert.match(large,/viewBox="0 0 32 32".*stroke-width="2".*M6 9H26.*r="1.5"/)
  assert.match(ink,/stroke-width="2".*M6 9H26/)
  assert.match(guides,/<rect x="2" y="6" width="28" height="20"/)
  assert.match(guides,/<circle cx="6" cy="9"/)
  assert.match(reference,/viewBox="0 0 256 256".*width="24".*stroke-width="16".*M32 72H224.*r="12"/)
  assert.match(views(render(path,'--grid','32','bar'))[0],/stroke-width="14.2222".*M32 72H224/)
  assert.match(views(render(path,'--size','16','bar'))[0],/stroke-width="16".*M32 72H224/)
})

test('an all-sizes return replaces even the native and reference paths', t => {
  const path = fixture(t, [])
  const master = {allSizes:true, change:'tangent', d:'M24 18L18 24', stroke:2}
  const book = {
    name:'NOISE Markings', version:2, grid:256, step:8, stroke:16, referencePx:24,
    optical:{size:32, grid:32, step:1, stroke:2},
    icons:[{id:'return', size:16, d:'M12 8L6 11', stroke:24, master}]
  }
  writeFileSync(path, JSON.stringify(book))
  for (const args of [[], ['--size','32']]) {
    const result = render(path,...args)
    for (const svg of views(result)) {
      assert.match(svg,/viewBox="0 0 32 32"/)
      assert.match(svg,/stroke-width="2".*M24 18L18 24/)
      assert.doesNotMatch(svg,/M12 8L6 11/)
    }
    assert.ok(result.stdout.includes(args.length ? '2 units → 2 px' : '2 units → 1 px'))
  }
})
