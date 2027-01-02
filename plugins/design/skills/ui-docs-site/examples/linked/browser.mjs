import { launch } from '../../scripts/lib/browser.mjs'
import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'

function audit() {
  const root = getComputedStyle(document.documentElement)
  const color = key => root.getPropertyValue('--' + key).trim()
  function luminance(key) {
    const rgb = color(key).slice(1).match(/../g).map(h => parseInt(h, 16) / 255)
      .map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
    return .2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2]
  }
  const contrast = ['ink', 'muted', 'accent'].flatMap(fg => ['paper', 'soft', 'wash'].map(bg => {
    const a = luminance(fg), b = luminance(bg)
    return (Math.max(a, b) + .05) / (Math.min(a, b) + .05)
  }))
  const overflow = [...document.querySelectorAll('body,figure,button,.lab,.patterns,.field,pre,.stage')]
    .filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.outerHTML.slice(0, 90))
  const wrong = [...document.querySelectorAll('figure')].filter(fig => {
    const button = fig.querySelector('button'), css = getComputedStyle(button)
    const numbers = fig.querySelector('.metric').textContent.match(/[\d.]+/g).map(Number)
    return [button.getBoundingClientRect().height, css.paddingInlineStart, css.columnGap, css.paddingInlineEnd]
      .some((value, i) => Math.abs(parseFloat(value) - numbers[i]) > .02)
  })
  return { overflow, wrong: wrong.length, minimum: Math.min(...contrast), paper: color('paper') }
}

function sample() {
  const box = selector => document.querySelector(selector).getBoundingClientRect()
  const add = box('#add'), plus = box('#add svg'), label = box('#add span')
  return [add.height, plus.left - add.left - 1, label.left - plus.right, add.right - label.right - 1,
    box('#toolbar button:last-child').left - add.right, plus.width, label.height]
}
const browser = await launch()
try {
  for (const colorScheme of ['light', 'dark']) for (const width of [320, 960]) {
    const page = await browser.newPage({ colorScheme, viewport: { width, height: 740 } })
    const errors = []
    page.on('pageerror', error => errors.push(error.message))
    await page.addInitScript(() => {
      Object.defineProperty(navigator, 'clipboard', { value: { writeText: text => { window.copied = text } } })
      window.print = () => { window.printed = true }
    })
    await page.goto(new URL('index.html', import.meta.url).href)
    const choose = (name, n) => page.locator('[name=' + name + ']').selectOption(String(n))
    const check = async () => {
      const result = await page.evaluate(audit)
      assert.deepEqual(result.overflow, [])
      assert.equal(result.wrong, 0)
      assert.ok(result.minimum >= 4.5, JSON.stringify(result))
      assert.equal(result.paper, colorScheme === 'light' ? '#ffffff' : '#17191f')
    }
    const measure = async (...numbers) => {
      const got = await page.evaluate(sample)
      numbers.forEach((n, i) => assert.ok(Math.abs(got[i] - n) < .02, got + ' expected ' + numbers))
    }
    assert.equal(await page.locator('figure').getByRole('button', { name: 'Add', exact: true }).count(), 18)
    assert.equal(await page.getByRole('button', { name: 'Add item' }).count(), 1)
    for (const href of await page.evaluate(() => [...document.links].map(a => a.href))) {
      const url = new URL(href)
      assert.ok(existsSync(url))
      if (url.hash) assert.equal(await page.locator(url.hash).count(), 1)
    }
    await check()
    await measure(32, 8, 8, 8, 8, 20, 20)
    await page.locator('#print').focus()
    await page.keyboard.press('Enter')
    assert.ok(await page.evaluate(() => window.printed))
    await page.keyboard.press('Tab')
    assert.ok(await page.evaluate(() => document.activeElement.name === 'size' && getComputedStyle(document.activeElement).outlineWidth === '3px'))
    // Arrow keys can open the native menu on macOS. Type ahead to the next size starting with 1.
    await page.keyboard.press('1')
    await measure(28, 7, 7, 7, 7, 17.5, 17.5)
    await choose('steps', 7)
    await choose('padding', 1)
    await choose('gap', 1)
    await measure(24.5, 3.0625, 3.0625, 3.0625, 7)
    const checkChart = async (padding, gap) => {
      const chart = await page.locator('#diagram text').evaluateAll(nodes =>
        nodes.slice(2).map(node => ({ text: node.textContent, box: node.getBoundingClientRect() })))
      assert.deepEqual(chart.map(node => node.text), ['Start', padding, 'Gap', gap, 'End', padding])
      for (let i = 2; i < chart.length; i++) assert.ok(chart[i].box.left > chart[i - 2].box.right)
    }
    await checkChart('3.0625px', '3.0625px')
    await choose('steps', 10)
    await choose('gap', 3)
    await checkChart('4.375px', '13.125px')
    await choose('padding', 2)
    await choose('gap', 2)
    await choose('size', 16)
    await choose('steps', 10)
    await measure(40, 10, 10, 10, 8)
    await choose('gap', 3)
    await choose('padding', 1)
    await choose('outside', 3)
    await measure(40, 5, 15, 5, 12)
    await choose('density', 1.25)
    await measure(40, 5, 15, 5, 15)
    await choose('local', 1)
    const local = () => page.locator('#localExample').evaluate(e => getComputedStyle(e).gap)
    assert.equal(await local(), '5px')
    await measure(40, 5, 15, 5, 15)
    await page.click('#restore')
    assert.equal(await local(), '15px')
    await page.click('[type=reset]')
    await page.waitForFunction(() => document.querySelector('#add').offsetHeight === 32)
    await choose('adaptive', 1)
    await choose('radius', 0)
    await measure(32, 8, 8, 32 / 3, 8)
    await choose('radius', 4)
    await measure(32, 8, 8, 16, 8)
    await page.check('[name=hide]')
    await page.check('[name=rtl]')
    assert.deepEqual(await page.evaluate(() => {
      const field = document.querySelector('#field')
      const [svg, prefix, main] = [...field.children].map(e => e.getBoundingClientRect())
      const square = document.querySelector('.square')
      return [svg.width, field.getBoundingClientRect().right - prefix.right - 1, prefix.left - main.right,
        square.offsetWidth, square.firstElementChild.getBoundingClientRect().left - square.getBoundingClientRect().left]
    }), [0, 16, 8, 32, 6])
    await page.clock.install()
    await page.click('#share')
    await page.clock.fastForward(250)
    await page.click('#share')
    assert.equal(await page.textContent('#share'), 'Copied')
    await page.clock.fastForward(2000)
    assert.equal(await page.textContent('#share'), 'Copy link')
    await page.goto(await page.evaluate(() => window.copied))
    await measure(32, 8, 8, 16, 8)
    assert.ok(await page.isChecked('[name=hide]'))
    await choose('steps', 12)
    for (const name of ['padding', 'gap', 'outside']) await choose(name, 3)
    await choose('density', 1.25)
    await page.click('summary')
    for (const id of ['affine', 'nowind']) {
      await page.click('[data-copy=' + id + ']')
      const snippet = await page.evaluate(() => window.copied)
      assert.equal(snippet, await page.textContent('#' + id))
      assert.ok(snippet.includes(id === 'affine' ? 'data-profile="linked"' : 'data-spacing="linked"'))
      assert.match(snippet, /--control-height-steps: 12/)
    }
    await check()
    // Deliberately break a reference pair and a chart color to prove the audit catches both.
    await page.addStyleTag({ content: ':root {--accent:var(--paper)} figure button {gap:100px!important}' })
    const broken = await page.evaluate(audit)
    assert.ok(broken.wrong === 18 && broken.minimum < 4.5, JSON.stringify(broken))
    assert.deepEqual(errors, [])
    await page.close()
  }
  console.log('Linked comparison passed in Chromium ' + browser.version())
} finally { await browser.close() }
