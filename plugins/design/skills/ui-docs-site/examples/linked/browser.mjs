import { launch } from '../../scripts/lib/browser.mjs'
import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'

const browser = await launch()
try {
  for (const colorScheme of ['light', 'dark']) for (const width of [320, 960]) {
    const page = await browser.newPage({ colorScheme, viewport: { width, height: 740 } })
    await page.goto(new URL('index.html', import.meta.url).href)
    assert.equal(await page.getByRole('button', { name: 'Add', exact: true }).count(), 18)
    const report = await page.evaluate(() => {
      const overflow = [...document.querySelectorAll('body,figure,button')].some(el => el.scrollWidth > el.clientWidth)
      const missing = [...document.links].filter(a => a.hash && !document.querySelector(a.hash))
      const files = [...document.links].filter(a => !a.hash).map(a => a.href)
      const foreground = getComputedStyle(document.body).color
      const background = getComputedStyle(document.body).backgroundColor
      const wrong = [...document.querySelectorAll('figure')].filter(fig => {
        const button = fig.querySelector('button'), css = getComputedStyle(button)
        const numbers = fig.querySelector('.metric').textContent.match(/[\d.]+/g).map(Number)
        return [button.getBoundingClientRect().height, css.paddingInlineStart, css.columnGap, css.paddingInlineEnd]
          .some((value, i) => Math.abs(parseFloat(value) - numbers[i]) > .02)
      })
      return { overflow, missing: missing.length, files, foreground, background, wrong: wrong.length }
    })
    assert.equal(report.overflow, false)
    assert.equal(report.missing + report.wrong, 0)
    assert.ok(report.files.every(file => existsSync(new URL(file))))
    assert.notEqual(report.foreground, report.background)
    assert.equal(report.background, colorScheme === 'light' ? 'rgb(250, 250, 252)' : 'rgb(23, 25, 31)')
    await page.close()
  }
  console.log('Linked comparison passed in Chromium ' + browser.version())
} finally { await browser.close() }
