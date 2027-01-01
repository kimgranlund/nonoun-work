import './node-version.mjs';
// Bounded reference lookup. Only read files that ship inside references/.
import { checkDecisions } from './decisions.mjs'
import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('../references/', import.meta.url))

function inventory(prefix = '') {
  return readdirSync(join(root, prefix), { withFileTypes: true }).flatMap(entry => {
    const name = prefix + entry.name
    if (entry.isDirectory()) return inventory(name + '/')
    return entry.isFile() && /\.(md|json)$/.test(name) ? [name] : []
  })
}

function section(text, terms) {
  const parts = text.trim().split(/(?=^##? )/m)
  const headings = parts.map(part => part.split('\n', 1)[0].replace(/^#+ /, ''))
  if (!terms.length) return headings.join('\n')
  const query = terms.join(' ').toLowerCase()
  const hits = headings.flatMap((name, i) => name.toLowerCase().includes(query) ? [i] : [])
  const exact = hits.find(i => headings[i].toLowerCase() === query)
  if (exact !== undefined) return parts[exact].trim()
  if (hits.length === 1) return parts[hits[0]].trim()
  throw new Error('Choose one heading:\n' + headings.join('\n'))
}

function keys(value) {
  if (value === null || typeof value !== 'object') throw new Error('No keys on a scalar value')
  if (Array.isArray(value)) return value.map((item, i) => item?.id ?? i)
  return Object.keys(value)
}

function record(value, path) {
  const list = !path.length || path.at(-1) === '--list'
  for (const key of list ? path.slice(0, -1) : path) {
    if (!value || typeof value !== 'object') throw new Error('Path continues beyond a value')
    const options = keys(value)
    const index = options.findIndex(option => String(option) === key)
    if (index < 0) throw new Error('Choose a key or ID: ' + options.join(', '))
    value = value[Array.isArray(value) ? index : key]
  }
  return list ? keys(value).join('\n') : JSON.stringify(value, null, 2)
}

function read([name, ...terms]) {
  const files = inventory().sort()
  if (!name) return files.join('\n')
  const file = files.includes(name) ? name : name + '.md'
  if (!files.includes(file)) throw new Error('Choose a reference:\n' + files.join('\n'))
  const text = readFileSync(join(root, file), 'utf8')
  if (file.endsWith('.md')) return section(text, terms)
  const data = JSON.parse(text)
  if (data?.entryTemplate || data?.reviews) checkDecisions(data)
  return record(data, terms)
}

try {
  console.log(read(process.argv.slice(2)))
} catch (error) {
  console.error(error.message)
  process.exitCode = 1
}
