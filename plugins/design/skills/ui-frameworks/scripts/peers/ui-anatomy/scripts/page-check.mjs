// Generated copy of plugins/design/skills/ui-anatomy/scripts/page-check.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// Opens a page in each named state, and runs the rules of page-rules.mjs on it. check-page.mjs is its command line.
import { createRequire } from 'node:module'
import { existsSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { RULES, keep, reader, look, focusIn, focusAfter } from './page-rules.mjs'

/** A wrong argument, or no browser: the check could not start. The command line exits 2. */
export class CannotRun extends Error {}

const STEPS = ['click', 'focus', 'press', 'fill', 'eval', 'wait']

/** Playwright from a project folder. */
export function playwrightFrom(project) {
  const dir = resolve(project), load = createRequire(join(dir, 'package.json'))
  for (const id of ['playwright', 'playwright-core']) { try { return load(id) } catch { /* try the next one */ } }
  throw new CannotRun(`no Playwright in ${dir}`)
}

export async function launch(playwright, engine) {
  if (!['chromium', 'firefox', 'webkit'].includes(engine)) throw new CannotRun(`no engine "${engine}": chromium, firefox or webkit`)
  try { return await playwright[engine].launch() } catch (error) { throw new CannotRun(`no ${engine} to run: ${error.message.split('\n')[0]}`) }
}

/** A URL as it is, or the URL of a file. */
export function address(target) {
  if (/^(https?|file|data):/.test(target)) return target
  if (!existsSync(target)) throw new CannotRun(`no file ${target}`)
  return pathToFileURL(resolve(target)).href
}

/** The names in a comma-separated list of rules. */
export function ruleNames(list) {
  const names = list.split(',')
  for (const name of names) if (!Object.hasOwn(RULES, name)) throw new CannotRun(`no rule "${name}": ${Object.keys(RULES).join(', ')}`)
  return names
}

/** Refuses a list of states that would be read in part. */
export function checkStates(states) {
  const fail = (why) => { throw new CannotRun(`states: ${why}`) }
  const keys = (what, object, allowed) => { for (const key of Object.keys(object)) if (!allowed.includes(key)) fail(`${what} has the unknown key "${key}"; known: ${allowed.join(', ')}`) }
  const steps = (what, list) => {
    if (!Array.isArray(list)) fail(`${what} needs "do", a list of steps`)
    for (const step of list) {
      keys(`a step of ${what}`, step, [...STEPS, 'text'])
      if (STEPS.filter((name) => typeof step[name] === 'string').length !== 1) fail(`a step of ${what} needs exactly one of ${STEPS.join(', ')}, with a string`)
    }
  }
  if (!Array.isArray(states)) fail('the file holds no list')
  for (const state of states) {
    if (!state.name) fail('a state has no "name"')
    if (!state.shows) fail(`"${state.name}" needs "shows", a selector that is visible once the state is open`)
    keys(`"${state.name}"`, state, ['name', 'do', 'shows', 'redraw'])
    steps(`"${state.name}"`, state.do)
    if (!state.redraw) continue
    keys(`the redraw of "${state.name}"`, state.redraw, ['group', 'focus', 'do'])
    for (const key of ['group', 'focus']) if (!state.redraw[key]) fail(`the redraw of "${state.name}" needs "${key}", a selector`)
    steps(`the redraw of "${state.name}"`, state.redraw.do)
  }
  return states
}

/**
 * Opens the page as loaded and in each state, every time on a fresh load, and calls `see(page, state, { one, run })`.
 * `one` finds the one element a selector names, `run` runs steps. Returns the failures: a state that did not open, or
 * an error in `see`.
 */
export async function visit(browser, { url, states = [], timeout = 5000 }, see) {
  const failures = []
  for (const state of [{ name: 'as loaded', do: [] }, ...states]) {
    const context = await browser.newContext()
    try {
      const page = await context.newPage()
      page.setDefaultTimeout(timeout)
      await page.addInitScript(keep)
      await page.addInitScript(reader)
      let response
      try { response = await page.goto(url, { waitUntil: 'load', timeout: 30000 }) } catch (error) { throw new CannotRun(`the page did not load: ${error.message.split('\n')[0]}`) }
      if (response && !response.ok()) throw new CannotRun(`the page did not load: HTTP ${response.status()}`)

      /** the one element a selector names; none or several stop the state */
      const one = async (selector) => {
        const found = page.locator(selector)
        await found.first().waitFor({ state: 'attached' }).catch(() => {})
        const n = await found.count()
        if (n !== 1) throw new Error(`"${selector}" finds ${n || 'no'} element${n > 1 ? 's' : ''}`)
        return found
      }
      const visible = (selector) => page.locator(selector).first().waitFor({ state: 'visible' }).catch(() => { throw new Error(`"${selector}" finds no visible element`) })
      const run = async (steps) => {
        for (const step of steps) {
          if (step.click) await (await one(step.click)).click()
          else if (step.focus) await (await one(step.focus)).focus()
          else if (step.press) await page.keyboard.press(step.press)
          else if (step.fill) await (await one(step.fill)).fill(step.text ?? '')
          else if (step.eval) await page.evaluate(step.eval)
          else await visible(step.wait)
        }
      }
      try {
        await run(state.do)
        if (state.shows) await visible(state.shows)
        await see(page, state, { one, run })
      } catch (error) { failures.push(`state "${state.name}": ${error.message.split('\n')[0]}`) }
    } finally { await context.close() }
  }
  return failures
}

/**
 * Runs the rules on the page as loaded and in each state.
 * Returns { looked: [state names], failures: [text], counts: { rule: n }, findings: [{ ..., states }], leftOut: [rules] }.
 */
export async function checkPage(browser, { url, states, rules = Object.keys(RULES), timeout }) {
  const looked = [], counts = Object.fromEntries(rules.map((rule) => [rule, 0])), findings = new Map()
  const add = (state, list) => {
    for (const found of list) {
      const key = JSON.stringify([found.rule, found.element, found.is])
      if (!findings.has(key)) findings.set(key, { ...found, states: [] })
      findings.get(key).states.push(state)
    }
  }
  const failures = await visit(browser, { url, states, timeout }, async (page, state, { one, run }) => {
    const seen = await page.evaluate(look, rules)
    for (const [rule, n] of Object.entries(seen.counts)) counts[rule] += n
    add(state.name, seen.findings)
    looked.push(state.name)
    if (state.redraw && rules.includes('focus-redraw')) {
      const { group, focus } = state.redraw
      const target = await (await one(focus)).elementHandle()
      if (!await page.evaluate(focusIn, [await (await one(group)).elementHandle(), target])) throw new Error(`redraw: "${focus}" does not take focus`)
      await run(state.redraw.do)
      const now = page.locator(group)
      const after = await page.evaluate(focusAfter, await now.count() ? await now.first().elementHandle() : null)
      if (!after.drawn) throw new Error(`redraw: nothing in "${group}" changed`)
      counts['focus-redraw']++
      if (!after.held) add(state.name, [{ kind: 'finding', rule: 'focus-redraw', element: group, html: 'the group named in the redraw', is: `focus was on ${focus} and is on ${after.now} after the redraw`, expected: 'focus stays on an element of the group: update it in place, or move focus on purpose', source: 'https://html.spec.whatwg.org/multipage/webappapis.html#event-loop-processing-model' }])
    }
  })
  for (const rule of rules) if (!counts[rule]) failures.push(`rule ${rule}: found no element; it needs ${RULES[rule]}`)
  return { looked, failures, counts, findings: [...findings.values()], leftOut: Object.keys(RULES).filter((rule) => !rules.includes(rule)) }
}
