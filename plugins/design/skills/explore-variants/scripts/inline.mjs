#!/usr/bin/env node
import './node-version.mjs';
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
let html = readFileSync(page, 'utf8').replace(/\/\*@board-source:[\w.: -]+\*\/\r?\n/g, '')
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
// One fingerprint for what the variants share and one per variant, so editing one variant leaves the answers to the
// others alone. Shared is everything outside the variants, plus the styles, scripts, linked sheets and templates inside
// them, which can reach any variant. Neighboring variants with only space between them are one group: adding one there
// changes no other. Each variant's own part holds its group, so moving it to another place on the page counts as a
// change, and the variants it points into by `#id` (an SVG symbol, a gradient). A page whose variants cannot be told apart for certain gets one fingerprint for all of it.
function split(text) {
  const token = /<!--[\s\S]*?-->|<(script|style|textarea|title|template)\b(?:"[^"]*"|'[^']*'|[^'">])*>[\s\S]*?<\/\1\s*>|<\/?[a-z](?:"[^"]*"|'[^']*'|[^'">])*>/gi
  const attribute = /([^\s"'<>\/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?/g
  const own = new Map()
  const raw = new Map()
  let shared = '', from = 0, depth = 0, start = 0, id = null, group = 0
  for (const m of text.matchAll(token)) {
    if (id !== null && /^<(?:script|style|link|template)\b/i.test(m[0])) shared += `\n<!--in a variant-->${m[0]}`
    if (/^<section\b/i.test(m[0])) {
      const name = [...m[0].slice(8, -1).matchAll(attribute)].find((x) => x[1].toLowerCase() === 'data-variant')
      if (name) {
        if (id !== null) return null // a variant inside a variant
        id = name[2] ?? name[3] ?? name[4] ?? ''
        if (!/^[\w.-]+$/.test(id) || raw.has(id)) return null
        start = m.index; depth = 0
        const between = text.slice(from, start)
        if (!raw.size || between.trim()) shared += `${between.trim()}\n<!--group ${++group}-->\n`
      }
      if (id !== null) depth++
    } else if (/^<\/section\b/i.test(m[0]) && id !== null && --depth === 0) {
      from = m.index + m[0].length
      raw.set(id, `${group}\n${text.slice(start, from)}`)
      id = null
    }
  }
  if (id !== null || !raw.size) return null // a variant that never ends, or none
  const ids = new Map([...raw].map(([name, part]) => [name,
    [...part.matchAll(/\sid\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s"'>]+))/gi)].map((m) => '#' + (m[1] ?? m[2] ?? m[3]))]))
  const pointsInto = (part, name) => ids.get(name).some((ref) => part.split(ref).slice(1).some((rest) => !/^[\w-]/.test(rest)))
  for (const [name, part] of raw) {
    const reached = new Set([name]) // grows while it is walked, so a chain is followed to its end
    for (const at of reached) for (const other of raw.keys()) if (pointsInto(raw.get(at), other)) reached.add(other)
    own.set(name, digest([part, ...[...reached].slice(1).map((other) => raw.get(other))].join('\n')))
  }
  return { shared: digest(shared + text.slice(from).trim()), own }
}
const parts = split(source)
const stamp = parts ? [parts.shared, ...[...parts.own].map(([id, d]) => `${id}:${d}`)].join(' ') : digest(source)
html = html.replace('/*@begin feedback.js*/', `/*@board-source:${stamp}*/\n/*@begin feedback.js*/`)
writeFileSync(page, html)
console.log(`inlined feedback module into ${page}`)
