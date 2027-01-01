#!/usr/bin/env node
import './node-version.mjs';
// What does this site measure? Reads a folder, or the public pages below an address. Runs nothing, writes nothing.
//   node audit.mjs <folder | https://site/path/> [plan.json]
// Ends with 0, with 1 when the plan and the code differ, with 2 when it could not judge.
import { createHash } from 'node:crypto'
import { lstatSync, readdirSync, readFileSync, realpathSync, statSync } from 'node:fs'
import path from 'node:path'
import { pathToFileURL } from 'node:url'
import { nameProblem, readPlan, stop } from './plan.mjs'

const MARKUP = /\.(html?|vue)$/
const CODE = /\.([cm]?[jt]sx?|svelte|astro)$/
const RECORD = /\.(md|json|ya?ml|txt)$/
const TEST = /(^|\/)(tests?|__tests__|e2e|specs?|fixtures)\/|\.(test|spec)\.\w+$/
const SKIP = /^(node_modules|\.git|\.worktrees|vendor)$/
const LARGE = 2_000_000
const ABOUT = /\bgtag\b|google.?analytics|\bGA4\b|googletagmanager|g\/collect/i
const MOST_FILES = 300

// ---- reading

export function readFolder(root) {
  const files = [], left = [], kinds = new Map()
  const walk = (dir) => {
    for (const name of readdirSync(path.join(root, dir))) {
      const rel = path.posix.join(dir, name), info = lstatSync(path.join(root, rel)), kind = path.extname(name) || name
      if (info.isSymbolicLink()) left.push(`${rel}: a link`)
      else if (info.isDirectory()) SKIP.test(name) ? left.push(`${rel}/: skipped by its name`) : walk(rel)
      else if (![MARKUP, CODE, RECORD].some((p) => p.test(name))) kinds.set(kind, (kinds.get(kind) ?? 0) + 1)
      else if (info.size > LARGE) left.push(`${rel}: larger than ${LARGE / 1e6} MB`)
      else files.push({ rel, text: readFileSync(path.join(root, rel), 'utf8') })
    }
  }
  walk('')
  if (kinds.size) left.push(`other kinds of file: ${[...kinds].map(([kind, n]) => `${kind} (${n})`).join(', ')}`)
  return { files, left }
}

export async function readSite(address, most = MOST_FILES) {
  let site = new URL('.', address).href
  const files = [], left = []
  const queue = [new URL(address).href], seen = new Set(queue)
  while (queue.length) {
    const url = queue.shift()
    if (files.length >= most) { left.push(`${queue.length + 1} more addresses after the first ${most} files, from ${url}`); break }
    const answer = await fetch(url).catch((e) => ({ status: `${e.message} ${e.cause?.code}` }))
    if (!answer.ok) { left.push(`${url}: ${answer.status}`); continue }
    if (!files.length && answer.url === `${url}/`) site = answer.url // the address of a folder, without its last slash
    if (!answer.url.startsWith(site)) { left.push(`${url}: leads to ${answer.url}`); continue }
    const html = /html/.test(answer.headers.get('content-type'))
    const text = await answer.text()
    if (files.some((f) => f.text === text)) continue // the same page at a second address, or its events would count twice
    files.push({ rel: decodeURI(url.slice(site.length)) || './', text, html })
    const found = [...text.matchAll(/\b(?:from|import)\s*\(?\s*["'](\.[^"']+)["']/g),
      ...(html ? text.matchAll(/<(?:a|script)\b[^>]*?\s(?:href|src)\s*=\s*["']?([^"'\s>]+)/gi) : [])]
    for (const m of found) {
      const raw = m[1].replaceAll('&amp;', '&')
      if (!URL.canParse(raw, answer.url)) continue
      const next = new URL(raw, answer.url)
      next.hash = ''
      const file = /\/$|\.(html?|[cm]?js)$|\/[^./]+$/.test(next.pathname)
      if (next.href.startsWith(site) && file && !seen.has(next.href)) { seen.add(next.href); queue.push(next.href) }
    }
  }
  return { files, left }
}

// ---- a small reader for JavaScript: comments and the inside of strings become spaces, positions stay

const WORD_BEFORE_TEXT = /\b(return|case|typeof|in|of|else|void|delete|throw|new|default|from|import|await|yield|instanceof)$/

export function blank(text) {
  const bare = text.split(''), plain = text.split(''), nest = []
  const wipe = (list, a, b) => { for (let k = a; k < b; k++) if (list[k] !== '\n') list[k] = ' ' }
  let i = 0, last = ''
  const quoted = (start) => {
    let k = start
    while (k < text.length && text[k] !== '`' && !text.startsWith('${', k)) k += text[k] === '\\' ? 2 : 1
    wipe(bare, start, k)
    if (text[k] === '$') { nest.push(0); return k + 2 }
    return k + 1
  }
  while (i < text.length) {
    const c = text[i]
    if (text.startsWith('//', i) || text.startsWith('/*', i)) {
      const end = text[i + 1] === '/' ? text.indexOf('\n', i) : text.indexOf('*/', i + 2) + 2
      const to = end < i + 2 ? text.length : end
      wipe(bare, i, to); wipe(plain, i, to); i = to
    } else if (c === "'" && /\w$/.test(text.slice(Math.max(0, i - 12), i)) && !WORD_BEFORE_TEXT.test(text.slice(Math.max(0, i - 12), i))) {
      i++ // an apostrophe in the text of a page: don't
    } else if (c === '"' || c === "'" || (c === '/' && (last === '' || /[(,=:[!&|?{};>]/.test(last)))) {
      let k = i + 1, set = false
      while (k < text.length && text[k] !== '\n' && (set || text[k] !== c)) {
        if (c === '/' && /[[\]]/.test(text[k])) set = text[k] === '['
        k += text[k] === '\\' ? 2 : 1
      }
      wipe(bare, i + 1, k); i = k + 1; last = '"'
    } else if (c === '`') { i = quoted(i + 1); last = '"' }
    else if (c === '}' && nest.at(-1) === 0) { nest.pop(); bare[i] = ' '; i = quoted(i + 1) }
    else {
      if (c === '{') nest[nest.length - 1]++
      if (c === '}') nest[nest.length - 1]--
      if (!/\s/.test(c)) last = c
      i++
    }
  }
  return { bare: bare.join(''), plain: plain.join('') }
}

// In a page only the scripts and the on... attributes are code.
function codeOfPage(text) {
  const keep = text.replace(/[^\n]/g, ' ').split(''), handlers = []
  const put = (from, code) => { for (let k = 0; k < code.length; k++) if (code[k] !== '\n') keep[from + k] = code[k] }
  const page = text.replace(/<!--[\s\S]*?-->/g, (m) => m.replace(/[^\n]/g, ' '))
  for (const m of page.matchAll(/(<script\b([^>]*)>)([\s\S]*?)<\/script/gi))
    if (!/type\s*=\s*["']?[^"'\s>]*(json|template|html)/i.test(m[2])) put(m.index + m[1].length, m[3])
  for (const tag of page.matchAll(/<([a-z][\w-]*)\b(?:"[^"]*"|'[^']*'|[^"'>])*>/gi))
    for (const m of tag[0].matchAll(/\s(?:(?:v-)?on:?|@)([a-z][\w-]*)[\w.]*\s*=\s*(["'])([\s\S]*?)\2/gi)) {
      const from = tag.index + m.index + m[0].length - 1 - m[3].length
      put(from, m[3].replaceAll('&quot;', '"     ').replaceAll('&#39;', "'    "))
      handlers.push({ from, to: from + m[3].length, say: `${m[1]} on <${tag[1]}>` })
    }
  return { code: keep.join(''), handlers, page }
}

const PAIR = { '(': ')', '[': ']', '{': '}' }
function brackets(bare) {
  const pairs = [], open = []
  for (let i = 0; i < bare.length; i++) {
    if (PAIR[bare[i]]) open.push(i)
    else if (/[)\]}]/.test(bare[i])) {
      while (open.length && PAIR[bare[open.at(-1)]] !== bare[i]) open.pop()
      if (open.length) pairs.push([open.pop(), i])
    }
  }
  return pairs
}

class Source {
  constructor({ rel, text, html }) {
    this.rel = rel
    this.isPage = html ?? /\.html?$/.test(rel)
    const page = html || MARKUP.test(rel) ? codeOfPage(text) : null
    this.handlers = page?.handlers ?? []
    this.code = page?.code ?? text
    Object.assign(this, blank(this.code))
    // All of the text without its comments, those in the scripts of a page included.
    this.text = page ? page.page.split('').map((c, i) => (this.code[i] !== ' ' && this.plain[i] === ' ' ? ' ' : c)).join('') : this.plain
    this.pairs = brackets(this.bare)
    this.ends = new Map(this.pairs)
    this.starts = new Map(this.pairs.map(([a, b]) => [b, a]))
    this.functions = this.findFunctions()
  }
  before(pos, most = 60) { return this.bare.slice(Math.max(0, pos - most), pos) }
  at(pos) { return `${this.rel}:${this.code.slice(0, pos).split('\n').length}` }
  // The arguments of the call whose bracket opens at `open`.
  args(open) {
    const end = this.ends.get(open), out = [] // no end: the call is cut off
    let from = open + 1
    for (let i = from; i <= end; i++) {
      if (this.ends.has(i)) i = this.ends.get(i)
      else if (i === end || this.bare[i] === ',') {
        const raw = this.plain.slice(from, i), lead = raw.length - raw.trimStart().length
        if (raw.trim()) out.push({ text: raw.trim(), pos: from + lead })
        from = i + 1
      }
    }
    return out
  }
  endOfExpression(from) {
    for (let i = from; i < this.bare.length; i++) {
      if (this.ends.has(i)) i = this.ends.get(i)
      else if (/[;,)\]}]/.test(this.bare[i])) return i
      else if (this.bare[i] === '\n' && /[\w$"'`)\]}]\s*$/.test(this.before(i)) && /^\s*[\w$"'`@]/.test(this.bare.slice(i, i + 60))) return i
    }
    return this.bare.length
  }
  findFunctions() {
    const out = []
    const add = (name, open, body, on) => {
      const to = this.bare[body] === '{' ? this.ends.get(body) : this.endOfExpression(body)
      const params = this.bare[open] === '(' ? this.args(open).map((a) => a.text.match(/^[\w$]+/)?.[0]) : [this.bare.slice(open).match(/^[\w$]+/)[0]]
      out.push({ name, params, from: body, to, on })
    }
    // Where the body starts, after the parameters, a type and an arrow.
    const after = (open) => this.ends.get(open) + 1 + this.bare.slice(this.ends.get(open) + 1).match(/^\s*(?::[^={;]*)?(?:=>)?\s*/)[0].length
    for (const m of this.bare.matchAll(/(?:([\w$.()[\]]{1,60})\.)?([\w$]+)\s*[=:]\s*(?:async\s*)?(?:function\s*[\w$]*\s*)?(\(|[\w$]+\s*=>\s*)/g)) {
      const open = m.index + m[0].length - m[3].length
      const isFunction = m[3] !== '(' || /function/.test(m[0]) || /^\s*(:[^={;]*)?=>/.test(this.bare.slice(this.ends.get(open) + 1))
      const on = m[1] && /^on[a-z]+$/.test(m[2]) ? `${m[2].slice(2)} on ${this.plain.slice(m.index, m.index + m[1].length)}` : null
      if (isFunction) add(m[2], open, m[3] === '(' ? after(open) : m.index + m[0].length, on)
    }
    for (const m of this.bare.matchAll(/([\w$]+)\s*\(/g)) {
      const open = m.index + m[0].length - 1
      if (this.defines(open) && !/^(if|for|while|switch|catch|function)$/.test(m[1])) add(m[1], open, after(open))
    }
    return out
  }
  // `name(...) {` makes a function, `name(...)` calls one.
  defines(open) { return /^\s*(:[^={;]*)?\{/.test(this.bare.slice(this.ends.get(open) + 1)) }
  around(pos) { return this.functions.filter((f) => f.from <= pos && pos < f.to).sort((a, b) => b.from - a.from) }
}

const literal = (arg) => arg && /^(["'`])[^"'`$]*\1$/.test(arg.text) ? arg.text.slice(1, -1).trim() : null

function paramsOf(source, arg) {
  if (!arg) return []
  if (!arg.text.startsWith('{')) return [`? (${short(arg.text)})`]
  return source.args(arg.pos).map((a) => a.text.match(/^["']?([\w$.-]+)["']?\s*(?=[:,]|$)/)?.[1] ?? `? (${short(a.text)})`)
}
const short = (t, n = 110) => { const one = t.replace(/\s+/g, ' '); return one.length > n ? `${one.slice(0, n)}…` : one }

// ---- events

const SENDERS = [
  { call: 'gtag', first: 'event', name: 1, params: 2 },
  { call: 'sendGAEvent', first: 'event', name: 1, params: 2 },
  { call: 'logEvent', name: 1, params: 2 },
]

const calls = (source, name) => [...source.bare.matchAll(new RegExp(`(?<![\\w$])${name.replaceAll('$', '\\$')}\\s*(?:\\?\\.)?\\s*\\(`, 'g'))]
  .filter((m) => !source.defines(m.index + m[0].length - 1))
  .map((m) => ({ pos: m.index, args: source.args(m.index + m[0].length - 1) }))

function findEvents(sources) {
  const events = [], senders = [...SENDERS]
  for (const sender of senders) for (const source of sources) for (const call of calls(source, sender.call)) {
    if (sender.first && literal(call.args[0]) !== sender.first) continue
    const name = call.args[sender.name], params = call.args[sender.params]
    if (!name) continue
    const wrapper = source.around(call.pos).find((f) => f.params.includes(name.text))
    if (wrapper) {
      const more = { call: wrapper.name, name: wrapper.params.indexOf(name.text), params: wrapper.params.indexOf(params?.text) }
      if (more.params < 0) more.fixed = paramsOf(source, params)
      if (!senders.some((s) => s.call === more.call)) senders.push(more)
      continue
    }
    events.push({ source, pos: call.pos, name: literal(name), says: name.text, params: sender.fixed ?? paramsOf(source, params) })
  }
  for (const source of sources) for (const call of calls(source, 'dataLayer.push')) {
    const keys = source.args(call.args[0]?.pos)
    const event = keys.find((k) => /^["']?event["']?\s*:/.test(k.text))
    if (!event) continue
    const says = event.text.replace(/^[^:]*:\s*/, '')
    events.push({ source, pos: call.pos, name: literal({ text: says }), says, pushed: true, params: paramsOf(source, call.args[0]).filter((p) => p !== 'event') })
  }
  return events
}

// What has to happen before the code at `pos` runs?
function triggers(sources, source, pos, seen = new Set()) {
  const handler = source.handlers.find((h) => h.from <= pos && pos < h.to)
  if (handler) return [`${handler.say} (${source.at(pos)})`]
  const assigned = source.plain.slice(Math.max(0, pos - 200), pos).match(/((?:\([^()]*\)|[\w$.?[\]])+)\.on([a-z]+)\s*=\s*$/)
  if (assigned) return [`${assigned[2]} on ${assigned[1]} (${source.at(pos)})`]
  const scopes = [...source.pairs.filter(([a, b]) => a < pos && pos < b).map(([a]) => ({ from: a })), ...source.around(pos)]
    .sort((a, b) => b.from - a.from)
  for (const scope of scopes) {
    const before = source.plain.slice(Math.max(0, scope.from - 200), scope.from)
    const listens = before.match(/((?:\([^()]*\)|[\w$.?[\]])+?)\??\.(?:addEventListener|on|once)\s*$/)
    if (listens) return [`${literal(source.args(scope.from)[0]) ?? '?'} on ${listens[1]} (${source.at(scope.from)})`]
    const markup = before.match(/\son:?([A-Za-z]+)=$/)
    if (markup) return [`${markup[1].toLowerCase()} in the markup (${source.at(scope.from)})`]
    if (scope.on) return [`${scope.on} (${source.at(scope.from)})`]
    if (scope.name) {
      const key = `${source.rel}:${scope.from}`
      if (seen.has(key)) return []
      seen.add(key)
      const found = sources.filter((s) => s === source || !s.functions.some((f) => f.name === scope.name)).flatMap((s) =>
        [...s.bare.matchAll(new RegExp(`(?<![\\w$])${scope.name.replaceAll('$', '\\$')}(?![\\w$])(?!\\s*[=:](?!=))\\s*`, 'g'))]
          .filter((m) => !/\b(import|export)\b[^;}"'=(]*$/.test(s.before(m.index, 300)) && !(s.bare[m.index + m[0].length] === '(' && s.defines(m.index + m[0].length)))
          .flatMap((m) => triggers(sources, s, m.index, seen)))
      return found.length ? [...new Set(found)] : [`inside ${scope.name}(), and no call of it was found`]
    }
  }
  return [`when the script runs (${source.at(pos)})`]
}

// The nearest `if` that decides about the code at `pos`.
function condition(source, pos) {
  const inner = source.around(pos)[0]?.from ?? 0
  const places = [pos, ...source.pairs.filter(([a, b]) => a < pos && pos < b && a > inner).map(([a]) => a)] // the inner pairs come first
  for (const place of places) {
    const before = source.bare.slice(0, place).trimEnd(), open = source.starts.get(before.length - 1)
    if (/\bif\s*$/.test(source.before(open))) return short(source.plain.slice(open + 1, before.length - 1))
  }
  return null
}

// ---- the report

// Count literal loading sites, not mentions. Pair each loader with one config for
// its stream, even when the page keeps the config in a separate script.
function tagSites(s) {
  const streams = new Map()
  const add = (id, kind, pos) => {
    if (!/^G-[A-Z0-9]{8,12}$/.test(id)) return
    if (!streams.has(id)) streams.set(id, { loaders: [], configs: [], components: [] })
    streams.get(id)[kind].push(s.at(pos))
  }
  for (const m of s.text.matchAll(/<(script|GoogleAnalytics)\b[^>]*>/gi)) {
    if (s.code[m.index] === '<' && s.bare[m.index] !== '<') continue
    if (m[1].toLowerCase() === 'script') {
      const src = m[0].match(/\ssrc\s*=\s*["']?((?:https?:)?\/\/(?:www\.)?googletagmanager\.com\/gtag\/js\?[^"'\s>]+)/i)
      if (src) add(new URL(src[1].replaceAll('&amp;', '&'), 'https://example.invalid').searchParams.get('id'), 'loaders', m.index)
    } else {
      add(m[0].match(/\sgaId\s*=\s*\{?\s*["']([^"']+)["']/)?.[1], 'components', m.index)
    }
  }
  for (const c of calls(s, 'gtag')) if (literal(c.args[0]) === 'config') add(literal(c.args[1]), 'configs', c.pos)
  // A script created in code can carry the loader too. Ignore a URL in a string or an image assignment.
  for (const m of s.plain.matchAll(/\b(\w+)\.src\s*=\s*["']((?:https?:)?\/\/(?:www\.)?googletagmanager\.com\/gtag\/js\?[^"'\s]+)["']/gi)) {
    if (!s.bare[m.index].trim()) continue
    const created = new RegExp(`\\b${m[1]}\\s*=\\s*document\\.createElement\\(\\s*["']script["']\\s*\\)`)
    if (created.test(s.plain.slice(0, m.index))) add(new URL(m[2], 'https://example.invalid').searchParams.get('id'), 'loaders', m.index)
  }
  return streams
}

function duplicateTags(sources) {
  const sites = new Map(sources.map((s) => [s, tagSites(s)]))
  const byPath = new Map(sources.map((s) => [s.rel, s]))
  const groups = [], loose = new Set(sources)
  for (const page of sources) {
    const group = [page]
    if (page.isPage) {
      for (const m of page.text.matchAll(/<script\b[^>]*?\ssrc\s*=\s*["']?([^"'\s>]+)/gi)) {
        const src = m[1].split(/[?#]/)[0]
        if (!src || /^(?:\w+:|\/\/)/.test(src)) continue
        const base = page.rel.endsWith('/') ? page.rel : path.posix.dirname(page.rel)
        const script = byPath.get(path.posix.resolve('/', base, src).slice(1))
        if (script && !script.isPage) group.push(script)
      }
    } else if (/(?:^|\/)app\/(?:.*\/)?page\.[jt]sx?$/.test(page.rel)) {
      for (const layout of sources) {
        if (/(?:^|\/)layout\.[jt]sx?$/.test(layout.rel) && page.rel.startsWith(path.posix.dirname(layout.rel) + '/')) group.unshift(layout)
      }
    } else continue
    groups.push(group)
    for (const s of group) loose.delete(s)
  }

  const findings = []
  const ids = new Set([...sites.values()].flatMap((tags) => [...tags.keys()]))
  for (const id of ids) {
    const places = (group) => {
      const tags = group.map((s) => sites.get(s).get(id)).filter(Boolean)
      const loaders = tags.flatMap((t) => t.loaders)
      return [...loaders, ...tags.flatMap((t) => t.configs).slice(loaders.length), ...tags.flatMap((t) => t.components)]
    }
    const together = [...groups, ...Array.from(loose, (s) => [s])].map(places).filter((p) => p.length > 1)
    if (together.length) {
      findings.push(`several tags load \`${id}\`, so a visit may count twice: ${together.map((p) => p.join(', ')).join('; ')}`)
    } else if (places([...loose]).length) {
      const possible = [[], ...groups].map((group) => places([...group, ...loose])).filter((p) => p.length > 1)
      if (possible.length) findings.push(`several files mention tags for \`${id}\`; cannot tell whether they run together: ${[...new Set(possible.flat())].join(', ')}`)
    }
  }
  return findings
}

export function audit({ files, left }, plan) {
  // A site's files carry `html`: each of them is a page or a script. In a folder the name decides.
  const code = files.filter((f) => f.html !== undefined || (!TEST.test(f.rel) && (MARKUP.test(f.rel) || CODE.test(f.rel))))
  const sources = code.map((f) => new Source(f))
  const out = [], say = (line) => out.push(line)
  const list = (items, none) => (items.length ? [...new Set(items)] : [none]).forEach((i) => say(`- ${i}`))
  const everywhere = (pattern, tell) => sources.flatMap((s) => {
    return [...s.text.matchAll(pattern)].map((m) => tell(m, s.at(m.index)))
  })
  const print = createHash('sha256').update(files.map((f) => f.text).join('\0')).digest('hex').slice(0, 12)
  say(`Read ${files.length} files, ${sources.length} of them pages or scripts (fingerprint ${print}).`)

  say('\n## Tags')
  const ids = everywhere(/\b(G-[A-Z0-9]{8,12}|UA-\d{4,}-\d+|GTM-[A-Z0-9]{5,}|AW-\d{8,}|GT-[A-Z0-9]{6,})\b/g, (m, at) => ({ id: m[1], at }))
  const kind = { G: 'a GA4 stream', UA: 'the old Analytics, which stopped in 2023', GTM: 'a Tag Manager container: what it sends is not in this code', AW: 'Google Ads', GT: 'a Google tag' }
  list([...ids.map(({ id, at }) => `\`${id}\` ${at}: ${kind[id.split('-')[0]]}`),
    ...everywhere(/googletagmanager\.com\/(gtag\/js|gtm\.js)/g, (m, at) => `loads ${m[1]} ${at}`),
    ...everywhere(/<(GoogleAnalytics|GoogleTagManager)\b/g, (m, at) => `component ${m[1]} ${at}: loads a tag`)], `none in ${sources.length} pages and scripts`)

  say('\n## Consent')
  const settings = sources.flatMap((s) => calls(s, 'gtag').filter((c) => ['consent', 'set', 'config'].includes(literal(c.args[0])))
    .map((c) => `command ${s.at(c.pos)}: ${short(c.args.map((a) => a.text).join(', '), 420)}`))
  const controls = everywhere(/<(button|a|input|label|summary)(?=[\s>])([^>]*)>([^<]*)/gi, (m, at) => {
    const about = /consent|cookie|analytics|tracking|opt-?out/i.test(m[2] + m[3]) || /^\s*(accept|allow|agree|decline|reject|deny|refuse)\b/i.test(m[3])
    return about ? `control ${at}: ${short(m[0])}` : null
  }).filter(Boolean)
  list([...settings, ...controls], 'no consent command and no control in the markup')

  say('\n## Events')
  const events = findEvents(sources).map((e) => ({ ...e, at: e.source.at(e.pos), triggers: triggers(sources, e.source, e.pos), when: condition(e.source, e.pos) }))
  for (const e of events) {
    say(`- ${e.name ? `\`${e.name}\`` : `a name worked out by the code: ${short(e.says)}`} ${e.at}${e.pushed ? ' (pushed for Tag Manager)' : ''}`)
    say(`  - trigger: ${e.triggers.join('; ')}`)
    if (e.when) say(`  - only if: ${e.when}`)
    say(`  - parameters: ${e.params.join(', ') || 'none'}`)
  }
  if (!events.length) say('- none')

  say("\n## The project's own records, to read first")
  list(files.filter((f) => !code.includes(f) && ABOUT.test(f.text)).map((f) => f.rel), 'none found')

  say('\n## Not looked at')
  const packages = files.filter((f) => /(^|\/)package\.json$/.test(f.rel)).flatMap((f) =>
    [...f.text.matchAll(/"([^"]*(?:\bga4?\b|gtag|gtm|analytics|third-parties)[^"]*)"\s*:\s*"[^"]*\d/g)].map((m) => `the package ${m[1]} (${f.rel}): its own calls`))
  const others = everywhere(/<script\b[^>]*?\ssrc\s*=\s*["']?((?:https?:)?\/\/[^"'\s>]+)/gi, (m, at) => `${short(m[1])} (${at}): a script from elsewhere`)
  list([...left, ...packages, ...others, 'behind a login, so unverified: the property and the stream of each ID, the settings of the stream, every report'])

  const findings = duplicateTags(sources)
  if (!plan) {
    if (findings.length) { say('\n## Duplicate tags'); list(findings.map((f) => `FOUND ${f}`)) }
    return { text: out.join('\n'), findings }
  }
  const known = events.filter((e) => e.name), wired = new Set(known.map((e) => e.name)), planned = new Map(plan.events.map((e) => [e.name, e]))
  for (const name of wired) if (!planned.has(name)) findings.push(`\`${name}\` is wired but not in the plan (${known.find((e) => e.name === name).at})`)
  for (const event of plan.events) {
    if (!wired.has(event.name)) findings.push(`\`${event.name}\` is planned but not wired`)
    if (!plan.questions.some((q) => q.events.includes(event.name))) findings.push(`\`${event.name}\` answers no question`)
    const places = known.filter((e) => e.name === event.name)
    if (places.length > 1) findings.push(`\`${event.name}\` is sent from ${places.length} places, so one action may count twice: ${places.map((e) => e.at).join(', ')}`)
    for (const p of new Set(places.flatMap((e) => e.params))) if (!event.params.includes(p)) findings.push(`\`${event.name}\` carries \`${p}\`, which the plan does not allow`)
  }
  for (const name of new Set([...wired, ...planned.keys()])) if (nameProblem(name)) findings.push(`\`${name}\` ${nameProblem(name)}`)
  for (const e of events) if (!e.name) findings.push(`${e.at} works out its event name, so read there which names it can send: ${short(e.says)}`)
  for (const q of plan.questions) for (const name of q.events) if (!planned.has(name) && name !== 'page_view') findings.push(`"${q.question}" needs \`${name}\`, which is not in the plan`)
  const streams = new Set(ids.map((i) => i.id).filter((id) => id.startsWith('G-')))
  for (const id of streams) if (id !== plan.measurementId) findings.push(`the code names ${id}, the plan ${plan.measurementId ?? 'no ID'}`)
  if (plan.measurementId && !streams.has(plan.measurementId)) findings.push(`the plan's ${plan.measurementId} is not in the code`)
  say('\n## Against the plan')
  list(findings.map((f) => `FOUND ${f}`), 'nothing')

  say('\n## Questions')
  say('| Question | Metric | Event | Trigger | Allowed parameters | Decision |\n|---|---|---|---|---|---|')
  for (const q of plan.questions) for (const name of q.events) {
    const event = planned.get(name)
    say(`| ${q.question} | ${q.metric} | \`${name}\` | ${event?.trigger ?? 'every page'} | ${event?.params.join(', ') || 'none'} | ${q.decision} |`)
  }
  return { text: out.join('\n'), findings }
}

// By its real path: a skill folder is often a link, and then this must not end with 0 without a word.
if (process.argv[1] && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href) {
  const [target, planFile, more] = process.argv.slice(2)
  if (!target || more) stop('usage: node audit.mjs <folder | https://site/path/> [plan.json]')
  const plan = planFile ? readPlan(planFile) : null
  const site = /^https?:\/\//.test(target)
  if (!site && !statSync(target, { throwIfNoEntry: false })?.isDirectory()) stop(`${target}: no such folder`)
  const read = site ? await readSite(target) : readFolder(target)
  if (!read.files.length) stop(`nothing to read in ${target}: ${read.left.join('; ') || 'it is empty'}`)
  const { text, findings } = audit(read, plan)
  console.log(`# Analytics in ${target}\n\n${text}`)
  process.exitCode = findings.length ? 1 : 0
}
