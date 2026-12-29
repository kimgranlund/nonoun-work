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
let html = readFileSync(page, 'utf8').replace(/\/\*@board-source:[\w.: -]+\*\/\n/g, '')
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
const digest = (text) => createHash('sha256').update(text).digest('hex').slice(0, 24)
// One fingerprint for what the variants share (everything outside them, so also every top-level style and script) and
// one per variant, so editing one variant leaves the answers to the others alone. A page whose variants cannot be told
// apart for certain gets one fingerprint for all of it: that holds too many answers, never too few.
function split(text) {
  const token = /<!--[\s\S]*?-->|<(script|style|textarea|title)\b(?:"[^"]*"|'[^']*'|[^'">])*>[\s\S]*?<\/\1\s*>|<section\b(?:"[^"]*"|'[^']*'|[^'">])*>|<\/section\s*>/gi
  const own = new Map()
  let shared = '', from = 0, depth = 0, start = 0, id = null
  for (const m of text.matchAll(token)) {
    if (/^<section\b/i.test(m[0])) {
      const name = m[0].match(/\sdata-variant\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/i)
      if (name) {
        if (id !== null) return null // a variant inside a variant
        id = name[1] ?? name[2] ?? name[3]
        if (!/^[\w.-]+$/.test(id) || own.has(id)) return null
        start = m.index; depth = 0
      }
      depth++
    } else if (/^<\/section/i.test(m[0]) && id !== null && --depth === 0) {
      const end = m.index + m[0].length
      own.set(id, digest(text.slice(start, end)))
      shared += text.slice(from, start); from = end; id = null
    }
  }
  if (id !== null || !own.size) return null // a variant that never ends, or none
  return { shared: digest((shared + text.slice(from)).replace(/\s+/g, ' ')), own }
}
const parts = split(source)
const stamp = parts ? [parts.shared, ...[...parts.own].map(([id, d]) => `${id}:${d}`)].join(' ') : digest(source)
html = html.replace('/*@begin feedback.js*/', `/*@board-source:${stamp}*/\n/*@begin feedback.js*/`)
writeFileSync(page, html)
console.log(`inlined feedback module into ${page}`)
