import './node-version.mjs';
// Repeat a journey on a running site: node scripts/run-journey.mjs <project with Playwright> <plan.json> [engine]
// plan.json: { "url": "...", "widths": [390, 1280], "steps": [ ...journey steps, without check ] }
// Exits 1 when a run fails and 2 on bad usage. Pages outside the origin of `url` are not opened.
import { createRequire } from 'node:module'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { journey } from './journey.mjs'

const [project, plan, engine = 'chromium'] = process.argv.slice(2)
if (!project || !plan || !['chromium', 'firefox', 'webkit'].includes(engine)) {
  console.error('usage: node scripts/run-journey.mjs <project with Playwright> <plan.json> [chromium|firefox|webkit]')
  process.exit(2)
}
function badPlan(reason) {
  console.error(plan.replace(/[\r\n]+/g, ' ') + ': ' + reason)
  process.exit(2)
}
let text
try { text = readFileSync(plan, 'utf8') } catch (error) {
  if (error.syscall !== 'open' && error.syscall !== 'read') throw error
  badPlan(error.code === 'ENOENT' ? 'file not found' : 'cannot read file')
}
if (!text.trim()) badPlan('empty file')
let data
try { data = JSON.parse(text.replace(/^\uFEFF/, '')) } catch (error) {
  if (!(error instanceof SyntaxError)) throw error
  badPlan('invalid JSON')
}
const { url, widths = [390, 1280], steps } = data ?? {}
if (!url || !steps?.length || !widths?.length) badPlan('the plan needs url, steps and at least one width')
const { origin } = new URL(url)
const browser = await createRequire(resolve(project, 'package.json'))('playwright')[engine].launch()
let failed = 0
try {
  for (const width of widths) for (const mode of ['pointer', 'keyboard']) {
    const context = await browser.newContext({ viewport: { width, height: 900 } })
    await context.route('**/*', route => {
      const request = route.request()
      return request.isNavigationRequest() && new URL(request.url()).origin !== origin ? route.abort() : route.continue()
    })
    const page = await context.newPage()
    try {
      await page.goto(url)
      await journey(page, mode, steps)
      console.log(`PASS ${engine} ${width} ${mode}: ${steps.length} steps`)
    } catch (error) {
      failed++
      console.log(`FAIL ${engine} ${width} ${mode}: ${error.message}`)
    }
    await context.close()
  }
} finally {
  await browser.close()
}
process.exitCode = failed ? 1 : 0
