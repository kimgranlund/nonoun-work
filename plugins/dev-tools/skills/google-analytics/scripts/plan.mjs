// The event plan: what a project measures, why, and how to try it. Both scripts read it here.
import { readFileSync } from 'node:fs'

const text = (v) => typeof v === 'string' && v.trim() !== ''
const texts = (v) => Array.isArray(v) && v.every(text)
const some = (v) => texts(v) && v.length > 0
const nothingOr = (is) => (v) => v === null || is(v)

// key: [what it must be, how to say it]
const PLAN = {
  site: [(v) => text(v) && URL.canParse(v) && v.endsWith('/'), 'the full address of the site, with a / at the end'],
  pages: [some, 'a list of pages, relative to the site ("./" is the start page)'],
  measurementId: [nothingOr((v) => text(v) && /^G-[A-Z0-9]+$/.test(v)), 'a G- ID, or null when the project has none'],
  consent: [nothingOr((v) => typeof v === 'object' && !Array.isArray(v)), 'an object, or null when the site asks nothing'],
  questions: [Array.isArray, 'a list'],
  events: [Array.isArray, 'a list'],
}
const CONSENT = {
  accept: [some, 'the selectors to press to accept, in order'],
  decline: [some, 'the selectors to press to decline, in order'],
  withdraw: [some, 'the selectors to press to withdraw later, in order'],
  cookieDomain: [text, 'the domain of the cookies (a leading dot means: every host below it)'],
  cookiePath: [text, 'the path of the cookies'],
}
const QUESTION = {
  question: [text, 'what somebody wants to know'],
  metric: [text, 'the number that answers it'],
  events: [some, 'the events behind that number'],
  decision: [text, 'what changes when the number is high or low'],
}
const EVENT = {
  name: [text, 'the event name'],
  trigger: [text, 'what the visitor does'],
  params: [texts, 'the parameters it may carry, [] for none'],
  steps: [(v) => some(v) && v.every((s) => /^\S+ \S/.test(s)), 'how to try it: "click <selector>" or "<DOM event> <selector>"'],
}

function shape(value, keys, where, wrong) {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return wrong.push(`${where}: must be an object`)
  for (const key of Object.keys(value)) if (!(key in keys)) wrong.push(`${where}: "${key}" is not a key of the plan`)
  for (const [key, [is, say]] of Object.entries(keys)) if (!is(value[key])) wrong.push(`${where}: "${key}" must be ${say}`)
}

export function checkPlan(plan) {
  const wrong = []
  shape(plan, PLAN, 'plan', wrong)
  if (wrong.length) return wrong
  if (plan.consent) shape(plan.consent, CONSENT, 'consent', wrong)
  plan.questions.forEach((q, i) => shape(q, QUESTION, `question ${i + 1}`, wrong))
  plan.events.forEach((e, i) => shape(e, EVENT, `event ${i + 1}`, wrong))
  for (const page of plan.pages) if (!inside(plan.site, page)) wrong.push(`plan: the page "${page}" is outside the site`)
  const names = plan.events.map((e) => e?.name)
  for (const name of new Set(names.filter((n, i) => names.indexOf(n) !== i))) wrong.push(`plan: the event "${name}" is listed twice`)
  return wrong
}

export const inside = (site, page) => URL.canParse(page, site) && new URL(page, site).href.startsWith(site)

export function readPlan(file) {
  const wrong = []
  let plan
  try { plan = JSON.parse(readFileSync(file, 'utf8')) } catch (e) { wrong.push(`${file}: ${e.message}`) }
  if (!wrong.length) wrong.push(...checkPlan(plan))
  if (wrong.length) stop(wrong.join('\n'))
  return plan
}

// 0: nothing found. 1: findings. 2: could not judge.
export function stop(message) {
  console.error(message)
  process.exit(2)
}

// Google's rules for names, read on 2026-12-28:
// https://support.google.com/analytics/answer/13316687 (names) and /9267744 (lengths).
export const GOOGLE_NAMES = ['ad_impression', 'app_remove', 'app_store_refund', 'app_store_subscription_cancel',
  'app_store_subscription_renew', 'click', 'error', 'file_download', 'first_open', 'first_visit', 'form_start',
  'form_submit', 'in_app_purchase', 'page_view', 'scroll', 'session_start', 'user_engagement', 'view_complete',
  'video_progress', 'video_start', 'view_search_results']

export function nameProblem(name) {
  if (GOOGLE_NAMES.includes(name)) return 'is a name Google uses itself, so its own events and yours can mix in one row'
  if (!/^\p{L}[\p{L}\p{N}_]*$/u.test(name)) return 'must start with a letter and hold only letters, digits and _'
  if (name.length > 40) return 'is longer than 40 characters, so Google drops it'
  return null
}
