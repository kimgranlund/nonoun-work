// Generated copy of findChrome() in plugins/design/skills/ui-geometry/scripts/check-emit-browser.mjs and chromeFlags() in plugins/design/skills/ui-showcase-bento/scripts/check-fixtures.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
import { existsSync, readdirSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'

export function findChrome() {
  if (process.env.GEOMETRY_CHROME === 'none') return null
  const fixed = [process.env.GEOMETRY_CHROME,
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser']
  for (const p of fixed) if (p && existsSync(p)) return p
  for (const cache of [process.env.PLAYWRIGHT_BROWSERS_PATH, join(homedir(), 'Library/Caches/ms-playwright'), join(homedir(), '.cache/ms-playwright')]) {
    if (!cache) continue
    if (!existsSync(cache)) continue
    for (const d of readdirSync(cache).filter((d) => d.startsWith('chromium_headless_shell-')).sort().reverse())
      for (const sub of readdirSync(join(cache, d))) {
        const p = join(cache, d, sub, 'chrome-headless-shell')
        if (existsSync(p)) return p
      }
  }
  return null
}

// One headless Chrome run. The page sets #bento-result once fonts are ready and the check has run, so that marker is
// the ready signal. Under load Chrome can exit non-zero after it printed a complete dump, so the exit status is not
// read: the dump decides. A timeout and an empty dump are the two Chrome-side failures; both are worth one retry.
// Chrome's sandbox cannot start as root or on a hosted CI runner (ubuntu-24.04 restricts unprivileged user namespaces), so
// there --no-sandbox and a disk-backed /dev/shm are added; the page is a local fixture file this script just wrote.
export function chromeFlags() {
  const ci = !!process.env.CI || process.env.BENTO_NO_SANDBOX === '1' || process.getuid?.() === 0
  return ci ? ['--no-sandbox', '--disable-dev-shm-usage'] : []
}
