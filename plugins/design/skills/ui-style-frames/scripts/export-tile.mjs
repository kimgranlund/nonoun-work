import './node-version.mjs';
// Render a trusted, self-contained canvas scene. See references/tiles.md.
import { execFileSync } from 'node:child_process'
import { constants, copyFileSync, existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join, resolve } from 'node:path'
import { tmpdir } from 'node:os'
import { pathToFileURL } from 'node:url'

const [input, stem, seconds = '3', rate = '30', frame = '0'] = process.argv.slice(2)
const fps = Number(rate), count = Math.round(Number(seconds) * fps), poster = Number(frame)
if (!input || !stem || !Number.isSafeInteger(fps) || fps < 1 || !Number.isSafeInteger(count) ||
    count < 2 || !Number.isSafeInteger(poster) || poster < 0 || poster >= count) {
  throw Error('Usage: node export-tile.mjs scene.html output-stem [seconds] [fps] [poster-frame]')
}
const png = resolve(stem + '.png'), mp4 = resolve(stem + '.mp4')
if (existsSync(png) || existsSync(mp4)) throw Error('Choose a new output stem to preserve existing files.')
const require = createRequire(resolve('package.json'))
let chromium
for (const name of ['playwright', '@playwright/test']) {
  try { chromium = require(name).chromium; break }
  catch (error) { if (error.code !== 'MODULE_NOT_FOUND') throw error }
}
if (!chromium) throw Error('Run from a project with Playwright and Chromium installed.')
const ffmpeg = process.env.FFMPEG || 'ffmpeg'
execFileSync(ffmpeg, ['-version'], { stdio: 'ignore' })
const work = mkdtempSync(join(tmpdir(), 'style-frames-'))
let browser
try {
  browser = await chromium.launch({ channel: 'chromium' })
  const page = await browser.newPage({ offline: true })
  await page.goto(pathToFileURL(resolve(input)).href)
  const side = await page.evaluate(async () => {
    await document.fonts.ready
    const tile = document.querySelector('canvas#tile')
    if (!tile || !tile.width || tile.width !== tile.height || tile.width % 2) {
      throw Error('Use canvas#tile with equal, positive, even width and height.')
    }
    if (typeof window.drawTile !== 'function') throw Error('Define window.drawTile(phase).')
    return tile.width
  })
  let first, changed = false
  for (let i = 0; i < count; i++) {
    const url = await page.evaluate(async ({ phase, side }) => {
      await window.drawTile(phase)
      const tile = document.querySelector('canvas#tile')
      if (tile.width !== side || tile.height !== side) throw Error('Tile size changed during playback.')
      return tile.toDataURL('image/png')
    }, { phase: i / count, side })
    first ??= url
    if (url !== first) changed = true
    writeFileSync(join(work, i + '.png'), Buffer.from(url.split(',')[1], 'base64'))
  }
  if (!changed) throw Error('All rendered frames are identical. Check drawTile(phase).')
  const movie = join(work, 'loop.mp4')
  execFileSync(ffmpeg, ['-v', 'error', '-framerate', rate, '-i', join(work, '%d.png'),
    '-an', '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', movie])
  mkdirSync(dirname(png), { recursive: true })
  copyFileSync(join(work, poster + '.png'), png, constants.COPYFILE_EXCL)
  copyFileSync(movie, mp4, constants.COPYFILE_EXCL)
  console.log(side + ' × ' + side + ', ' + count + ' frames at ' + fps + ' fps', png, mp4)
} finally {
  rmSync(work, { recursive: true, force: true })
  await browser?.close()
}
