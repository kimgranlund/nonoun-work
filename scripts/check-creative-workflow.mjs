// Cross-skill regression cases. Run from repo root with a local Playwright project.
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
const skills = resolve(process.argv[3] || 'plugins/design/skills')
const load = path => import(pathToFileURL(join(skills, path)))
const { reconcile } = await load('creative-team/scripts/reconcile.mjs')
const { anatomy, gutter, journey } = await load('ui-design-system/scripts/journey.mjs')
const counts = { Docs: 154, Product: 3, Playground: 5, Examples: 3, Guides: 2, Packages: 7 }
const rows = Object.entries(counts).flatMap(([group, count]) =>
  Array.from({ length: count }, (_, i) => ({ group, id: group + i, revision: 'r1' })))
const answers = rows.map(({ id, revision }, i) => ({ id, revision,
  status: i < 106 ? 'draft' : i === 153 ? 'retained' : 'edit',
  reason: i === 153 ? 'Keep the familiar label Video' : 'Static control cannot send mail' }))
const report = reconcile(rows, answers)
assert.deepEqual(report.total, { draft: 106, edit: 67, retained: 1, unresolved: 0, corrected: 0 })
for (const [name, n] of Object.entries(counts)) assert.equal(Object.values(report.groups[name]).reduce((a,b) => a+b), n)
assert.throws(() => reconcile(rows.concat(rows[0]), answers), /duplicate/)
assert.throws(() => reconcile(rows, answers.slice(1)), /Missing/)
assert.throws(() => reconcile(rows, answers.concat(answers[0])), /duplicate/)
const first = change => reconcile(rows, [{ ...answers[0], ...change }, ...answers.slice(1)])
assert.throws(() => first({ revision: 'r0' }), /Stale/)
const correction = { note: 'Preview only', reason: '' }
assert.throws(() => first(correction), /Explain/)
assert.deepEqual(first({ ...correction, status: 'unresolved' }).unresolved, ['Docs0'])
assert.equal(first({ ...correction, status: 'corrected', reason: 'Owner specified preview only' }).total.corrected, 1)
console.log('PASS grouped decisions, exceptions and invalid inventories')
if (!process.argv[2]) throw Error('Supply a local project with Playwright')
const { chromium } = createRequire(resolve(process.argv[2], 'package.json'))('playwright')
const browser = await chromium.launch()
const tmp = mkdtempSync(join(tmpdir(), 'creative-workflow-'))
const file = join(tmp, 'board.html')
const origin = 'https://guide.test'
const fixture = `<!doctype html><meta charset="utf-8"><title>Pair</title><main data-explore data-exploration="pair" data-round="1" data-destinations="Brand,Design">
<section data-variant="b1"><h2>Poster</h2></section>
<section data-variant="c1"><h2>Button</h2></section>
<section data-variant="c2" data-revision="row-1"><h2>Row</h2></section>
<section data-variant="x"><h2>Other</h2></section></main>
<script>document.querySelector('section').dataset.view=innerWidth+':'+matchMedia('(prefers-color-scheme:dark)').matches</script>`
const build = source => {
  writeFileSync(file, source)
  const inline = () => execFileSync(process.execPath, [join(skills,'explore-variants/scripts/inline.mjs'),file])
  inline()
  const result = readFileSync(file,'utf8')
  inline()
  assert.equal(readFileSync(file,'utf8'), result)
  return result
}
try {
  let html = build(fixture)
  const open = async (width, colorScheme) => {
    const page = await browser.newPage({ viewport: { width, height: 800 }, colorScheme })
    page.setDefaultTimeout(3000)
    await page.route('**/*', route => route.fulfill({ contentType: 'text/html', body: html }))
    await page.goto(origin)
    return page
  }
  const json = async p => JSON.parse(await p.locator('.fb-json textarea').inputValue())
  const p = await open(390, 'dark'), other = await open(1220, 'light')
  assert.notEqual(await p.locator('section').first().getAttribute('data-view'),await other.locator('section').first().getAttribute('data-view'))
  const initial = (await json(p)).variants
  assert.deepEqual(initial,(await json(other)).variants)
  assert.equal(initial[2].revision,'row-1')
  const field = (id, name) => p.locator('[data-variant='+id+']').getByLabel(name,{ exact: true })
  for (const [id, dest, n, part] of [['b1','Brand',1,'Change poster'],['c1','Design',1,'Hide icon'],['c2','Design',2,'Stack gutter']]) {
    await field(id, dest+' order').fill(String(n))
    await field(id, dest+' part and behavior').fill(part)
    await p.locator('#fb-'+id+'-note').fill('Keep '+id)
    await p.locator('#fb-'+id+'-verdict-parts').check({force:true})
  }
  await p.locator('#fb-overall-note').fill('Print?')
  assert.match(await p.locator('.fb-handoff').innerText(),/c1 · Hide icon → c2 · Stack gutter/)
  await p.evaluate(() => Object.defineProperty(navigator, 'clipboard', {
    value: { writeText: async value => { window.copied = value } }
  }))
  await p.locator('.fb-copy').click()
  const copied = await p.evaluate(() => JSON.parse(window.copied))
  assert.equal(copied.overall.note,'Print?')
  const chosen = copied.variants
  assert.deepEqual(chosen.map(x=>x.placements?.[0].order),[1,1,2,undefined])
  assert.equal(chosen[3].verdict,null)
  await p.reload()
  assert.deepEqual((await json(p)).variants,chosen)
  for (const bad of ['1','3','-1']) {
    await field('c2','Design order').fill(bad)
    assert.ok(await p.locator('.fb-copy').isDisabled())
    assert.equal(await p.locator('.fb-json textarea').inputValue(),'')
  }
  await field('c2','Design order').fill('2')
  assert.deepEqual((await json(p)).variants, chosen)
  for (const source of [fixture.replace('Poster','Ticket'),fixture.replace('innerWidth','innerHeight')]) {
    html = build(source)
    // The still-valid second item has lost its predecessor. Do not silently renumber it.
    const revised = await open(390, 'dark')
    await revised.evaluate(state => localStorage.setItem('explore-variants:pair:1',state),
      await p.evaluate(() => localStorage.getItem('explore-variants:pair:1')))
    await revised.reload()
    assert.equal(await revised.locator('.fb-held').count(),2)
    assert.ok(await revised.locator('.fb-copy').isDisabled())
    await revised.locator('[data-variant=c1] .fb-held-apply').click()
    const current = (await json(revised)).variants
    assert.notEqual(current[0].revision,initial[0].revision)
    assert.equal(current[0].placements,undefined)
    assert.deepEqual(current[1].placements,chosen[1].placements)
    assert.deepEqual(current[2],chosen[2])
    await revised.close()
  }
  for (const source of [fixture.replace('round="1"', 'round="2"'), fixture.replace('"pair"','"another"')]) {
    html = build(source)
    await p.reload()
    assert.ok((await json(p)).variants.every(v => !v.placements && !v.note))
  }
  html = build(fixture)
  await p.reload()
  assert.deepEqual((await json(p)).variants,chosen)
  await p.locator('.fb-clear').click()
  await p.locator('.fb-clear').click()
  assert.ok((await json(p)).variants.every(v => !v.placements && !v.note))
  assert.equal(await field('c2','Design order').inputValue(),'')
  console.log('PASS ordered feedback, unjudged variant, revisions, changed behavior, rounds and isolation')
  const color = { selector:'section[data-variant=b1]', property:'background-color', value:'rgb(71, 101, 238)' }
  await p.locator(color.selector).evaluate(el => {
    el.style.backgroundColor = 'green'
    setTimeout(() => { el.style.backgroundColor = '#4765ee' }, 180)
  })
  await journey(p, 'pointer', [{ rendered: [color] }])
  await assert.rejects(journey(p, 'pointer', [{ rendered: [{ ...color, value:'rgb(0, 0, 0)' }], timeout:450 }]),
    /background-color expected .*last saw rgb\(71, 101, 238\)/)
  console.log('PASS delayed theme and persistent mismatch')
  // Unrelated project. Losing the edition on the return link must fail even though navigation worked.
  for (const width of [390,1220]) for (const mode of ['pointer','keyboard']) {
    const pg = await open(width, 'light')
    const keep = { edition: 'ink', day: 'fri' }
    for (const broken of [true,false]) {
      html = `<style>main{display:grid;gap:16px;grid-template-columns:1fr auto} @media(max-width:500px){main{grid-template-columns:1fr}}
        button{display:flex;align-items:center;padding:10px;gap:8px} [hidden]{display:none}</style>
        <main><div>Archive</div><div><button><i>+</i><span>Reserve</span></button></div></main>
        <a href="/return?day=fri${broken?'':'&edition=ink'}#desk">Return</a>`
      await pg.goto(origin+'/borrow?day=fri&edition=ink')
      const button = pg.locator('button')
      const a = await anatomy(button,'i')
      assert.equal(a.gap,8)
      await button.locator('i').evaluate(el => { el.hidden = true })
      await button.locator('span').evaluate(el => { el.textContent = 'Reserve for a full weekend' })
      const b = await anatomy(button,'i')
      assert.equal(b.gap,0)
      assert.equal(a.padding,b.padding)
      await button.locator('i').evaluate(el => { el.hidden = false })
      assert.equal((await anatomy(button,'i')).gap,a.gap)
      assert.deepEqual(await gutter(pg.locator('main')),{axis:width<500?'block':'inline',gap:16})
      const run = () => journey(pg,mode,[{action:'a',path:'/return',hash:'#desk',query:keep,timeout:600}])
      if (broken) {
        await assert.rejects(run,/Timeout/)
        assert.equal(new URL(pg.url()).pathname,'/return')
        assert.equal(new URL(pg.url()).searchParams.has('edition'),false)
      } else await run()
    }
    await pg.close()
  }
  console.log('PASS anatomy and broken/repaired returns in Chromium, narrow and wide, pointer and keyboard')
} finally {
  await browser.close()
  rmSync(tmp,{recursive:true,force:true})
}
