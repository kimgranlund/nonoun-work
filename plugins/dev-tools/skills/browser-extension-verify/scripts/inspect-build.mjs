// Generated copy of plugins/dev-tools/skills/chrome-extension/scripts/inspect-build.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
import './node-version.mjs';
// Inspect a stable unpacked build, without executing extension code. Use the same directory for the browser run.
import { createHash } from 'node:crypto'
import { existsSync, lstatSync, readdirSync, readFileSync, realpathSync } from 'node:fs'
import { join, posix, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

function check(ok, message) {
  if (!ok) throw new Error(message)
}

function inventory(root) {
  const files = []
  function visit(dir) {
    for (const item of readdirSync(join(root, dir), { withFileTypes: true })) {
      const path = posix.join(dir, item.name)
      check(!item.isSymbolicLink(), `Symlink in build: ${path}`)
      check(!/^(?:\.git|\.env(?:\..*)?|id_(?:rsa|dsa|ecdsa|ed25519))$|\.(?:pem|key|p12|pfx|ppk)$/i.test(item.name),
        `Remove possible credentials or repository metadata: ${path}`)
      if (item.isDirectory()) visit(path)
      else {
        check(item.isFile(), `Unexpected file type: ${path}`)
        files.push(path)
      }
    }
  }
  visit('')
  return new Set(files.sort())
}

function array(value = []) {
  check(Array.isArray(value), 'Expected an array in manifest.json')
  return value
}

function strings(value) {
  check(array(value).every(v => typeof v === 'string' && v.trim()), 'Expected nonempty strings in manifest array')
  return value ?? []
}

function object(value) {
  check(value && typeof value === 'object' && !Array.isArray(value), 'Expected an object in manifest.json')
  return value
}

function entries(m, files, warnings) {
  // Look up references only in the inventory. Never pass a manifest value to the filesystem.
  function local(value, resource = false) {
    check(typeof value === 'string', 'Expected a local file path')
    const path = decodeURIComponent(value.split(/[?#]/, 1)[0]).replace(/^\//, '')
    check(path && !/^\/|[\\:\0]/.test(path) && !path.split('/').includes('..'), 'Invalid or escaping local path')
    const name = posix.normalize(path)
    if (resource && name.includes('*')) {
      warnings.add('Review wildcard web-accessible resources and their matches. Globs are not expanded.')
    } else check(files.has(name), `Missing local file: ${name}`)
  }
  for (const icon of Object.values(object(m.icons ?? {}))) local(icon)
  const action = object(m.action ?? {})
  if (typeof action.default_icon === 'string') local(action.default_icon)
  else for (const icon of Object.values(object(action.default_icon ?? {}))) local(icon)
  if (m.background !== undefined) local(m.background?.service_worker)
  if (m.side_panel !== undefined) local(m.side_panel?.default_path)
  if (m.options_ui !== undefined) local(m.options_ui?.page)
  for (const page of [action.default_popup, m.options_page, m.devtools_page, m.storage?.managed_schema])
    if (page !== undefined) local(page)
  for (const page of Object.values(object(m.chrome_url_overrides ?? {}))) local(page)
  for (const page of strings(m.sandbox?.pages)) local(page)
  for (const rule of array(m.declarative_net_request?.rule_resources)) local(rule?.path)
  if (m.default_locale !== undefined) local(`_locales/${m.default_locale}/messages.json`)

  const matches = new Set()
  for (const script of array(m.content_scripts)) {
    const paths = [...strings(object(script).js), ...strings(script.css)]
    check(paths.length && strings(script.matches).length, 'Each content script needs matches and JS or CSS')
    for (const path of paths) local(path)
    for (const match of script.matches) matches.add(match)
  }
  for (const group of array(m.web_accessible_resources)) {
    check(strings(object(group).resources).length, 'Missing web-accessible resources')
    for (const path of group.resources) local(path, true)
  }
  return [...matches]
}

export function inspectBuild(dir) {
  const root = resolve(dir)
  check(lstatSync(root).isDirectory(), 'Expected an unpacked directory, not a file or symlink')
  check(readdirSync(root).includes('manifest.json'), 'Missing manifest.json at the build root')
  const files = inventory(root)
  check(files.has('manifest.json'), 'Expected manifest.json to be a file')
  const manifest = readFileSync(join(root, 'manifest.json'))
  // Parser errors can contain fragments of private input. Also protect callers importing inspectBuild().
  let m
  try { m = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(manifest)) }
  catch { throw new Error('Invalid manifest.json') }
  check(m?.manifest_version === 3, 'Expected manifest_version 3')
  check(typeof m.name === 'string' && m.name.trim(), 'Missing extension name')
  // https://developer.chrome.com/docs/extensions/reference/manifest/version
  const parts = typeof m.version === 'string' ? m.version.split('.') : []
  check(parts.length <= 4 && parts.some(Number) && parts.every(v => /^(0|[1-9]\d{0,4})$/.test(v) && +v <= 65535),
    'Invalid Chrome extension version')

  const warnings = new Set()
  const report = { name: m.name, version: m.version, manifest_version: m.manifest_version }
  for (const key of ['permissions', 'optional_permissions', 'host_permissions', 'optional_host_permissions'])
    report[key] = strings(m[key])
  report.content_script_matches = entries(m, files, warnings)
  const patterns = [...report.host_permissions, ...report.optional_host_permissions, ...report.content_script_matches]
  if (patterns.some(p => p === '<all_urls>' || /:\/\/\*(?:\/|$)/.test(p))) warnings.add('Review broad host access.')
  if (/localhost|127\.0\.0\.1|\[::1\]/i.test(JSON.stringify(m))) warnings.add('Review loopback references in manifest.json.')
  if (m.key || m.update_url) warnings.add('Confirm the intended extension identity and update channel.')

  const hash = createHash('sha256')
  for (const file of files) {
    const bytes = file === 'manifest.json' ? manifest : readFileSync(join(root, file))
    check(!/-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----/.test(bytes.toString('latin1')), `Possible private key in ${file}`)
    if (/(^|\/)(\.DS_Store|Thumbs\.db|desktop\.ini|__MACOSX|\._[^/]+)(\/|$)/i.test(file))
      warnings.add(`Review OS metadata in the build: ${file}`)
    if (file.endsWith('.map')) warnings.add('Confirm source maps are intended for distribution.')
    // NUL cannot appear in a filename. Prefix the raw content with its byte length to frame each record.
    hash.update(file).update('\0').update(String(bytes.length)).update('\0').update(bytes)
  }
  return { ...report, fileCount: files.size, treeSha256: hash.digest('hex'), warnings: [...warnings],
    limits: 'Static checks of selected manifest entries only. Imports, runtime behavior, other secrets and store approval remain unverified.' }
}

// A skill may itself be installed via a symlink. Older Node releases lack import.meta.main.
const entry = process.argv[1]
if (import.meta.main ?? (entry && existsSync(entry) && import.meta.url === pathToFileURL(realpathSync(entry)).href)) {
  try {
    check(process.argv.length === 3 && process.argv[2], 'Usage: node scripts/inspect-build.mjs <unpacked-dir>')
    console.log(JSON.stringify(inspectBuild(process.argv[2]), null, 2))
  } catch (error) {
    console.error(JSON.stringify({ error: error.code || error.message }))
    process.exitCode = 1
  }
}
