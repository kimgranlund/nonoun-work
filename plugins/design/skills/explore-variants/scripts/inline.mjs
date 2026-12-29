#!/usr/bin/env node
// Inline the feedback module into an exploration page.
// Usage: node inline.mjs <page.html>
// Replaces the markers /*@feedback.css*/ (inside a <style>) and /*@feedback.js*/ (inside a <script>) with the files
// in ../assets. If a marker is missing it appends a <style> or <script> block at the end of the page. Running it
// again replaces the previously inlined copy (it is fenced by begin/end comments), so the page can be rebuilt safely.
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const page = process.argv[2]
if (!page) { console.error('usage: node inline.mjs <page.html>'); process.exit(1) }
const assets = join(dirname(fileURLToPath(import.meta.url)), '..', 'assets')
let html = readFileSync(page, 'utf8').replace(/\/\*@board-source:[a-f0-9]+\*\/\n/g, '')
for (const [name, tag] of [['feedback.css', 'style'], ['feedback.js', 'script']]) {
  const body = readFileSync(join(assets, name), 'utf8').trim()
  const fenced = `/*@begin ${name}*/\n${body}\n/*@end ${name}*/`
  const old = new RegExp(`/\\*@begin ${name.replace('.', '\\.')}\\*/[\\s\\S]*?/\\*@end ${name.replace('.', '\\.')}\\*/`)
  const marker = `/*@${name}*/`
  if (old.test(html)) html = html.replace(old, () => fenced)
  else if (html.includes(marker)) html = html.replace(marker, () => fenced)
  else html += `\n<${tag}>\n${fenced}\n</${tag}>\n`
}
if (!/data-explore/.test(html)) console.warn('warning: no [data-explore] container; the feedback module will not start')
if (!/data-variant/.test(html)) console.warn('warning: no section[data-variant]; the feedback module will find nothing')
// Fingerprint authored source before scripts can mutate the DOM. Rebuilding only the
// feedback machinery (including a new version of this inliner) preserves answers.
const source = html.replace(/\/\*@begin (feedback\.(?:js|css))\*\/[\s\S]*?\/\*@end \1\*\//g, '/*@$1*/')
const stamp = createHash('sha256').update(source).digest('hex').slice(0, 24)
html = html.replace('/*@begin feedback.js*/', `/*@board-source:${stamp}*/\n/*@begin feedback.js*/`)
writeFileSync(page, html)
console.log(`inlined feedback module into ${page}`)
