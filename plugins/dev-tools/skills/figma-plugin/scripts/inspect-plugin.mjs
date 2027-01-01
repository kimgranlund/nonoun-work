import './node-version.mjs';
// Static inspection of a stable plugin folder. Never run build commands or plugin code.
// https://developers.figma.com/docs/plugins/manifest/
import { createHash } from 'node:crypto'
import { lstatSync, readFileSync } from 'node:fs'
import { basename, dirname, join, resolve } from 'node:path'

function check(ok, message) {
  if (!ok) throw new Error(message)
}

const text = value => typeof value === 'string' && value.trim().length > 0
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value)

function strings(field, value, required = false) {
  if (!required && value === undefined) return []
  check(Array.isArray(value) && value.every(text) && (!required || value.length),
    `Check the list of strings in ${field}`)
  return value
}

function readEntry(root, field, path, entries) {
  check(text(path) && !path.startsWith('/') && !/[\\:\0]/.test(path) && !path.split('/').includes('..'),
    `Expected a relative local file inside the plugin folder for ${field}`)
  // Walk each component so a symlinked directory cannot redirect a regular file.
  let file = root
  const parts = path.split('/')
  for (const [index, part] of parts.entries()) {
    file = join(file, part)
    const stat = lstatSync(file, { throwIfNoEntry: false })
    check(stat, `Missing ${field} file. Check the path and rebuild if generated.`)
    check(!stat.isSymbolicLink(), `Replace the symlink in ${field} with a local file or directory`)
    check(index === parts.length - 1 ? stat.isFile() : stat.isDirectory(), `Expected a regular file for ${field}`)
  }
  const bytes = readFileSync(file)
  entries.push({ field, path, sha256: createHash('sha256').update(bytes).digest('hex') })
  return bytes
}

function networkReport(access, warnings) {
  if (access === undefined) {
    warnings.push('No networkAccess declared. Review required domains and use ["none"] for an offline plugin.')
    return null
  }
  check(object(access), 'Expected a networkAccess object')
  const allowedDomains = strings('allowedDomains', access.allowedDomains, true)
  const devAllowedDomains = strings('devAllowedDomains', access.devAllowedDomains)
  if (allowedDomains.some(domain => domain.includes('*')))
    warnings.push('Review broad network access. Narrow allowedDomains to required hosts and paths.')
  const local = allowedDomains.some(domain => /^(?:\w+:\/\/)?(?:localhost|127\.0\.0\.1|\[::1\])(?:[:/]|$)/i.test(domain))
  if (local) warnings.push('Move development servers out of allowedDomains into devAllowedDomains.')
  if ((local || allowedDomains.includes('*')) && !text(access.reasoning))
    warnings.push('Supply networkAccess.reasoning for wildcard "*" or local server access in allowedDomains.')
  if (devAllowedDomains.length) warnings.push('Retest without development-only access from devAllowedDomains.')
  return { allowedDomains, devAllowedDomains }
}

function inspect(path, expectedId) {
  const root = dirname(resolve(path))
  check(basename(path) === 'manifest.json', 'Provide the plugin manifest.json file')
  check(lstatSync(root).isDirectory(), 'Expected a plugin directory without a symlink at its root')
  const entries = []
  const bytes = readEntry(root, 'manifest', 'manifest.json', entries)
  let m
  try { m = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes)) }
  catch { throw new Error('Invalid UTF-8 or JSON in manifest.json') }
  check(object(m) && text(m.name) && text(m.api), 'Expected a manifest object with a name and api version')
  check(m.id === undefined || text(m.id), 'Expected a string id')
  check(expectedId === undefined || expectedId === m.id, 'Plugin id does not match --expect-id')
  check(m.documentAccess === undefined || text(m.documentAccess), 'Expected a string documentAccess')
  const editorType = strings('editorType', m.editorType, true)
  const permissions = strings('permissions', m.permissions)
  const capabilities = strings('capabilities', m.capabilities)
  for (const flag of ['enableProposedApi', 'enablePrivatePluginApi'])
    check(m[flag] === undefined || typeof m[flag] === 'boolean', `Expected a boolean for ${flag}`)

  readEntry(root, 'main', m.main, entries)
  if (typeof m.ui === 'string') readEntry(root, 'ui', m.ui, entries)
  else if (m.ui !== undefined) {
    check(object(m.ui), 'Expected ui to be a path or an object of named paths')
    for (const [key, path] of Object.entries(m.ui)) readEntry(root, `ui.${key}`, path, entries)
  }

  const warnings = []
  if (!m.id || !/^[1-9]\d*$/.test(m.id))
    warnings.push('Missing or possible placeholder id. Verify the Figma-assigned id before publishing.')
  if (m.documentAccess !== 'dynamic-page')
    warnings.push('New plugins require documentAccess "dynamic-page". Check page loading and asynchronous APIs.')
  if (m.enableProposedApi) warnings.push('Remove development-only enableProposedApi before publishing.')
  if (m.enablePrivatePluginApi) warnings.push('Confirm this is a private plugin before using enablePrivatePluginApi.')
  const hasBuildCommand = m.build !== undefined
  if (hasBuildCommand) warnings.push('Review the manifest build command before loading. Recheck files after building.')
  const networkAccess = networkReport(m.networkAccess, warnings)
  return {
    name: m.name, id: m.id ?? null, api: m.api, editorType, documentAccess: m.documentAccess ?? null,
    permissions, capabilities, networkAccess, hasBuildCommand,
    enableProposedApi: m.enableProposedApi ?? false, enablePrivatePluginApi: m.enablePrivatePluginApi ?? false,
    entries, warnings,
    limits: 'Only manifest.json and declared main/ui bytes hashed. Other files, registration and Figma behavior remain unverified.',
  }
}

try {
  const args = process.argv.slice(2)
  check(args[0] && (args.length === 1 || (args.length === 3 && args[1] === '--expect-id' && text(args[2]))),
    'Usage: node scripts/inspect-plugin.mjs <path/to/manifest.json> [--expect-id <id>]')
  console.log(JSON.stringify(inspect(args[0], args[2]), null, 2))
} catch (error) {
  console.error(JSON.stringify({ error: error.code || error.message }))
  process.exitCode = 1
}
