// Generated copy of plugins/design/skills/ui-anatomy/scripts/parts-page.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// What compare-record.mjs and draft-record.mjs share: reading their files, and looking at the parts on a page.
import { readFileSync } from 'node:fs'
import { CannotRun, address, checkStates, launch, playwrightFrom, visit } from './page-check.mjs'
import { describe, marked } from './page-parts.mjs'
import { mapProblems, problems } from './parts-record.mjs'

export function readJson(file) {
  try { return JSON.parse(readFileSync(file, 'utf8')) } catch (error) { throw new CannotRun(`${file}: ${error.message}`) }
}
const sound = (what, value, wrong) => { if (wrong.length) throw new CannotRun(`${what}: ${wrong.join('\n  ')}`); return value }
export const checkedRecord = (file) => { const record = readJson(file); return sound(file, record, problems(record)) }
export const checkedMap = (map, record) => sound('map', map, mapProblems(map, record))

/**
 * The parts on a page as loaded and in each state. `selectors` gets the names in data-part and returns
 * { part: selector }; `sources` are the states of the record. Returns { looks: [{ state, roots }], failures }.
 */
export async function partsOn(browser, options, selectors, sources = {}) {
  const looks = []
  const failures = await visit(browser, options, async (page, state) => {
    const parts = selectors(await page.evaluate(marked))
    const roots = await page.evaluate(describe, { selectors: parts, states: sources })
    if (!roots.length) throw new Error(`no element matches the root, ${parts.root}`)
    looks.push({ state: state.name, roots })
  })
  return { looks, failures }
}

/** The same for the arguments of a command. */
export async function lookAt(project, target, { selectors, sources, states, engine, timeout }) {
  if (!(Number(timeout) > 0)) throw new CannotRun(`--timeout "${timeout}" is no number of milliseconds`)
  const options = { url: address(target), timeout: Number(timeout), states: states && checkStates(readJson(states)) }
  const browser = await launch(playwrightFrom(project), engine)
  try { return await partsOn(browser, options, selectors, sources) } finally { await browser.close() }
}
