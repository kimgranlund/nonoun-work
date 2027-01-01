import './node-version.mjs';
// Exercise the bundled workerless popup through the action. Test-only protocol calls stay outside the build.
import assert from 'node:assert/strict'
import { once } from 'node:events'
import http from 'node:http'
import { setTimeout as delay } from 'node:timers/promises'
import { fileURLToPath } from 'node:url'
import { inspectBuild } from './inspect-build.mjs'
import { loadPlaywright } from './playwright-project.mjs'

const { chromium } = loadPlaywright(process.argv[2])
const dir = fileURLToPath(new URL('../templates/heading-count', import.meta.url))
const build = inspectBuild(dir)
const server = http.createServer((req, res) => {
  res.setHeader('content-type', 'text/html')
  res.end(req.url === '/empty' ? '<p>None</p>' :
    '<h1>A</h1><h2>B</h2><h2>C</h2><iframe srcdoc="<h1>Excluded</h1>"></iframe>')
})

async function waitFor(read, step) {
  const deadline = Date.now() + 6000
  do {
    const value = await read()
    if (value) return value
    await delay(50)
  } while (Date.now() < deadline)
  throw new Error('Timed out waiting for ' + step)
}

// Playwright may omit an action popup from context.pages(). Inspect its exact target via CDP.
async function readPopup(cdp, targetId) {
  const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: false })
  let id = 0
  return waitFor(async () => {
    const message = JSON.stringify({ id: ++id, method: 'Runtime.evaluate',
      params: { expression: "document.querySelector('output')?.textContent", returnByValue: true } })
    const signal = AbortSignal.timeout(3000)
    const reply = once(cdp, 'Target.receivedMessageFromTarget', { signal })
    const [[event]] = await Promise.all([reply, cdp.send('Target.sendMessageToTarget', { sessionId, message })])
    assert.equal(event.sessionId, sessionId)
    const data = JSON.parse(event.message)
    assert.equal(data.id, id)
    const text = data.result.result.value
    return text && text !== 'Counting…' && text
  }, 'the popup result')
}

let context
try {
  server.listen(0, '127.0.0.1')
  await once(server, 'listening')
  const origin = 'http://127.0.0.1:' + server.address().port
  context = await chromium.launchPersistentContext('', {
    channel: 'chromium', headless: true,
    args: ['--enable-unsafe-extension-debugging', '--load-extension=' + dir, '--disable-extensions-except=' + dir],
  })
  const cdp = await context.browser().newBrowserCDPSession()
  const page = context.pages()[0] || await context.newPage()
  const extension = await waitFor(async () =>
    (await cdp.send('Extensions.getExtensions')).extensions.find(e => e.enabled && e.path === dir), 'installed popup')
  console.log('Chromium', context.browser().version(), extension.id, build.version, build.treeSha256)
  const targets = async () => (await cdp.send('Target.getTargets')).targetInfos
  const three = [origin + '/', '3 headings in the main document.']
  for (const [url, expected] of [three, [origin + '/empty', '0 headings in the main document.'],
    ['chrome://extensions/', 'Couldn’t read this page. Open a regular webpage and try again.'], three]) {
    await page.goto(url)
    await page.bringToFront()
    const tabs = await cdp.send('Target.getTargets', { filter: [{ type: 'tab' }] })
    const tab = tabs.targetInfos.find(t => t.url === url)
    assert.ok(tab, 'Missing intended tab ' + url)
    await cdp.send('Extensions.triggerAction', { id: extension.id, targetId: tab.targetId })
    const popup = await waitFor(async () => (await targets()).find(t =>
      t.url === 'chrome-extension://' + extension.id + '/popup.html'), 'the popup target')
    assert.equal(await readPopup(cdp, popup.targetId), expected)
    console.log('ok:', url, expected)
    await cdp.send('Target.closeTarget', { targetId: popup.targetId })
    await waitFor(async () => !(await targets()).some(t => t.targetId === popup.targetId), 'popup teardown')
  }
} finally {
  server.close()
  await context?.close()
}
console.log('result: pass (starter popup, simulated toolbar invocation)')
