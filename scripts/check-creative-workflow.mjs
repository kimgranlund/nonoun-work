// Append --held after the engine to run just the held-answer cases.
// Cross-skill regression cases. Run from repo root with a local Playwright project, then
// optionally a skills folder and an engine (chromium, firefox or webkit). The batch cases need no browser:
// creative-team/scripts/reconcile.test.mjs.
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { execFile, execFileSync } from 'node:child_process'
import { createServer } from 'node:http'
import { promisify } from 'node:util'
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
const skills = resolve(process.argv[3] || 'plugins/design/skills')
const load = path => import(pathToFileURL(join(skills, path)))
const { anatomy, gutter, journey } = await load('ui-design-system/scripts/journey.mjs')
if (!process.argv[2]) throw Error('Supply a local project with Playwright')
const engine = process.argv[4] || 'chromium'
const { [engine]: browserType } = createRequire(resolve(process.argv[2], 'package.json'))('playwright')
const browser = await browserType.launch()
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
workflow: try {
  let html = build(fixture)
  const open = async (width, colorScheme) => {
    const page = await browser.newPage({ viewport: { width, height: 800 }, colorScheme })
    page.setDefaultTimeout(3000)
    await page.route('**/*', route => route.fulfill({ contentType: 'text/html', body: html }))
    await page.goto(origin)
    return page
  }
  const json = async p => JSON.parse(await p.locator('.fb-json textarea').inputValue())
  // Replay a real draft against the new page, then break one behavior per copy.
  const original = html
  const saved = await open(390, 'light')
  const rawNote = `It's "quoted" and “still here”
<b>not markup</b>`
  for (const [id, order] of [['c1', '1'], ['c2', '2']]) {
    const section = saved.locator(`[data-variant=${id}]`)
    await section.getByLabel('Design order').fill(order)
    await section.getByLabel('Design part and behavior').fill('keep ' + id)
  }
  await saved.locator('#fb-c1-note').fill(rawNote)
  await saved.locator('#fb-b1-note').fill('Remember the poster')
  const readDraft = () => saved.evaluate(() => localStorage.getItem('explore-variants:pair:1'))
  const withoutNext = await readDraft()
  await saved.locator('label:has(#fb-next-build)').click()
  const withNext = await readDraft()
  await saved.close()
  const edited = build(fixture.replace('Button','Revised button').replace(/<section data-variant="b1">.*<\/section>\n/,''))
  const replay = async (source, state) => {
    html = source
    const page = await open(390, 'light')
    try {
      await page.evaluate(value => localStorage.setItem('explore-variants:pair:1', value), state)
      await page.reload()
      const jump = page.locator('.fb-sum button')
      const removed = page.locator('.fb-removed')
      const heldNote = page.locator('[data-variant=c1] .fb-held-note')
      const result = {
        removed: await removed.count() === 1 && /Poster.*Remember the poster/s.test(await removed.textContent()),
        literal: await heldNote.count() === 1 && await heldNote.textContent() === rawNote &&
          await heldNote.locator('*').count() === 0 && await heldNote.evaluate(n => getComputedStyle(n).whiteSpace === 'pre-wrap'),
        jump: false
      }
      assert.ok(await page.locator('.fb-copy').isDisabled())
      const apply = page.locator('[data-variant=c1] .fb-held-apply')
      if (await jump.count() && /Revised button.*Design.*1/.test(await jump.textContent())) {
        await jump.press('Enter')
        result.jump = await apply.evaluate(n => n === document.activeElement)
      }
      await apply.click()
      const payload = await json(page)
      assert.equal(payload.variants.some(v => v.id === 'b1'), false)
      assert.equal(payload.variants.find(v => v.id === 'c1').note, rawNote)
      return result
    } finally { await page.close() }
  }
  const good = { removed:true, literal:true, jump:true }
  for (const state of [withoutNext, withNext]) assert.deepEqual(await replay(edited, state), good)
  for (const [key, from, to] of [
    ['jump', "held.querySelector('.fb-held-apply').focus()", 'void 0'],
    ['removed', 'if (id in revOf) continue;', 'if (id in revOf || !state.heldNext) continue;'],
    ['literal', 'note.textContent = answer.note;', 'note.textContent = JSON.stringify(answer.note);']
  ]) {
    const broken = edited.replace(from, to)
    assert.notEqual(broken, edited, key)
    assert.deepEqual(await replay(broken, withoutNext), { ...good, [key]:false })
  }
  html = original
  console.log('PASS held order, removed option and literal notes, three broken copies caught')
  if (process.argv[5] === '--held') break workflow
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
  // Answers held after an edit: one variant holds its own, shared code or an ambiguous page holds every implicit one.
  const heldAfter = async source => {
    html = build(source)
    const revised = await open(390, 'dark')
    await revised.evaluate(state => localStorage.setItem('explore-variants:pair:1',state),
      await p.evaluate(() => localStorage.getItem('explore-variants:pair:1')))
    await revised.reload()
    const ids = await revised.locator('section:has(.fb-held)').evaluateAll(all => all.map(s => s.dataset.variant))
    await revised.close()
    return ids.join()
  }
  const add = (text, extra) => text.replace('</main>', extra+'</main>')
  for (const [name, source, held] of [
    ['one variant', fixture.replace('Poster','Ticket'), 'b1'],
    ['a nested section', fixture.replace('<h2>Button</h2>','<h2>Button</h2><section>More</section>'), 'c1'],
    ['a script inside a variant', fixture.replace('<h2>Button</h2>','<h2>Button</h2><script>"</section>"</script>'), 'b1,c1'],
    ['a style inside another variant', fixture.replace('<h2>Other</h2>','<h2>Other</h2><style>h2{color:red}</style>'), 'b1,c1'],
    ['a heading moved between variants', fixture.replace('<section data-variant="c1"','<h3>Recommended</h3><section data-variant="c1"'), 'b1,c1'],
    ['a frame that quotes a variant', fixture.replace('<h2>Button</h2>',`<h2>Button</h2><iframe srcdoc='<section data-variant="b1">'></iframe>`), 'c1'],
    ['a new variant', add(fixture,'<section data-variant="n"><h2>New</h2></section>'), ''],
    ['shared behavior', fixture.replace('innerWidth','innerHeight'), 'b1,c1'],
    ['a shared style', fixture.replace('<main','<style>h2{color:red}</style><main'), 'b1,c1'],
    ['variants that cannot be told apart', add(fixture,'<section data-variant="n"><h2>New</h2><section data-variant="m"><h2>In</h2></section></section>'), 'b1,c1'],
  ]) assert.equal(await heldAfter(source), held, 'held after editing '+name)
  // The same edit on a page built to hide it: what is saved for b1 and c1 is compared with the page before the edit.
  const revisions = async source => {
    html = build(source)
    const q = await open(390, 'light'), all = (await json(q)).variants
    await q.close()
    return Object.fromEntries(all.map(v => [v.id, v.revision]))
  }
  const changed = async (before, after) => {
    const [a, b] = [await revisions(before), await revisions(after)]
    return Object.keys(a).filter(id => a[id] !== b[id]).join()
  }
  const themed = (dark, light) => fixture.replace(/<section data-variant="b1">[\s\S]*<\/main>/,
    `<div class="dark">${dark}</div><div class="light">${light}</div></main>`)
  const [one, two, three] = ['one','two','three'].map(id => `<section data-variant="${id}"><h2>${id}</h2></section>`)
  assert.equal(await changed(themed(one+two,three), themed(two,one+three)), 'one', 'a variant moved to another wrapper')
  const commented = '<script>// note\ndocument.title="x"</script></main>'
  assert.equal(await changed(fixture.replace('</main>',commented), fixture.replace('</main>',commented.replace('note\n','note '))), 'b1,c1,x', 'code joined to a comment')
  const quoting = fixture.replace('<section data-variant="b1"','<section title="see data-variant=zz here" data-variant="b1"')
  assert.equal(await changed(quoting, quoting.replace('Poster','Ticket')), 'b1', 'an attribute that quotes data-variant')
  // Reported on the pull request: options under different wrappers swap places, and a script in one rewrites another.
  const offered = (x, y) => fixture.replace(/<section data-variant="b1">[\s\S]*<\/main>/, `<div data-aspects="Fast">${x}</div><div data-aspects="Safe">${y}</div></main>`)
  assert.equal(await changed(offered(one,two), offered(two,one)), 'one,two', 'options swapped between wrappers')
  const crossing = word => fixture.replace('<h2>Poster</h2>',`<h2>Poster</h2><script>addEventListener('load',()=>{document.querySelector('[data-variant=c1] h2').textContent='${word}'})</script>`)
  assert.equal(await changed(crossing('Buy'), crossing('Sell')), 'b1,c1,x', 'a script that reaches another variant')
  // An aspect that is gone, under an explicit revision, never leaves as a tick nobody was offered.
  const aspect = list => build(fixture.replace('data-revision="row-1"',`data-revision="row-1" data-aspects="${list}"`))
  html = aspect('Fast,Calm')
  const ticked = await open(390, 'light')
  await ticked.locator('[data-variant=c2] input[value=Fast]').first().check({force:true})
  assert.deepEqual((await json(ticked)).variants[2].works, ['Fast'])
  html = aspect('Safe,Calm')
  await ticked.reload()
  assert.equal((await json(ticked)).variants[2].works?.length || 0, 0)
  assert.match(await ticked.locator('[data-variant=c2] .fb-held').innerText(), /no longer offers.*Fast/)
  await ticked.locator('[data-variant=c2] .fb-held-apply').click()
  assert.deepEqual([(await json(ticked)).variants[2].works, (await json(ticked)).variants[2].note], [[], 'works: Fast'])
  await ticked.close()
  // One variant draws with a symbol another defines, also through a third; a self-closed title must not hide a neighbor.
  const draws = (path, use = '#i') => fixture.replace('<h2>Poster</h2>',`<h2>Poster</h2><svg><symbol id="i"><path d="${path}"/></symbol></svg>`)
    .replace('<h2>Button</h2>',`<h2>Button</h2><svg id="again"><use href="${use}"/></svg>`).replace('<h2>Other</h2>','<h2>Other</h2><svg><use href="#again"/></svg>')
  assert.equal(await changed(draws('M0 0'), draws('M9 9')), 'b1,c1,x', 'a symbol drawn elsewhere')
  assert.equal(await changed(draws('M0 0','#icon'), draws('M9 9','#icon')), 'b1', 'an id that only starts the same')
  const titled = name => fixture.replace('<h2>Poster</h2>','<h2>Poster</h2><svg><title/></svg>').replace('<h2>Button</h2>',`<h2>${name}</h2><svg><title>x</title></svg>`)
  assert.match(await changed(titled('Button'), titled('Link')), /c1/, 'a variant after a self-closed title')
  // The next step was chosen for the page as it was. An answer already held survives a second change.
  html = build(fixture)
  const twice = await open(390, 'light'), note = twice.locator('[data-variant=b1] textarea').first()
  await twice.evaluate(() => { localStorage.clear() })
  await twice.reload()
  await note.fill('First')
  await twice.locator('label:has(#fb-next-build)').click()
  await twice.locator('#fb-overall-note').fill('Ship it as is')
  html = build(fixture.replace('Poster','Second poster'))
  await twice.reload()
  assert.match(await twice.locator('.fb-held-next').innerText(), /Build it.*choose again/)
  const later = JSON.parse(await twice.locator('.fb-json textarea').inputValue())
  assert.deepEqual(later.overall, { next:null, note:'Ship it as is' })
  await note.fill('Second')
  html = build(fixture.replace('Poster','Third poster'))
  await twice.reload()
  assert.match(await twice.locator('[data-variant=b1] .fb-held').innerText(), /changed since[^]*Second[^]*Earlier answer[^]*First/)
  await twice.locator('label:has(#fb-next-more)').click()
  assert.equal(await twice.locator('.fb-held-next').count(), 0)
  await twice.close()
  // The answered variant leaves the page: the next step goes with it, once. It comes back with its answer held.
  html = build(fixture)
  const left = await open(390, 'light'), overall = async () => JSON.parse(await left.locator('.fb-json textarea').inputValue()).overall
  await left.locator('label:has(#fb-b1-verdict-pursue)').click()
  await left.locator('label:has(#fb-next-build)').click()
  await left.locator('#fb-overall-note').fill('Ship it')
  html = build(fixture.replace(/<section data-variant="x">.*<\/section>/,''))
  await left.reload()
  assert.equal((await overall()).next, 'build', 'a variant without an answer leaves')
  html = build(fixture.replace(/<section data-variant="b1">.*<\/section>\n/,''))
  await left.reload()
  assert.deepEqual(await overall(), { next:null, note:'Ship it' })
  assert.match(await left.locator('.fb-held-next').innerText(), /left the page.*Build it.*choose again/)
  await left.locator('label:has(#fb-next-more)').click()
  await left.reload()
  assert.equal((await overall()).next, 'more', 'the new choice stays')
  assert.equal(await left.locator('.fb-held-next').count(), 0)
  html = build(fixture)
  await left.reload()
  assert.match(await left.locator('[data-variant=b1] .fb-held').innerText(), /back as it was.*Pursue/)
  await left.close()
  // An answer is held, the reader answers again, and then the variant leaves: both answers come back.
  html = build(fixture)
  const again = await open(390, 'light'), words = again.locator('[data-variant=b1] textarea').first()
  await words.fill('First')
  html = build(fixture.replace('Poster','Second poster'))
  await again.reload()
  await words.fill('Second')
  html = build(fixture.replace(/<section data-variant="b1">.*<\/section>\n/,''))
  await again.reload()
  await again.locator('#fb-overall-note').fill('Saved while it is away')
  html = build(fixture)
  await again.reload()
  assert.match(await again.locator('[data-variant=b1] .fb-held').innerText(), /Second[^]*Earlier answer[^]*First/)
  await again.close()
  // An inlined page whose line endings became CRLF keeps one stamp, so the next edit still holds the answer.
  html = build(fixture)
  const crlf = await open(390, 'light')
  await crlf.locator('label:has(#fb-b1-verdict-pursue)').click()
  html = build(html.replace(/\n/g,'\r\n').replace('Poster','Second poster'))
  assert.equal(html.match(/\/\*@board-source:/g).length, 1, 'one stamp after CRLF')
  await crlf.reload()
  assert.match(await crlf.locator('[data-variant=b1] .fb-held').innerText(), /changed since[^]*Pursue/)
  assert.equal((await json(crlf)).variants[0].verdict, null)
  await crlf.close()
  // A place that is gone, on a variant with an explicit revision: held, readable, kept as a note, and never a dead end.
  html = build(fixture.replace('Brand,Design','Brand'))
  const fewer = await open(390, 'light')
  await fewer.evaluate(state => localStorage.setItem('explore-variants:pair:1',state),
    await p.evaluate(() => localStorage.getItem('explore-variants:pair:1')))
  await fewer.reload()
  assert.match(await fewer.locator('[data-variant=c2] .fb-held').innerText(), /no longer offers.*Stack gutter/)
  assert.ok(await fewer.locator('.fb-copy').isEnabled())
  await fewer.locator('[data-variant=c2] .fb-held-apply').click()
  const kept = (await json(fewer)).variants[2]
  assert.equal(kept.placements, undefined)
  assert.equal(kept.note, 'Keep c2\nDesign 2: Stack gutter')
  await fewer.close()
  // A verdict that is gone, under an explicit revision, and an answer saved under the old whole-page fingerprint.
  const draft = await open(390, 'light')
  await draft.evaluate(() => localStorage.setItem('explore-variants:pair:1', JSON.stringify({ exploration:'pair', round:1, overall:{}, held:{}, variants:{
    c2:{ verdict:'retired', revision:'row-1' }, b1:{ verdict:'pursue', note:'Old', revision:'17p26to-b1' } } })))
  await draft.reload()
  assert.deepEqual((await json(draft)).variants.map(v => v.verdict || null), [null,null,null,null])
  assert.match(await draft.locator('[data-variant=b1] .fb-held').innerText(), /changed since[^]*\nOld/)
  assert.match(await draft.locator('[data-variant=c2] .fb-held').innerText(), /no longer offers.*retired/)
  await draft.locator('[data-variant=c2] .fb-held-apply').click()
  const late = (await json(draft)).variants[2]
  assert.deepEqual([late.verdict || null, late.note], [null,'verdict retired'])
  await draft.close()
  // The last of the page's own verdicts rejects, whatever its name.
  html = build(fixture.replace('data-explore ','data-explore data-verdicts="keep:Keep,revert:Go back" '))
  const named = await open(390, 'light')
  await named.locator('[data-variant=b1]').getByLabel('Brand order',{exact:true}).fill('1')
  await named.locator('[data-variant=b1]').getByLabel('Brand part and behavior',{exact:true}).fill('Poster')
  await named.locator('#fb-b1-verdict-keep').check({force:true})
  assert.ok(await named.locator('.fb-copy').isEnabled())
  await named.locator('#fb-b1-verdict-revert').check({force:true})
  assert.ok(await named.locator('.fb-copy').isDisabled())
  await named.close()
  for (const source of [fixture.replace('innerWidth','innerHeight')]) {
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
  await assert.rejects(journey(p, 'pointer', [{ renderd: [color] }]), /Unknown step key renderd/)
  // One matching frame in between is not a settled result.
  await p.locator(color.selector).evaluate(el => {
    let on = false
    const flip = () => { on = !on; el.style.backgroundColor = on ? '#4765ee' : 'green'; if (!el.dataset.stop) requestAnimationFrame(flip) }
    flip()
  })
  await assert.rejects(journey(p, 'pointer', [{ rendered: [color], timeout:450 }]), /for two frames/)
  await p.locator(color.selector).evaluate(el => { el.dataset.stop = 1; el.setAttribute('aria-pressed','false'); setTimeout(() => el.setAttribute('aria-pressed','true'), 120) })
  await journey(p, 'pointer', [{ pressed: [color.selector] }])
  await p.locator(color.selector).evaluate(el => el.setAttribute('aria-pressed','false'))
  await assert.rejects(journey(p, 'pointer', [{ pressed: [color.selector], timeout:200 }]), /expected aria-pressed true/)
  console.log('PASS delayed theme and persistent mismatch')
  // Unrelated project. Losing the edition on the return link must fail even though navigation worked.
  for (const width of [390,1220]) for (const mode of ['pointer','keyboard']) {
    const pg = await open(width, 'light')
    const keep = { edition: 'ink', day: 'fri' }
    for (const broken of [true,false]) {
      html = `<style>main{display:grid;gap:16px;grid-template-columns:1fr auto} @media(max-width:500px){main{grid-template-columns:1fr}}
        button{display:flex;align-items:center;padding:10px;gap:8px;margin:4px;border-radius:6px;font-size:15px;background:#4765ee} [hidden]{display:none}</style>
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
      assert.deepEqual([a.margin,a.radius,a.align,a.size,a.fill],[4,'6px','center','15px','rgb(71, 101, 238)'])
      // Space the icon leaves behind is reported, also in a centered control.
      for (const justify of ['flex-start','center']) {
        await button.evaluate((el, justify) => { el.style.cssText = 'gap:0;width:300px;justify-content:'+justify; el.querySelector('span').style.marginLeft = '8px' }, justify)
        // centering lands on a 64th of a pixel in WebKit
        assert.ok(Math.abs((await anatomy(button,'i')).gap-8)<0.05,'leftover space, '+justify)
        await button.locator('span').evaluate(el => { el.style.marginLeft = '' })
        assert.equal((await anatomy(button,'i')).gap,0,'closed up, '+justify)
      }
      // Room after the label, a badge after it, the end of a row and right-to-left: 8 px left, then none.
      for (const [style, badge, dir] of [['width:106px','','ltr'],['width:300px;justify-content:center','<b>12</b>','ltr'],
        ['width:300px;justify-content:flex-end','','ltr'],['width:300px','','rtl']]) for (const space of [8,0]) {
        await button.evaluate((el, [style, badge, dir, space]) => {
          el.querySelector('b')?.remove(); el.dir = dir; el.style.cssText = 'gap:0;' + style
          el.insertAdjacentHTML('beforeend', badge); el.querySelector('span').style.marginInlineStart = space + 'px'
        }, [style, badge, dir, space])
        assert.ok(Math.abs((await anatomy(button,'i')).gap - space) < 0.05, `${space} px left: ${style} ${badge} ${dir}`)
      }
      await button.evaluate(el => { el.querySelector('b')?.remove(); el.dir = ''; el.style.cssText = ''; el.querySelector('span').style.cssText = '' })
      await button.locator('i').evaluate(el => { el.hidden = false })
      assert.equal((await anatomy(button,'i')).gap,a.gap)
      await assert.rejects(anatomy(button,'i','i'), /holds the icon/)
      assert.deepEqual(await gutter(pg.locator('main')),{axis:width<500?'block':'inline',gap:16})
      await pg.locator('main').evaluate(el => { el.style.gap = '5px' })
      assert.equal((await gutter(pg.locator('main'))).gap,5,'a collapsed gutter is reported')
      const run = () => journey(pg,mode,[{action:'a',path:'/return',hash:'#desk',query:keep,timeout:600}])
      if (broken) {
        await assert.rejects(run,/Timeout/)
        assert.equal(new URL(pg.url()).pathname,'/return')
        assert.equal(new URL(pg.url()).searchParams.has('edition'),false)
      } else await run()
    }
    await pg.close()
  }
  console.log('PASS anatomy and broken/repaired returns in '+engine+', narrow and wide, pointer and keyboard')
  // Two guides for one invented product. The edition is in the URL and themes the button and the poster; the sample's
  // label is local; the site's own bar never changes. What a customer sets is exactly the five values in `editions`. `fault` breaks one thing, and that check must fail.
  const editions = {
    ink: { fill:'rgb(20, 40, 80)', hover:'rgb(30, 60, 120)', radius:'2px', face:'Georgia, serif', art:'rgb(200, 210, 230)' },
    coral: { fill:'rgb(200, 60, 40)', hover:'rgb(220, 80, 60)', radius:'14px', face:'Verdana, sans-serif', art:'rgb(255, 220, 200)' }
  }
  const part = `button.part{display:inline-flex;align-items:center;gap:8px;margin:4px;padding:10px 16px;border:0;font-size:15px;color:#fff;
    background:var(--fill);border-radius:var(--radius);font-family:var(--face)}
    .part:hover{background:var(--hover)} .part:focus-visible{outline:3px solid rgb(255, 160, 0)}
    .part[aria-pressed=true]{background:rgb(0, 90, 60)} .part:disabled{background:rgb(120, 120, 120)}`
  const sample = '<p><button class="part" id="sample"><i>+</i><span>Reserve</span></button></p>'
  const guide = fault => `<!doctype html><meta charset="utf-8"><style>${part}
    #row{display:flex;gap:16px} #row>*{margin:0} #bar{background:rgb(245, 245, 245)} #poster{background:var(--art);font-family:var(--face)}
    ${fault === 'bar' ? '#bar{background:var(--art)}' : ''} ${fault === 'hover' ? '.part:hover{padding:10px 20px}' : ''}</style>
    <nav id="bar">Library</nav>
    <button data-choice="ink">Ink</button><button data-choice="coral">Coral</button><button id="reset">Reset</button>
    <button id="rename">Longer label</button><div id="row">${sample}<div id="poster">Open late</div></div><pre id="code"></pre>
    <a id="other">Other guide</a> <a id="download" download="theme.css">Download</a>
    <script>
      const editions = ${JSON.stringify(editions)}, fault = ${JSON.stringify(fault || '')}
      const $ = q => document.querySelector(q), label = $('#sample span'), parts = location.pathname === '/parts'
      const params = () => new URLSearchParams(location.search)
      const css = name => ':root{' + Object.entries(editions[name])
        .filter(([key]) => !(name === 'coral' && fault === 'download ' + key)).map(([k, v]) => '--' + k + ':' + v).join(';') + '}'
      function show(paint = true) {
        const name = params().get('edition') || 'ink', q = params()
        if (paint) for (const [k, v] of Object.entries(editions[name])) document.documentElement.style.setProperty('--' + k, v)
        for (const b of document.querySelectorAll('[data-choice]')) b.setAttribute('aria-pressed', b.dataset.choice === name)
        if (fault === 'link' && parts) q.delete('edition')
        $('#other').href = (parts ? '/brand?' : fault === 'path' ? '/part?' : '/parts?') + q + (parts ? '#idea' : fault === 'hash' ? '#top' : '#row')
        $('#download').href = 'data:text/css,' + encodeURIComponent(css(name))
        $('#code').textContent = css(fault === 'code' ? 'ink' : name)
      }
      const go = (name, paint) => {
        const q = params()
        name ? q.set('edition', name) : q.delete('edition')
        history.replaceState(null, '', location.pathname + '?' + q + location.hash)
        show(paint)
      }
      for (const b of document.querySelectorAll('[data-choice]')) b.onclick = e => { if (fault !== 'mouse' || e.detail) go(b.dataset.choice) }
      $('#reset').onclick = () => { label.textContent = 'Reserve'; go(fault === 'left' ? 'ink' : null, fault !== 'reset') }
      $('#rename').onclick = () => { label.textContent = 'Reserve for a full weekend'; if (fault === 'local') sessionStorage.label = label.textContent }
      if (fault === 'local' && sessionStorage.label) label.textContent = sessionStorage.label
      show(!(fault === 'reload' && performance.getEntriesByType('navigation')[0].type === 'reload'))
    </script>`
  const start = async (fault, width) => {
    html = guide(fault)
    const pg = await open(width, 'light')
    await pg.goto(origin+'/brand?day=fri')
    return pg
  }
  const looks = name => [['#sample','background-color','fill'],['#sample','border-top-left-radius','radius'],
    ['#poster','background-color','art'],['#poster','font-family','face']]
    .map(([selector, property, key]) => ({ selector, property, value: editions[name][key] }))
  const says = text => async pg => {
    assert.equal(await pg.locator('#sample span').innerText(), text, 'local label')
    assert.equal(await pg.locator('[data-choice][aria-pressed=true]').count(), 1, 'one edition pressed')
    assert.equal(await pg.locator('#bar').evaluate(el => getComputedStyle(el).backgroundColor), 'rgb(245, 245, 245)', 'fixed bar')
  }
  const tour = (pg, mode) => {
    const at = (name, query, label = 'Reserve') => ({ query: { day:'fri', edition: query }, pressed: [`[data-choice=${name}]`],
      rendered: looks(name), check: says(label), timeout: 800 })
    return journey(pg, mode, [
      { ...at('ink', null), path:'/brand' },
      { ...at('coral','coral'), action:'[data-choice=coral]' },
      { ...at('coral','coral','Reserve for a full weekend'), action:'#rename' },
      { ...at('coral','coral'), action:'#other', path:'/parts', hash:'#row' },
      { ...at('coral','coral'), action:'#other', path:'/brand', hash:'#idea' },
      { ...at('coral','coral'), action:'reload', path:'/brand', hash:'#idea' },
      { ...at('ink', null), action:'#reset', path:'/brand', hash:'#idea' }
    ])
  }
  // Every state may change the paint and must keep the measurements.
  const states = async pg => {
    const button = pg.locator('#sample'), { fill, ...still } = await anatomy(button,'i')
    assert.equal(fill, editions.ink.fill)
    assert.equal(still.face, editions.ink.face)
    assert.ok(Math.abs(still.icon - await button.locator('i').evaluate(el => el.getBoundingClientRect().width)) < 0.01)
    const same = async (name, expected) => {
      const { fill, ...now } = await anatomy(button,'i')
      assert.deepEqual(now, still, name + ' keeps its measurements')
      assert.equal(fill, expected, name + ' fill')
    }
    await button.hover()
    await same('hover', editions.ink.hover)
    await pg.mouse.move(0, 0)
    await pg.keyboard.press('Shift')
    await button.focus()
    assert.equal(await button.evaluate(el => getComputedStyle(el).outlineWidth), '3px', 'focus is visible')
    await same('focus', editions.ink.fill)
    await button.evaluate(el => { el.setAttribute('aria-pressed','true') })
    await same('pressed', 'rgb(0, 90, 60)')
    await button.evaluate(el => { el.removeAttribute('aria-pressed'); el.disabled = true })
    await same('disabled', 'rgb(120, 120, 120)')
  }
  // The downloaded file, in a page that has only the component's own styles, gives the control the preview shows.
  const downloads = async pg => {
    for (const name of ['ink','coral']) {
      await pg.locator(`[data-choice=${name}]`).click()
      const [file] = await Promise.all([pg.waitForEvent('download'), pg.locator('#download').click()])
      const theme = readFileSync(await file.path(),'utf8'), clean = await browser.newPage()
      await clean.setContent(`<style>${part}</style><style>#poster{background:var(--art);font-family:var(--face)} ${theme}</style>${sample}<div id="poster">Open late</div>`)
      const painted = () => clean.evaluate(() => { const s = getComputedStyle(document.querySelector('#poster')); return [s.backgroundColor, s.fontFamily] })
      const poster = await painted()
      const got = await anatomy(clean.locator('#sample'),'i')
      await clean.locator('#sample').hover()
      const over = (await anatomy(clean.locator('#sample'),'i')).fill
      await clean.close()
      assert.equal(got.fill, editions[name].fill)
      assert.deepEqual(got, await anatomy(pg.locator('#sample'),'i'), name + ' download matches the preview')
      assert.deepEqual([over, ...poster], [editions[name].hover, editions[name].art, editions[name].face], name + ' download paints everything')
      assert.equal(await pg.locator('#code').innerText(), theme, name + ' displayed code is the download')
    }
  }
  // One token, one component rule and one layout rule: each moves its own consumers and nothing else.
  const scopes = async pg => {
    const measure = async () => ({ ...await anatomy(pg.locator('#sample'),'i'), row: (await gutter(pg.locator('#row'))).gap,
      ...await pg.evaluate(() => { const s = q => getComputedStyle(document.querySelector(q)); return { art: s('#poster').backgroundColor, bar: s('#bar').backgroundColor } }) })
    for (const [css, moved] of [[':root{--fill:rgb(1, 2, 3)!important}','fill'], ['#sample{padding:12px}','padding'], ['#row{gap:24px}','row']]) {
      const before = await measure()
      await pg.addStyleTag({ content: css })
      const after = await measure()
      assert.equal(Object.keys(before).filter(key => before[key] !== after[key]).join(), moved, 'only ' + moved + ' moves')
    }
  }
  for (const width of [390,1220]) for (const mode of ['pointer','keyboard']) {
    const pg = await start(null, width)
    await tour(pg, mode)
    await pg.close()
  }
  for (const [fault, run, message] of [
    ['link', tour, /Timeout/], ['reset', tour, /expected .*last saw/], ['reload', tour, /expected .*last saw/],
    ['local', tour, /local label/], ['bar', tour, /fixed bar/],
    ['hover', states, /hover keeps its measurements/], ['download radius', downloads, /coral download matches the preview/],
    ['download hover', downloads, /coral download paints everything/], ['download art', downloads, /coral download paints everything/],
    ['code', downloads, /coral displayed code/], ['path', tour, /Timeout/], ['hash', tour, /Timeout/], ['left', tour, /Timeout/], ['mouse', tour, /Timeout/]
  ]) {
    const pg = await start(fault, 1220)
    await assert.rejects(run(pg,'keyboard'), message, fault)
    await pg.close()
  }
  for (const run of [states, downloads, scopes]) {
    const pg = await start(null, 1220)
    await run(pg)
    await pg.close()
  }
  // The same tour as a file, against a running server: the command passes, and fails on the broken link.
  const server = createServer((_, response) => response.setHeader('content-type','text/html').end(html))
  await new Promise(ready => server.listen(0,'127.0.0.1',ready))
  try {
    const at = (name, query) => ({ query: { day:'fri', edition: query }, pressed: [`[data-choice=${name}]`], rendered: looks(name), timeout: 1500 })
    const plan = join(tmp,'plan.json')
    writeFileSync(plan, JSON.stringify({ url: `http://127.0.0.1:${server.address().port}/brand?day=fri`, widths: [390], steps: [
      { ...at('coral','coral'), action:'[data-choice=coral]' }, { ...at('coral','coral'), action:'#other', path:'/parts', hash:'#row' },
      { ...at('coral','coral'), action:'#other', path:'/brand', hash:'#idea' }, { ...at('ink', null), action:'#reset' }] }))
    const run = () => promisify(execFile)(process.execPath, [join(skills,'ui-design-system/scripts/run-journey.mjs'), process.argv[2], plan, engine])
    html = guide()
    assert.equal((await run()).stdout.match(/^PASS/gm).length, 2)
    html = guide('link')
    await assert.rejects(run, error => error.code === 1 && /FAIL .*#other.*Timeout/.test(error.stdout))
  } finally { server.close() }
  console.log('PASS two guides: switch, edit, return, reload, reset, states, scopes, downloads and the command; fourteen faults caught')
} finally {
  await browser.close()
  rmSync(tmp,{recursive:true,force:true})
}
