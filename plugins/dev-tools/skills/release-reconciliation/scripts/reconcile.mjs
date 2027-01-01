import './node-version.mjs';
// Compare what each source says about a release, one table per channel.
// usage: node reconcile.mjs <record.json>
// It reads that one file, opens no address and writes nothing.
// Exit: 0 no discrepancy (unverified facts may remain), 1 discrepancies, 2 the record cannot be judged.
import { readFileSync, realpathSync } from 'node:fs'
import { pathToFileURL } from 'node:url'

const DAYS = 7 // how long a fact that can change by itself counts, unless the record says otherwise

// One row per fact: its name in the table, the field without which it says nothing, whether it can
// change by itself, who can check it, and the step that checks it.
const FACTS = {
  source: ['Source revision', 'revision', false, 'maintainer', 'In the repository run `git rev-parse <tag or branch>` and note the version in the manifest of that revision.'],
  build: ['Build inputs', 'inputs', false, 'maintainer', 'Note the revision, the build command and the lockfile that this artifact came from.'],
  artifact: ['Artifact digest', 'digest', false, 'maintainer', 'Run `shasum -a 256 <archive>` on the kept archive. A new build is not that archive.'],
  receipt: ['Submission receipt', 'version', false, 'publisher account', 'Find the confirmation of the submission and note its version, item, date and digest.'],
  dashboard: ['Signed-in status', 'state', true, 'publisher account', 'Sign in, open this item and note version, state, rollout and date. Change nothing.'],
  public: ['Public installability', 'status', true, 'anyone', 'Open the public page in a private window and note its answer, item, version and whether it offers the install.'],
  monitor: ['Latest monitor evidence', 'result', true, 'maintainer', 'Open the last run of the monitor that exists and note result and date. Start no new one.'],
}
const LINKS = { name: 'Site links', kinds: ['link', 'artwork'] }
const DOCS = { name: 'Support docs', kinds: ['support', 'reviewer'] }
const NO_PAGES = { why: 'none recorded', owner: 'site owner', step: 'List what names this channel on the site, in the documentation and in the listings.' }
const OPEN_PAGE = 'Open it in a private window and note its answer, what it says and the version it names.'
const STATES = ['draft', 'in review', 'approved', 'published', 'rejected', 'taken down']

const COMMON = ['from', 'read', 'step', 'owner']
const FIELDS = {
  source: ['version', 'revision', ...COMMON],
  build: ['inputs', ...COMMON],
  artifact: ['version', 'digest', ...COMMON],
  receipt: ['version', 'item', 'digest', 'revision', 'submitted', ...COMMON],
  dashboard: ['version', 'state', 'rollout', ...COMMON],
  public: ['version', 'item', 'status', 'installable', 'digest', ...COMMON],
  monitor: ['result', ...COMMON],
  record: ['project', 'asOf', 'maxAgeDays', 'channels', 'pages'],
  channel: ['id', 'name', 'item', 'source', 'build', 'artifact', 'receipts', 'dashboard', 'public', 'monitor'],
  page: ['what', 'kind', 'at', 'needs', 'says', 'version', 'status', ...COMMON],
}
const isObject = (x) => x !== null && typeof x === 'object' && !Array.isArray(x)
const isText = (x) => typeof x === 'string' && x.trim() !== ''
const within = (min, max) => (x) => Number.isFinite(x) && x >= min && x <= max
// Every field holds text, except these.
const SHAPES = {
  status: [Number.isInteger, 'the number that the page answered'],
  installable: [(x) => typeof x === 'boolean', 'true or false'],
  rollout: [within(0, 100), 'a percentage from 0 to 100'],
  maxAgeDays: [within(0, Infinity), 'a number of days'],
  digest: [(x) => digest(x) !== null, 'a whole SHA-256 or SHA-512 in hex'],
  state: [(x) => STATES.includes(x), `one of: ${STATES.join(', ')}`],
  kind: [(x) => [...LINKS.kinds, ...DOCS.kinds].includes(x), `one of: ${[...LINKS.kinds, ...DOCS.kinds].join(', ')}`],
  says: [(x) => ['available', 'coming'].includes(x), 'available or coming'],
  ...Object.fromEntries(['receipts', 'channels', 'pages', 'needs'].map((key) => [key, [Array.isArray, 'a list']])),
  ...Object.fromEntries(['source', 'build', 'artifact', 'dashboard', 'public', 'monitor'].map((key) => [key, [isObject, 'an object']])),
}

/** The day of a date, or null when it is not a real one (JavaScript turns 30 February into 2 March). */
export function day(text) {
  // Validate the time separately so an offset cannot move the date across midnight.
  const match = /^(\d{4}-\d\d-\d\d)(?:T(\d\d):(\d\d)(?::(\d\d)(?:\.\d+)?)?(?:Z|[+-](\d\d):(\d\d))?)?$/.exec(text)
  if (!match) return null
  const [, only, hour, minute, second, offsetHour, offsetMinute] = match
  if (hour > 23 || minute > 59 || second > 59 || offsetHour > 23 || offsetMinute > 59) return null
  const date = new Date(only)
  return !Number.isNaN(date.getTime()) && date.toISOString().startsWith(only) ? only : null
}

/** -1, 0 or 1, or null when the two differ and their order cannot be known, as with 1.2.0-beta. */
export function order(a, b) {
  const [x, y] = [a, b].map((v) => v.trim().replace(/^v(?=\d)/i, ''))
  if (x === y) return 0
  if (![x, y].every((v) => /^\d+(\.\d+)*$/.test(v))) return null
  const [p, q] = [x, y].map((v) => v.split('.').map((part) => part.replace(/^0+(?=\d)/, '')))
  for (let i = 0; i < Math.max(p.length, q.length); i++) {
    const left = p[i] ?? '0'
    const right = q[i] ?? '0'
    if (left.length !== right.length) return Math.sign(left.length - right.length)
    if (left !== right) return left < right ? -1 : 1
  }
  return 0
}

/** `sha256:<hex>` or `sha512:<hex>`, or null for anything else. */
export function digest(text) {
  const found = /^(?:sha256:)?([0-9a-f]{64})$|^sha512:([0-9a-f]{128})$/i.exec(text)
  if (!found) return null
  return found[1] ? `sha256:${found[1].toLowerCase()}` : `sha512:${found[2].toLowerCase()}`
}

/** What is wrong with the record itself. Anything here means no judgement at all. */
export function problems(record) {
  const out = []
  const check = (thing, kind, where) => {
    if (!isObject(thing)) { out.push(`${where}: not an object`); return false }
    for (const [key, value] of Object.entries(thing)) {
      if (!FIELDS[kind].includes(key)) { out.push(`${where}: unknown field "${key}"`); continue }
      const [fits, wanted] = SHAPES[key] ?? [isText, key === 'version' ? 'a text in quotes, because 1.10 without them becomes 1.1' : 'a text that is not empty']
      if (!fits(value)) out.push(`${where}: "${key}" must be ${wanted}`)
    }
    return true
  }
  if (!check(record, 'record', 'record')) return out
  if (!day(record.asOf)) out.push('record: "asOf" needs a real date, such as 2026-01-31')
  // A day of slack: the clock here may be behind the time zone of the record.
  else if (new Date(day(record.asOf)) - Date.now() > 864e5) out.push('record: "asOf" is in the future')
  if (!record.channels?.length) out.push('record: "channels" lists no channel')
  if (out.length) return out
  const ids = []
  record.channels.forEach((channel, i) => {
    const where = `channel ${channel?.id ?? i + 1}`
    if (!check(channel, 'channel', where)) return
    if (!channel.id) out.push(`${where}: no id`)
    if (ids.includes(channel.id)) out.push(`${where}: the id is used twice`)
    ids.push(channel.id)
    for (const key of Object.keys(FACTS)) if (isObject(channel[key])) check(channel[key], key, `${where}, ${key}`)
    if (Array.isArray(channel.receipts)) channel.receipts.forEach((r, n) => check(r, 'receipt', `${where}, receipt ${n + 1}`))
  })
  for (const [i, page] of (record.pages ?? []).entries()) {
    const where = `page ${page?.what ?? i + 1}`
    if (!check(page, 'page', where)) continue
    if (!page.what) out.push(`${where}: no "what"`)
    if (!page.kind) out.push(`${where}: no "kind"`)
    if (!Array.isArray(page.needs)) { out.push(`${where}: "needs" lists the channels it depends on, or is [] for none`); continue }
    for (const id of page.needs) if (!ids.includes(id)) out.push(`${where}: it needs "${id}", which is no channel here`)
    if (page.version && page.needs.length !== 1) out.push(`${where}: a version belongs to one channel, so "needs" names exactly one`)
  }
  return out
}

/** Why a fact does not count, or '' when it does. */
function doubt(fact, need, changes, record) {
  if (fact?.[need] === undefined) return `not read: ${need}`
  if (!fact.from) return 'the record does not say where it was read'
  const [today, read] = [day(record.asOf), day(fact.read)]
  if (!read) return 'the record does not say when it was read'
  if (read > today) return `read on ${read}, which is after the date of this record`
  if (fact.submitted && !(day(fact.submitted) <= today)) return `submitted on ${fact.submitted}, which is no day before this record`
  if (changes && (new Date(today) - new Date(read)) / 864e5 > (record.maxAgeDays ?? DAYS)) return `old evidence, read on ${read}`
  return ''
}

/** The row of one fact. `parts` is what it says when it counts. */
function row(key, fact, record, parts) {
  const [name, need, changes, owner, step] = FACTS[key]
  const why = doubt(fact, need, changes, record)
  if (why) return { name, why, owner: fact?.owner ?? owner, step: fact?.step ?? step }
  return { name, ok: true, value: parts(fact).filter(Boolean).join(', '), from: fact.from, read: day(fact.read) }
}

/** Two digests of the same kind that differ. A SHA-256 and a SHA-512 say nothing about each other. */
const clash = (a, b) => digest(a)?.slice(0, 6) === digest(b)?.slice(0, 6) && digest(a) !== digest(b)
const sameCommit = (a, b) => a.startsWith(b) || b.startsWith(a)
const gone = (status) => status === 404 || status === 410

function judgeChannel(channel, record) {
  const found = []
  const find = (text, owner, next) => found.push({ text, owner, next })
  const unsure = []
  const cannotCompare = (name, other) => unsure.push({ name, why: `${other} names no digest of the same kind`, owner: 'maintainer', step: `Hash the archive with the kind that ${other} names, or find the digest that belongs to it.` })
  const rows = {
    source: row('source', channel.source, record, (f) => [f.version ?? 'no version', f.revision]),
    build: row('build', channel.build, record, (f) => [f.inputs]),
    artifact: row('artifact', channel.artifact, record, (f) => [f.version ?? 'no version', digest(f.digest)]),
    receipts: (channel.receipts?.length ? channel.receipts : [undefined]).map((receipt) => row('receipt', receipt, record,
      (f) => [f.version, f.item, f.submitted && `submitted ${f.submitted}`, f.revision, digest(f.digest) ?? 'no digest'])),
    dashboard: row('dashboard', channel.dashboard, record, (f) => [f.version ?? 'no version', f.state, f.rollout !== undefined && `rollout ${f.rollout}%`]),
    public: row('public', channel.public, record, (f) => [f.version ?? 'no version', f.item, `answered ${f.status}`, f.installable ? 'offers the install' : 'offers no install']),
    monitor: row('monitor', channel.monitor, record, (f) => [f.result]),
  }
  const [source, artifact, board, page] = ['source', 'artifact', 'dashboard', 'public'].map((key) => (rows[key].ok ? channel[key] : {}))

  // Only its own public page shows that a channel is public. Source, receipt, dashboard and other channels are not asked.
  let live = null // true, false, or null for "not known"
  const unknown = (why) => { rows.public = { name: FACTS.public[0], why, owner: page.owner ?? FACTS.public[3], step: page.step ?? FACTS.public[4] } }
  if (gone(page.status)) live = false
  else if (rows.public.ok) {
    if (page.status !== 200) unknown(`the page answered ${page.status}, which says nothing about the release`)
    else if (channel.item && !page.item) unknown('the record does not say which item the page is about')
    else if (channel.item && page.item !== channel.item) {
      unknown(`the page is about ${page.item}, not ${channel.item}`)
      find(`The public page is about ${page.item}, not ${channel.item}.`, 'site owner', 'Correct the address, then read the page again.')
    } else if (page.installable === undefined) unknown('the record does not say whether the page offers the install')
    else live = page.installable
  }
  const version = live ? page.version : undefined
  // 0 also when one of the two is not known: nothing is claimed then.
  const against = (other) => (other && version ? order(other, version) : 0)

  if (board.state === 'rejected' || board.state === 'taken down') find(`The dashboard says ${board.state}.`, 'publisher account', 'Read the reason there. Submit nothing before it is understood.')
  if (board.state === 'published') {
    if (live === false) find('The dashboard says published, but the public page does not offer it.', 'publisher account', 'Compare item, visibility and regions in the dashboard. Change nothing yet.')
    if ((board.rollout ?? 100) === 100 && against(board.version) !== 0) find(`The dashboard says ${board.version} is published, but the public page names ${version}.`, 'publisher account', 'Read both again on the same day.')
  } else if (version && board.version && against(board.version) === 0) find(`The dashboard says ${board.state} for ${version}, which is already public.`, 'publisher account', 'Read the dashboard again: one of the two is out of date.')

  const receipts = (channel.receipts ?? []).filter((receipt, i) => {
    if (!rows.receipts[i].ok) return false
    if (!channel.item || !receipt.item || receipt.item === channel.item) return true
    find(`The receipt of ${receipt.version} is about ${receipt.item}, not ${channel.item}.`, 'publisher account', 'Find the receipt of this item.')
    return false
  })
  const named = receipts.map((r) => r.version).join(', ')
  const pending = receipts.some((r) => against(r.version) > 0)
  if (receipts.length && receipts.every((r) => against(r.version) !== 0)) find(pending ? `No receipt names ${version}, which is public, only ${named}.` : `Stale receipt: it names ${named}, and ${version} is public.`, 'publisher account', `Find the receipt of ${version}. Until then nothing ties the public version to an archive.`)
  receipts.forEach((r, i) => {
    if (against(r.version) > 0) find(`${r.version} was submitted, and ${version} is still the public one.`, 'publisher account', 'Wait for the review or the release. Do not submit again.')
    if (receipts.slice(0, i).some((s) => order(s.version, r.version) === 0 && clash(s.digest, r.digest))) find(`Two receipts for ${r.version} name different digests.`, 'publisher account', 'Find out which upload the store has. Keep both archives.')
    if (r.revision && source.version && order(r.version, source.version) === 0 && !sameCommit(r.revision, source.revision)) find(`${r.version} was released from ${r.revision}, and the source with the same version is ${source.revision}.`, 'maintainer', `Compare the build inputs: \`git diff ${r.revision} ${source.revision} -- <inputs>\`. If they differ, the next release needs a new version.`)
  })
  if (artifact.version && receipts.length) {
    const own = receipts.filter((r) => order(r.version, artifact.version) === 0)
    if (!own.length) find(`The archive is ${artifact.version}, and no receipt names that version.`, 'maintainer', 'Find the archive of the submitted version. Do not rebuild it.')
    else if (own.every((r) => clash(r.digest, artifact.digest))) find(`Mismatched artifact: the archive of ${artifact.version} is not the one that the receipt names.`, 'maintainer', 'Keep both and find the submitted archive. Do not rebuild it.')
    else if (own.every((r) => digest(r.digest) !== digest(artifact.digest))) cannotCompare('Archive against receipt', 'the receipt')
  }
  const samePublic = live && page.digest && artifact.version && against(artifact.version) === 0
  if (samePublic && clash(page.digest, artifact.digest)) find('Mismatched artifact: the public file is not the archive.', 'maintainer', 'Download the public file again and compare both file by file.')
  else if (samePublic && digest(page.digest) !== digest(artifact.digest)) cannotCompare('Archive against public file', 'the public page')
  if (against(source.version) !== 0) find(`The source says ${source.version}, and ${version} is public.`, 'maintainer', `Announce nothing but ${version}.`)

  return { channel, rows, live, version, found, unsure, board, status: page.status }
}

function judgePage(page, judged, record) {
  const needs = judged.filter((j) => page.needs.includes(j.channel.id))
  const missing = needs.filter((j) => j.live !== true)
  const names = missing.map((j) => j.channel.id).join(' and ')
  const result = { page, from: page.from ?? page.at, read: day(page.read) }
  const unread = (why, step) => ({ ...result, verdict: `unverified: ${why}`, open: { name: page.what, why, owner: page.owner ?? 'anyone', step: page.step ?? step } })
  const why = doubt({ from: page.at, ...page }, 'at', true, record)
  if (why) return unread(why, OPEN_PAGE)
  if (page.status === undefined && (page.kind === 'link' || page.kind === 'support')) return unread('the record does not say whether it opens', OPEN_PAGE)
  if (gone(page.status)) return { ...result, verdict: `broken, it answered ${page.status}`, next: 'Correct or remove the link.' }
  if ((page.status ?? 200) !== 200) return unread(`it answered ${page.status}`, OPEN_PAGE)
  if (!needs.length) return { ...result, verdict: 'may go live, it depends on no channel' }
  if (!page.says) return unread('the record does not say what it claims', 'Note whether it calls the product available or coming.')
  if (page.says === 'available' && missing.length) {
    const next = missing.some((j) => j.live === false) ? 'Take the claim back until the public page offers the install.' : `Read the public page of ${names} first. Add no such claim before that.`
    return { ...result, verdict: `blocked, ${names} is not shown to be public`, next }
  }
  if (page.says === 'coming' && !missing.length) return { ...result, verdict: 'look again, its channel is public now', next: 'Make a fresh install, then update it.' }
  const { version } = needs[0]
  if (page.version && version && order(page.version, version) !== 0) return { ...result, verdict: `look again, it names ${page.version} and ${version} is public`, next: 'Correct the version or the picture.' }
  return { ...result, verdict: 'agrees' }
}

export function reconcile(record) {
  const channels = record.channels.map((channel) => judgeChannel(channel, record))
  return { channels, pages: (record.pages ?? []).map((page) => judgePage(page, channels, record)) }
}

const line = (...cells) => `| ${cells.map((text) => String(text).replace(/\s+/g, ' ').replaceAll('|', '\\|')).join(' | ')} |`
const pageLine = (p) => `- ${p.page.what}: ${p.verdict}.${p.next ? ` Next (${p.page.owner ?? 'site owner'}): ${p.next}` : ''}`

export function render(record, { channels, pages }) {
  const out = [`# Release reconciliation: ${record.project ?? 'no name'}, ${day(record.asOf)}`]
  const open = []
  for (const { channel, rows, live, version, found, unsure, board, status } of channels) {
    const title = channel.name ?? channel.id
    const own = pages.filter((p) => p.page.needs.includes(channel.id))
    const wrong = own.filter((p) => p.next)
    const unread = []
    out.push('', `## ${title}`, '')
    if (live) out.push(`Public: ${version ?? 'yes, the page names no version'}.`)
    else if (live === false) out.push(`Public: no, the page answered ${status} and offers no install.`)
    else out.push('Public: unverified. A source version, a receipt, a dashboard or another channel does not prove it.')
    if (board.state === 'in review') out.push('', 'In review: submit nothing, and change nothing of the item.')
    if (board.rollout < 100) out.push('', `Rollout at ${board.rollout}%: people can have another version than the page names.`)
    out.push('', line('What', 'Value', 'Read at', 'Read on'), '|---|---|---|---|')
    const show = (r) => {
      if (r.ok) return out.push(line(r.name, r.value, r.from, r.read))
      out.push(line(r.name, `unverified: ${r.why}`, `to check (${r.owner}): ${r.step}`, ''))
      unread.push({ ...r, name: `${title}, ${r.name}` })
    }
    for (const r of [rows.source, rows.build, rows.artifact, ...rows.receipts, rows.dashboard, rows.public]) show(r)
    for (const { name, kinds } of [LINKS, DOCS]) {
      const some = own.filter((p) => kinds.includes(p.page.kind))
      if (!some.length) show({ name, ...NO_PAGES })
      for (const p of some) out.push(line(name, `${p.page.what}: ${p.verdict}`, p.from ?? '', p.read ?? ''))
    }
    for (const r of [rows.monitor, ...unsure]) show(r)
    out.push('', 'Discrepancies:', '')
    out.push(...found.map((f) => `- ${f.text} Next (${f.owner}): ${f.next}`), ...wrong.map(pageLine))
    if (!found.length && !wrong.length) out.push('- none among the facts that were read')
    const first = found[0] ?? (wrong[0] && { owner: wrong[0].page.owner ?? 'site owner', next: wrong[0].next })
      ?? (board.state === 'in review' ? { owner: 'the store', next: 'Wait for the review.' } : null)
    const check = rows.public.ok ? unread[0] : rows.public
    out.push('', `Next safe action (${(first ?? check)?.owner ?? 'nobody'}): ${first?.next ?? check?.step ?? 'Nothing to do.'}`)
    open.push(...unread)
  }
  const free = pages.filter((p) => !p.page.needs.length)
  if (free.length) out.push('', '## Depends on no channel', '', ...free.map(pageLine))
  open.push(...pages.filter((p) => p.open).map((p) => p.open))
  const count = channels.flatMap((c) => c.found).length + pages.filter((p) => p.next).length
  out.push('', '## Unverified', '')
  if (open.length) out.push(line('What', 'Why', 'Who', 'Step that would check it'), '|---|---|---|---|', ...open.map((r) => line(r.name, r.why, r.owner, r.step)))
  out.push('', `Discrepancies: ${count}. Unverified: ${open.length}.`)
  return { text: out.join('\n'), count }
}

function stop(message) {
  console.error(`reconcile: ${message}`)
  process.exit(2)
}

// By its real path: a skill folder is often a link, and then this must not end with 0 without a word.
if (process.argv[1] && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href) {
  const [file, more] = process.argv.slice(2)
  if (!file || more) stop('usage: node reconcile.mjs <record.json>')
  let record
  try { record = JSON.parse(readFileSync(file, 'utf8')) } catch (error) { stop(`${file}: ${error.message}`) }
  const wrong = problems(record)
  if (wrong.length) stop(`the record cannot be judged:\n- ${wrong.join('\n- ')}`)
  const { text, count } = render(record, reconcile(record))
  console.log(text)
  process.exitCode = count ? 1 : 0
}
