import './node-version.mjs';
// Real Chromium frames, simulated editor messages. No Figma account or external requests.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { resolve } from 'node:path'

if (!process.argv[2]) throw Error('Pass a trusted Playwright project directory. See references/verification.md.')
const requireFrom = createRequire(resolve(process.argv[2], 'package.json'))
const { chromium } = requireFrom('playwright')
const html = readFileSync(new URL('../templates/editable-label/ui.html', import.meta.url), 'utf8')
const browser = await chromium.launch({ channel: 'chromium' })
try {
  console.log('Simulated host in Chromium', browser.version())
  const context = await browser.newContext({ serviceWorkers: 'block' })
  // Only the synthetic shell may load. No request is forwarded to the real editor.
  const shell = 'https://www.figma.com/fixture'
  const unexpected = []
  await context.route('**/*', route => {
    if (route.request().url() === shell)
      return route.fulfill({ contentType: 'text/html', body: '<iframe></iframe><iframe id="peer"></iframe>' })
    unexpected.push(route.request().resourceType())
    return route.abort()
  })
  for (const nested of [false, true]) {
    const page = await context.newPage()
    const errors = []
    page.on('pageerror', e => errors.push(e.message))
    page.setDefaultTimeout(5000)
    await page.clock.install()
    await page.goto(shell)
    await page.evaluate(({ nested, html }) => {
      const outer = document.querySelector('iframe')
      // Reserve the entire viewport before mounting the sandbox. Default 300 × 150
      // frames scroll during focus and can move the pointer target in the nested case.
      outer.width = nested ? '380' : '320'
      outer.height = nested ? '250' : '196'
      const target = nested ? outer.contentDocument.body.appendChild(document.createElement('iframe')) : outer
      target.width = '320'
      target.height = '196'
      window.target = target
      target.ownerDocument.defaultView.addEventListener('message', event => {
        if (event.source === target.contentWindow) window.sent = event.data.pluginMessage
      })
      target.setAttribute('sandbox', 'allow-scripts')
      target.srcdoc = html
    }, { nested, html })
    const outer = page.frameLocator('iframe').first()
    const frame = nested ? outer.frameLocator('iframe') : outer
    const button = frame.getByRole('button')
    const input = frame.getByLabel('Label text')
    await button.evaluate(el => new Promise(resolve => {
      if (typeof el.onclick !== 'function') throw Error('Starter did not bind its click handler')
      requestAnimationFrame(() => requestAnimationFrame(() => resolve(true)))
    }))
    await input.fill('   ')
    await button.click()
    await frame.getByText('Enter a label.', { exact: true }).waitFor()
    await input.fill('Draft')
    await input.press('Enter')
    await page.waitForFunction(() => window.sent)
    assert.deepEqual(await page.evaluate(() => window.sent), { type: 'create', id: 1, value: 'Draft' })
    // Reject an actual sibling window on the same origin, then malformed and stale replies.
    await page.frames().find(f => f.name() === 'peer').evaluate(() => {
      window.top.target.contentWindow.postMessage({ pluginMessage: { type: 'result', id: 1, ok: true } }, '*')
    })
    const reply = data => page.evaluate(pluginMessage => {
      window.target.contentWindow.postMessage({ pluginMessage }, '*')
    }, data)
    await reply({ type: 'result', id: 1, ok: false })
    await reply({ type: 'result', id: 2, ok: true })
    await button.evaluate(el => window.dispatchEvent(new MessageEvent('message', {
      origin: 'https://www.figma.com.example.org', source: window.top,
      data: { pluginMessage: { type: 'result', id: 1, ok: true } },
    })))
    await reply({ type: 'result', id: 1, ok: false, reason: 'create' })
    await frame.getByText('Couldn’t create', { exact: false }).waitFor()
    assert.equal(await input.inputValue(), 'Draft')
    await button.click()
    await page.waitForFunction(() => window.sent.id === 2)
    await reply({ type: 'result', id: 1, ok: false, reason: 'input' })
    await page.clock.fastForward(11000)
    await frame.getByText('No reply yet.', { exact: false }).waitFor()
    assert.ok(await button.isDisabled())
    assert.equal(await input.inputValue(), 'Draft')
    await reply({ type: 'result', id: 2, ok: true })
    await frame.getByText('Created. Edit the text on the canvas.').waitFor()
    assert.ok(await button.isEnabled())
    assert.deepEqual(errors, [])
    await page.close()
    console.log('pass:', nested ? 'nested sandbox' : 'direct child')
  }
  assert.deepEqual(unexpected, [])
} finally {
  await browser.close()
}
console.log('result: pass (synthetic bridge only, native Figma unverified)')
