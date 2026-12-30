import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { cpSync, readFileSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { makeFont } from './test-font.mjs'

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

// Taken from the proof before the type specimen existed. Renew them only for a wanted change to the teaching catalogue
// or to every proof.
test('a catalogue without a type specimen gives the same bytes as before the setting', () => {
  for (const [hash, ...args] of [
    ['45c4e3459a4616af44fffb6da8dee10b593156851d416235aeb6757c9892a45c', file],
    ['dd578894fceeeceeec6bd9557d67e701c0b4e2e82fc7fc839aa20f7cca1ac56a', '--overlay', file, 'undo-heavy', 'undo'],
    ['79a6bd638546d569f0add91a985277f6e7a7932db5d0de20bd0b4d1687f29361', '--size', '16', file],
    ['b80854cae5cf72e80b22568e1655651f3f33aa23cdc0bc388e8bace53f1dc8ca', '--grid', '32', file]
  ]) assert.equal(createHash('sha256').update(render(...args).stdout).digest('hex'), hash, args.join(' '))
})

const font = { family:'Test Sans', file:'font.ttf', weight:550, size:13, letterSpacing:-.25, lineHeight:20 }
const row = { label:'Save', current:'old', trial:'new', neighbour:'next', slots:[[24,24],[40,30]], target:[44,36],
  correction:'Longer handle', keptFixed:'Both ends', note:'Look at the join' }
const line = (id, d, more) => ({ id, size:16, paths:[{d, stroke:2}], ...more })
const drawings = [line('old','M8 8L24 24'), line('new','M8 16H24'), line('next','M16 8V24',{size:14})]
function specimen(t, change = {}, bytes = makeFont({ x:500, cap:700 })) {
  const path = fixture(t, change.icons ?? drawings)
  if (bytes) writeFileSync(join(dirname(path), 'font.ttf'), bytes)
  writeFileSync(path, JSON.stringify({ title:'Specimen', icons:change.icons ?? drawings, typeSpecimen:{
    font:{...font, ...change.font}, rows:change.rows ?? [{...row, ...change.row}] } }))
  return path
}
// The bands of one kind, each as its cells.
const bands = (html, kind) => [...html.matchAll(new RegExp(`<div class="band ${kind} (light|dark)">(.*?)</div>\n?(?=<div class="band|<p>|<h4>)`, 'gs'))]
  .map(([, theme, body]) => ({ theme, cells: body.split('<div class="cell">').slice(1) }))
const art = html => [...html.matchAll(/<svg .*?<\/svg>/gs)].map(m => m[0])

test('the type specimen puts three drawings beside the same text at real size before any enlargement', t => {
  const { status, stdout, stderr } = render(specimen(t))
  assert.equal(status, 0, stderr)
  assert.ok(stdout.indexOf('class="band beside') < stdout.indexOf('class="pair'))
  const beside = bands(stdout, 'beside')
  assert.deepEqual(beside.map(b => b.theme), ['light', 'dark'])
  for (const { cells } of beside) {
    assert.equal(cells.length, 3)
    cells.forEach((cell, i) => {
      assert.ok(cell.includes(['M8 8L24 24', 'M8 16H24', 'M16 8V24'][i]))
      assert.ok(cell.includes(i === 2 ? 'width="14" height="14"' : 'width="16" height="16"'))
      assert.ok(cell.includes('</span>Save HOx 0123456789</div>'))
      assert.ok(cell.includes('class="target" style="width:44px;height:36px"><div class="slot" style="width:24px;height:24px"'))
    })
  }
  assert.ok(stdout.includes('.text{font:550 13px/20px "Test Sans";letter-spacing:-0.25px}'))
  assert.ok(stdout.includes('@font-face{font-family:"Test Sans";font-weight:550;'))
  assert.ok(stdout.includes('base64,' + makeFont({ x:500, cap:700 }).toString('base64') + ')'))
  for (const text of ['Correction: Longer handle', 'Stays fixed: Both ends', 'Note: Look at the join', 'trial · new · 16 CSS px high'])
    assert.ok(stdout.includes(text), text)
  assert.doesNotMatch(stdout, /<input[^>]* checked/)
  // Firefox restores a checkbox after a reload unless the page says no.
  assert.equal(stdout.match(/<input type="checkbox" id="guide-[a-z-]+" autocomplete="off"/g).length, 5)
  assert.equal(stdout.match(/<script/g).length, 1)
  assert.doesNotMatch(stdout, /<script[^>]|<link|<img|@import|https?:/)
  assert.ok(render('--size', '20', specimen(t)).stdout.includes('trial · new · 20 CSS px high'))
})

test('two drawings share a slot, and one drawing keeps its SVG in two slots', t => {
  const { stdout } = render(specimen(t))
  const same = bands(stdout, 'slots same-slot'), moved = bands(stdout, 'slots same-drawing')
  assert.equal(same.length, 2)
  assert.equal(moved.length, 2)
  const box = cell => cell.match(/class="slot" style="([^"]+)"/)[1]
  for (const { cells: [a, b] } of same) {
    assert.equal(box(a), box(b))
    assert.ok(a.includes('M8 8L24 24') && b.includes('M8 16H24'))
  }
  for (const { cells: [a, b] } of moved) {
    assert.deepEqual([box(a), box(b)], ['width:24px;height:24px', 'width:40px;height:30px'])
    assert.ok(a.includes('M8 16H24'))
    assert.deepEqual(art(a), art(b))
  }
})

test('the selected surface is a labelled sample of the same drawing and pretends to be no control', t => {
  const { stdout } = render(specimen(t))
  const sample = bands(stdout, 'sample')
  assert.deepEqual(sample.map(b => b.theme), ['light', 'dark'])
  for (const { cells } of sample) for (const cell of cells) {
    const [rest, selected] = art(cell)
    assert.equal(rest, selected)
    assert.match(cell, /class="surface selected"/)
  }
  const part = stdout.slice(stdout.indexOf('Selected surface</h4>'), stdout.indexOf('</section>'))
  assert.match(part, /<p>Sample, not a control\./)
  assert.doesNotMatch(part, /<(button|input|a|select|summary)\b|\b(role|tabindex|href|onclick|disabled|checked|aria-(?!hidden)[a-z]+|data-state)\b/)
})

test('a new meaning says that it has no current drawing', t => {
  const { status, stdout, stderr } = render(specimen(t, { row:{ current:undefined } }))
  assert.equal(status, 0, stderr)
  for (const kind of ['beside', 'slots same-slot', 'sample']) for (const { cells } of bands(stdout, kind))
    assert.match(cells[0], /^No current drawing/)
  assert.match(stdout, /current · none/)
  assert.match(stdout, /<p>none and new, both in/)
  assert.doesNotMatch(stdout, /Registered overlay/)
  // The three texts under a row are optional.
  const bare = render(specimen(t, { row:{ correction:undefined, keptFixed:undefined, note:undefined } })).stdout
  assert.doesNotMatch(bare, /Correction:|Stays fixed:|Note:|undefined/)
})

test('each row adds an overlay when both drawings share the box and the size', t => {
  const page = render(specimen(t)).stdout
  assert.match(page, /Orange · old<br>Blue · new/)
  assert.ok(page.indexOf('</section>') < page.indexOf('Registered overlay'))
  assert.ok(page.indexOf('Registered overlay') < page.indexOf('class="pair'))
  for (const icon of [line('new','M8 16H24',{size:18}), line('new','M8 16H24',{box:[32,16],step:1})]) {
    const out = render(specimen(t, { icons:[drawings[0], icon, drawings[2]] }))
    assert.equal(out.status, 0, out.stderr)
    assert.doesNotMatch(out.stdout, /Registered overlay/)
  }
})

test('text from the catalogue stays text in the page, its attributes and its styles', t => {
  const bad = '</style></script><b x="1">&'
  const icons = [line(bad,'M8 8L24 24'), line('t' + bad,'M8 16H24'), line('n' + bad,'M16 8V24')]
  const { status, stdout, stderr } = render(specimen(t, { icons, font:{ family:bad + '\\\n' },
    row:{ current:bad, trial:'t' + bad, neighbour:'n' + bad, label:bad, correction:bad, keptFixed:bad, note:bad } }))
  assert.equal(status, 0, stderr)
  assert.doesNotMatch(stdout, /<b x=/)
  assert.equal(stdout.match(/<\/style>/g).length, 1)
  assert.equal(stdout.match(/<\/script>/g).length, 1)
  const safe = '&lt;/style&gt;&lt;/script&gt;&lt;b x=&quot;1&quot;&gt;&amp;'
  for (const before of [`</span>`, `<h3>`, `Correction: `, `Stays fixed: `, `Note: `, `current · `, `data-loaded="Font loaded: `,
    `data-failed="The font `, `">The font `, '<p>']) assert.ok(stdout.includes(before + safe), before)
  for (const [before, id] of [[' · ', 't'], ['neighbour · ', 'n'], ['&amp; and ', 't'], ['<p>', 't']])
    assert.ok(stdout.includes(before + id + safe), before + id)
  assert.ok(stdout.includes('font-family:"\\3c \\2f style\\3e \\3c \\2f script\\3e \\3c b x\\3d \\22 1\\22 \\3e \\26 \\5c \\a "'))
})

test('a type specimen with a bad font or setting stops with a message and no page', t => {
  const cases = [
    [/cannot read the font file .*font\.ttf/, {}, null],
    [/not a TrueType, OpenType, WOFF or WOFF2 file: .*font\.ttf/, {}, Buffer.from('plain text')],
    [/expected a font family and a font file/, { font:{ family:' ' } }],
    [/expected a font family and a font file/, { font:{ file:undefined } }],
    ...[{ weight:0 }, { weight:1001 }, { weight:'bold' }, { size:0 }, { lineHeight:'20px' }, { letterSpacing:undefined }]
      .map(font => [/invalid font weight, size, letterSpacing or lineHeight/, { font }]),
    [/at least one row/, { rows:[] }],
    [/at least one row/, { rows:{ length:1 } }],
    [/a row needs a label/, { row:{ label:'' } }],
    [/a row needs a label/, { rows:[null] }],
    [/Unknown ID nobody/, { row:{ current:'nobody' } }],
    [/Unknown ID undefined/, { row:{ trial:undefined } }],
    [/Unknown ID undefined/, { row:{ neighbour:undefined } }],
    ...[undefined, [[24,24]], [[24,24],[24,24]], [[24,24],[40,30],[50,50]], [[24,0],[40,30]], [[24,24],[40]], [[24,24],['1px"',30]]]
      .map(slots => [/expected two different slots/, { row:{ slots } }]),
    [/expected a target/, { row:{ target:[44,'36px'] } }]
  ]
  const bare = specimen(t)
  writeFileSync(bare, JSON.stringify({ title:'Specimen', icons:drawings, typeSpecimen:{ rows:[row] } }))
  const error = out => out.stderr.match(/^\w*Error: .*/m)[0]
  assert.match(error(render(bare)), /expected a font family and a font file/)
  for (const [message, change, bytes] of cases) {
    const out = render(specimen(t, change, bytes))
    assert.notEqual(out.status, 0, String(message))
    assert.equal(out.stdout, '')
    assert.match(error(out), message)
  }
  for (const start of ['00010000', '4f54544f', '774f4646', '774f4632'])
    assert.equal(render(specimen(t, {}, Buffer.from(start + '00000000', 'hex'))).status, 0, start)
})

const examples = JSON.parse(readFileSync(join(skill, 'references/examples/catalogue.json')))
const example = id => examples.icons.find(icon => icon.id === id)
const exampleRow = trial => examples.typeSpecimen.rows.find(r => r.trial === trial)

test('the worked examples build with a font put beside them and show every case', t => {
  const dir = mkdtempSync(join(tmpdir(), 'examples-'))
  t.after(() => rmSync(dir, {recursive:true}))
  const path = join(dir, 'catalogue.json')
  writeFileSync(path, JSON.stringify(examples))
  assert.match(render(path).stderr, /cannot read the font file .*your-font\.ttf/)
  writeFileSync(join(dir, 'your-font.ttf'), makeFont({ x:500, cap:700 }))
  const { status, stdout, stderr } = render(path)
  assert.equal(status, 0, stderr)
  assert.deepEqual(examples.typeSpecimen.rows.map(r => r.trial), ['close-heavy', 'chat-filled', 'calendar-small',
    'typography-18-trial', 'typography-32-trial', 'lexicon-18-trial', 'lexicon-32-trial'])
  assert.deepEqual([...new Set(examples.icons.map(i => i.size))].sort((a, b) => a - b), [14, 16, 18, 32])
  assert.equal(stdout.match(/Registered overlay/g).length, 7)
  // The open sign is the same drawing at rest and on the selected surface.
  const [rest, selected] = art(bands(stdout, 'sample')[0].cells[0])
  assert.ok(rest.includes(example('close').paths[0].d))
  assert.equal(rest, selected)
  // The small calendar is another drawing than the large one at the same height.
  const [large, small] = art(bands(stdout, 'beside')[4].cells.join(''))
  for (const svg of [large, small]) assert.match(svg, /width="16" height="16"/)
  assert.notEqual(large, small)
  assert.match(exampleRow('calendar-small').note, /large drawing scaled down to 16 px/)
  for (const r of examples.typeSpecimen.rows) assert.ok(r.correction && r.keptFixed && r.neighbour, r.trial)
  for (const part of ['MIT License', 'Copyright (c) 2026 Kim Granlund', 'shall be included in all copies', 'WITHOUT WARRANTY OF ANY KIND'])
    assert.ok(stdout.includes(part), part)
})

test('the filled object keeps the openings of its outline', () => {
  const { dots, paths:[body] } = example('chat'), [fill, edge] = example('chat-filled').paths
  assert.equal(edge.d, body.d)
  assert.equal(fill.rule, 'evenodd')
  assert.equal(fill.d, body.d + dots.map(([x, y]) => `M${x - 2} ${y}a2 2 0 1 0 4 0a2 2 0 1 0 -4 0Z`).join(''))
})

test('the letter trials change what their text says and keep the rest', () => {
  const d = id => example(id).paths[0].d
  // The return of the a: the same ends and directions, longer handles, and less so in the large drawing.
  const grown = [18, 32].map(size => {
    const cut = id => { const parts = d(id).split(' C'), v = parts.at(-1).match(/[\d.]+/g).map(Number); return [parts.slice(0, -1).join(' C'), v] }
    const [head, before] = cut(`typography-${size}-before`), [head2, trial] = cut(`typography-${size}-trial`)
    assert.equal(head, head2)
    assert.deepEqual([before[1], ...before.slice(4), before[2]], [trial[1], ...trial.slice(4), trial[2]])
    assert.ok(trial[0] > before[0] && trial[3] > before[3])
    return trial[0] - before[0]
  })
  assert.ok(grown[0] > grown[1])
  // The spine stands on a whole pixel after a half pixel move at 18 px. At 32 px it already does, and stays.
  const spine = id => Number(d(id).match(/^M([\d.]+) 8 /)[1]) * example(id).size / 32
  assert.deepEqual(['lexicon-18-before', 'lexicon-18-trial', 'lexicon-32-before', 'lexicon-32-trial']
    .map(id => +spine(id).toFixed(3)), [9, 9.5, 16, 16])
  assert.match(exampleRow('lexicon-18-trial').note, /may leave the centre/)
  assert.match(exampleRow('lexicon-32-trial').note, /only put it off centre/)
})

test('a Markings registry can carry a type specimen too', t => {
  const path = specimen(t)
  const { typeSpecimen } = JSON.parse(readFileSync(path))
  const icons = ['old', 'new', 'next'].map(id => ({ id, size:16, d:'M32 128H224' }))
  writeFileSync(path, JSON.stringify({ name:'NOISE Markings', version:2, grid:256, step:8, stroke:16, referencePx:24, icons, typeSpecimen }))
  const { status, stdout, stderr } = render(path)
  assert.equal(status, 0, stderr)
  assert.equal(bands(stdout, 'beside').length, 2)
})

test('the browser check never passes without a project or its Playwright', t => {
  const check = (...args) => spawnSync(process.execPath, [join(skill, 'scripts/check-type-specimen.mjs'), ...args], { encoding:'utf8' })
  const none = check(), empty = check(dirname(fixture(t, [])))
  assert.equal(none.status, 2)
  assert.match(none.stdout, /^usage:/)
  assert.equal(empty.status, 2)
  assert.match(empty.stdout, /^no Playwright in /)
})

const cameraFile = join(skill, 'references/examples/camera-by-size.json')
const body = 'M4 10H10L12.5 6H19.5L22 10H28V26H4Z', ring = 'M12 18A4 4 0 1 1 20 18A4 4 0 1 1 12 18Z'
// Written out here, so an edit of the example or of its limit is seen.
const small = { paths:[body], strokes:['2.5'], dots:[['16','18','3.75']] }
const large = { paths:[body, ring], strokes:['2','2'], dots:[['16','18','1']] }
const shapes = svg => ({
  paths: [...svg.matchAll(/ d="([^"]+)"/g)].map(m => m[1]),
  strokes: [...svg.matchAll(/ stroke-width="([^"]+)"/g)].map(m => m[1]),
  dots: [...svg.matchAll(/<circle [^>]*cx="([^"]+)" cy="([^"]+)" r="([^"]+)"/g)].map(m => m.slice(1))
})
// 20 px belongs to the large drawing. Look just below, at and just above it.
function bothSides(input, tool = join(skill, 'scripts/proof.mjs')) {
  for (const [size, wanted, name] of [['19', small, 'small (below 20 px)'], ['19.99', small, 'small (below 20 px)'],
    ['20', large, 'large (from 20 px)'], ['21', large, 'large (from 20 px)']]) {
    const out = spawnSync(process.execPath, [tool, '--size', size, input], { encoding:'utf8' })
    const [light, dark, , , , enlarged] = views(out)
    for (const svg of [light, dark, enlarged]) assert.deepEqual(shapes(svg), wanted, size + ' px')
    assert.ok(out.stdout.includes(`<p>Drawing · ${name}<br>Reference drawing · large (from 20 px)</p>`), size + ' px')
    assert.ok(out.stdout.includes('Optical master · ' + size + ' × ' + size + ' CSS px'))
  }
}

test('the camera takes the right drawing just below, at and just above its limit', t => {
  bothSides(cameraFile)
  // Each wrong copy has to fail the same check.
  const wrong = (label, change) => {
    const data = JSON.parse(readFileSync(cameraFile)), [low, high] = data.icons[0].drawings
    change(low, high)
    const path = fixture(t, [])
    writeFileSync(path, JSON.stringify(data))
    assert.equal(render(path).status, 0, label)
    assert.throws(() => bothSides(path), { name:'AssertionError', message:/ px/ }, label)
  }
  wrong('limit one lower', (low, high) => { low.below = high.from = 19 })
  wrong('limit one higher', (low, high) => { low.below = high.from = 21 })
  wrong('small has the filled detail of large', (low, high) => { low.dots = high.dots })
  wrong('large has the filled detail of small', (low, high) => { high.dots = low.dots })
  wrong('small has the line weight of large', (low, high) => { low.paths[0].stroke = high.paths[0].stroke })
  wrong('large has the paths of small', (low, high) => { high.paths = [{ ...low.paths[0], stroke:2 }] })
  // The other end included: 20 px goes to the small drawing.
  const dir = mkdtempSync(join(tmpdir(), 'scripts-'))
  t.after(() => rmSync(dir, { recursive:true }))
  cpSync(join(skill, 'scripts'), dir, { recursive:true })
  const tool = join(dir, 'proof.mjs'), source = readFileSync(tool, 'utf8')
  bothSides(cameraFile, tool)
  const swapped = source.replace('size >= low && size < high', 'size > low && size <= high')
  assert.notEqual(swapped, source)
  writeFileSync(tool, swapped)
  assert.throws(() => bothSides(cameraFile, tool), { name:'AssertionError', message:/^20 px/ })
})

test('without a size the entry gives one, and the reference row takes its own drawing', () => {
  const out = render(cameraFile), [target, , reference] = views(out)
  assert.match(target, /width="16" height="16"/)
  assert.deepEqual(shapes(target), small)
  assert.match(reference, /width="32" height="32"/)
  assert.deepEqual(shapes(reference), large)
})

const mark = (name, x, more) => ({ name, paths:[{ d:`M${x} 8V24`, stroke:2 }], ...more })
const entry = (drawings, more) => ({ id:'tag', size:16, drawings, ...more })

test('exact sizes, ranges in any order and a fallback each give their drawing', t => {
  const taken = (icon, size) => {
    const out = render(fixture(t, [icon]), '--size', String(size))
    const [svg] = views(out)
    return [Number(svg.match(/ d="M(\d+)/)[1]), out.stdout.match(/<p>Drawing · (.*?)<br>/)[1]]
  }
  const mixed = entry([mark('c', 3, { from:20, below:24 }), mark('a', 1, { sizes:[12, 14] }), mark('b', 2, { from:16, below:20 }),
    mark('d', 4, { sizes:[24] }), mark('e', 5)], { fallback:'e' })
  for (const [size, x, text] of [[12, 1, 'a (exactly 12, 14 px)'], [14, 1, 'a (exactly 12, 14 px)'],
    [13, 5, 'e (no sizes of its own), the fallback for 13 px'], [15.9, 5, 'e (no sizes of its own), the fallback for 15.9 px'],
    [16, 2, 'b (from 16 px, below 20 px)'], [19.9, 2, 'b (from 16 px, below 20 px)'], [20, 3, 'c (from 20 px, below 24 px)'],
    [24, 4, 'd (exactly 24 px)'], [25, 5, 'e (no sizes of its own), the fallback for 25 px']])
    assert.deepEqual(taken(mixed, size), [x, text])
  // Separate exact slots leave no gap to fill, and a fallback may have sizes of its own.
  const slots = entry([mark('a', 1, { sizes:[16] }), mark('b', 2, { sizes:[32] })])
  assert.deepEqual(taken(slots, 32), [2, 'b (exactly 32 px)'])
  assert.deepEqual(taken({ ...slots, fallback:'a' }, 20), [1, 'a (exactly 16 px), the fallback for 20 px'])
})

test('an entry shares its group and note, and a drawing cannot replace the ID or the size', t => {
  const page = drawing => render(fixture(t, [entry([mark('a', 1, { from:1, ...drawing })], { group:'shared', note:'for all' })]))
  const plain = page({}), own = page({ group:'<own>', note:'one', id:'other', size:40, name:'<a>' })
  assert.match(plain.stdout, /<small>shared<\/small><h2>tag<\/h2>/)
  assert.match(plain.stdout, /<\/p>for all<\/article>/)
  assert.match(own.stdout, /<small>&lt;own&gt;<\/small><h2>tag<\/h2>/)
  assert.match(own.stdout, /<\/p>one<\/article>/)
  assert.ok(own.stdout.includes('Drawing · &lt;a&gt; (from 1 px)<br>Reference drawing · &lt;a&gt; (from 1 px)'))
  assert.match(views(own)[0], /width="16" height="16"/)
  // The note belongs to the drawing at every size it covers.
  assert.match(render('--size', '20', fixture(t, [entry([mark('a', 1, { from:1, note:'one' })])])).stdout, /<\/p>one<\/article>/)
})

test('neither row borrows the dots or the box of the other drawing', t => {
  const bare = mark('bare', 1), full = mark('full', 2, { box:[64, 64], dots:[[40, 40, 3]] })
  for (const [low, high] of [[bare, full], [full, bare]]) {
    const [target, , reference] = views(render(fixture(t, [entry([{ ...low, below:20 }, { ...high, from:20 }])])))
    for (const [svg, { name }] of [[target, low], [reference, high]]) {
      assert.deepEqual(shapes(svg).dots, name === 'full' ? [['40', '40', '3']] : [], name)
      assert.ok(svg.includes(name === 'full' ? 'viewBox="0 0 64 64"' : 'viewBox="0 0 32 32"'), name)
    }
  }
})

test('an old entry with a key named taken gives the same page as without it', t => {
  const icon = line('plain', 'M8 8L24 24')
  const out = render(fixture(t, [{ ...icon, taken:'x' }]))
  assert.equal(out.status, 0, out.stderr)
  assert.equal(out.stdout, render(fixture(t, [icon])).stdout)
})

test('a wrong list of drawings stops with the ID, the sizes and no page', t => {
  const a = mark('a', 1, { below:20 }), b = mark('b', 2, { from:20 })
  const limit = /^Error: tag: a needs exact sizes, or from and below with from smaller, not /
  const cases = [
    ['Error: tag: no drawing between 18 px and 20 px, in a (below 18 px) and b (from 20 px)', [b, { ...a, below:18 }]],
    ['Error: tag: no drawing between 16 px and 20 px, in a (exactly 16 px) and b (from 20 px)', [mark('a', 1, { sizes:[16] }), b]],
    ['Error: tag: no drawing between 20 px and 24 px, in a (below 20 px) and b (exactly 24 px)', [a, mark('b', 2, { sizes:[24] })]],
    ['Error: tag: sizes overlap in a (below 21 px) and b (from 20 px)', [b, { ...a, below:21 }]],
    ['Error: tag: sizes overlap in a (exactly 20 px) and b (from 20 px)', [mark('a', 1, { sizes:[20] }), b]],
    ['Error: tag: sizes overlap in b (from 20 px) and a (exactly 32 px)', [b, mark('a', 1, { sizes:[32] })]],
    ['Error: tag: sizes overlap in a (exactly 16 px) and b (exactly 16 px)', [mark('a', 1, { sizes:[16] }), mark('b', 2, { sizes:[16] })]],
    // A fallback fills a gap. It does not settle an overlap.
    ['Error: tag: sizes overlap in a (below 21 px) and b (from 20 px)', [{ ...a, below:21 }, b], { fallback:'a' }],
    ['Error: tag: no drawing for 16 px, only b (from 20 px)', [b]],
    ['Error: tag: no drawing for 32 px, only a (below 20 px)', [a]],
    ['Error: tag: missing paths for a (below 20 px)', [{ ...a, paths:undefined }, b], { size:32 }],
    ['Error: tag: missing paths for a (below 20 px)', [{ ...a, paths:[] }, b], { size:32 }],
    ['Error: tag: missing paths for a (below 20 px)', [{ ...a, paths:'M1 8V24' }, b], { size:32 }],
    ['Error: tag: the fallback c is not one of a (below 20 px), b (from 20 px)', [a, b], { fallback:'c' }],
    ['Error: tag: a has no sizes and is not the fallback', [mark('a', 1), b], { fallback:'b' }],
    ['Error: tag: expected a list of drawings', []],
    ['Error: tag: expected a list of drawings', { length:1 }],
    ['Error: tag: missing or duplicate drawing name undefined', [null]],
    ['Error: tag: missing or duplicate drawing name  ', [{ ...a, name:' ' }, b]],
    ['Error: tag: missing or duplicate drawing name 7', [{ ...a, name:7 }, b]],
    ['Error: tag: missing or duplicate drawing name a', [a, { ...b, name:'a' }]],
    ['Error: tag: move box into one of the drawings', [a, b], { box:[32, 32] }],
    ['Error: tag: move step into one of the drawings', [a, b], { step:1 }],
    ['Error: tag: move paths into one of the drawings', [a, b], { paths:a.paths }],
    ['Error: tag: move dots into one of the drawings', [a, b], { dots:[[16, 18, 2]] }],
    ['Error: tag: move guides into one of the drawings', [a, b], { guides:{} }],
    ...[{ from:0, below:20 }, { below:'20' }, { from:20, below:20 }, { from:21, below:20 }, { sizes:16 }, { sizes:[] }, { sizes:[16, 0] },
      { sizes:[16], from:16 }, { sizes:[16], below:20 }].map(limits => [limit, [mark('a', 1, limits)], { fallback:'a' }])
  ]
  const good = render(fixture(t, [entry([a, b])]))
  assert.equal(good.status, 0, good.stderr)
  for (const [message, drawings, more] of cases) {
    const out = render(fixture(t, [entry(drawings, more)])), label = String(message) + JSON.stringify(drawings)
    assert.notEqual(out.status, 0, label)
    assert.equal(out.stdout, '', label)
    const line = out.stderr.match(/^\w*Error: .*/m)[0]
    if (message === limit) assert.match(line, limit, label)
    else assert.equal(line, message)
  }
  // An entry that is not asked for is checked as well.
  assert.match(render(fixture(t, [line('plain', 'M8 8L24 24'), entry([a, { ...b, from:22 }])]), 'plain').stderr, /tag: no drawing between 20 px and 22 px/)
})

test('type captions follow the selected drawing across a boundary and escape its name', t => {
  const icons = [drawings[0], { id:'new', size:16, fallback:'Large', drawings:[
    { name:'<Small>', from:12, below:20, paths:drawings[1].paths },
    { name:'Large', from:20, paths:drawings[0].paths }
  ] }, drawings[2]]
  const file = specimen(t, { icons })
  for (const [size, expected] of [[19, '&lt;Small&gt; (from 12 px, below 20 px)'],
    [20, 'Large (from 20 px)'], [11, 'Large (from 20 px), fallback outside every range']]) {
    const { stdout, status, stderr } = render('--size', String(size), file)
    assert.equal(status, 0, stderr)
    assert.ok(stdout.includes(`trial · new · ${size} CSS px high · ${expected}</p>`))
  }
})

test('each example distinguishes teaching artwork from credited trial drawings', () => {
  for (const { id, note, group } of examples.icons) {
    assert.doesNotMatch(note, /accepted/i)
    const trial = group.match(/^(E71|C36) /)
    assert.ok(note.includes(trial ? 'credited trial, ' + trial[1] : 'drawn for this skill'), id)
  }
})
