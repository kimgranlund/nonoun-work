#!/usr/bin/env node
// Compares named controls in a guide and in a running product, state by state, and lists copies in the guide.
//
//   node drift.mjs <list.json> [options]
//   node drift.mjs --pair '<guide address> <selector> => <product address> <selector>' [--pair ...] [options]
//
//   --playwright <folder>   a project with Playwright 1.49 or later (default: the current folder)
//   --engine <name>         chromium (default), firefox or webkit
//   --timeout <ms>          how long to wait for one step (default 5000); one state gets ten times that
//   --json                  print the result as JSON; a difference in it, with a "reason" added, is an accepted difference
//   --states, --themes, --viewports <a,b>   with --pair only
//
// The list, the output and the limits: references/drift.md.
// Exit 0: every state opened and nothing differs that is not accepted. 1: a difference, a state that did not open, or an
// accepted difference that no longer applies. 2: a wrong argument or list, no Playwright or no browser.
import { existsSync, readFileSync, realpathSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { copies } from './drift-copies.mjs';
import { exitCode, fromPairs, judge, plan, Refused, report } from './drift-core.mjs';

const USAGE =
  "usage: node drift.mjs <list.json> | --pair '<guide address> <selector> => <product address> <selector>' (up to 5)\n" +
  '       [--playwright <folder>] [--engine chromium|firefox|webkit] [--timeout <ms>] [--json]\n' +
  '       with --pair also [--states <a,b>] [--themes <a,b>] [--viewports <a,b>]';
const refuse = (why) => {
  throw new Refused(why);
};

const PROPERTIES = [
  ...['color', 'background-color', 'background-image', 'border-color', 'border-width', 'border-style', 'border-radius'],
  ...['outline-color', 'outline-style', 'outline-width', 'outline-offset', 'box-shadow', 'text-shadow', 'opacity'],
  ...['filter', 'backdrop-filter', 'fill', 'stroke', 'text-decoration-line', 'padding'],
  ...['font-family', 'font-size', 'font-weight', 'font-style', 'letter-spacing', 'line-height', 'text-transform'],
];
// What the browser has to say about the control once a built-in state is open.
const HOLDS = {
  rest: ':not(:hover, :active, :focus-within)',
  hover: ':hover',
  focus: ':focus-within',
  pressed: ':active',
};

// Runs in the page.
function look(el, { properties, holds, set }) {
  for (const animation of el.getAnimations({ subtree: true }))
    if (animation.effect.getComputedTiming().endTime !== Infinity) animation.finish();
  const paint = (colour) => {
    const canvas = document.createElement('canvas').getContext('2d');
    canvas.fillStyle = colour;
    canvas.fillRect(0, 0, 1, 1);
    return canvas.getImageData(0, 0, 1, 1).data.join();
  };
  const styles = {};
  const pixels = {};
  const read = (pseudo) => {
    const style = getComputedStyle(el, pseudo);
    const of = (name) => style.getPropertyValue(name);
    if (pseudo) {
      styles[pseudo] = ['none', 'normal'].includes(of('content')) ? 'none' : of('content');
      if (styles[pseudo] === 'none') return;
    }
    for (const name of [...properties, ...(pseudo ? ['width', 'height'] : [])]) {
      const at = pseudo ? `${pseudo} ${name}` : name;
      const hidden =
        (name === 'border-color' && of('border-width') === '0px') ||
        (/^outline-(color|width|offset)$/.test(name) && of('outline-style') === 'none');
      styles[at] = hidden ? 'not shown' : of(name);
      if (CSS.supports('color', styles[at])) pixels[at] = paint(styles[at]);
    }
  };
  for (const pseudo of [null, '::before', '::after']) read(pseudo);
  const { width, height } = el.getBoundingClientRect();
  const lost = Object.entries(set).find(([name, value]) =>
    name === 'class'
      ? !document.documentElement.classList.contains(value)
      : document.documentElement.getAttribute(name) !== value,
  );
  return {
    width,
    height,
    styles,
    pixels,
    inside: el.querySelectorAll('*').length,
    text: el.innerText?.replace(/\s+/g, ' '), // an SVG element has none
    problem: lost
      ? `the page did not keep ${lost[0]}="${lost[1]}" on its root element`
      : !el.matches(holds)
        ? 'the control did not take this state'
        : undefined,
  };
}

async function one(page, selector) {
  const found = page.locator(selector);
  await found
    .first()
    .waitFor({ state: 'visible' })
    .catch(() => {});
  const count = await found.count();
  if (count !== 1) throw Error(`"${selector}" finds ${count} elements`);
  if (!(await found.isVisible())) throw Error(`"${selector}" is not visible`);
  return found;
}
async function steps(page, { do: list = [], shows }) {
  for (const step of list) {
    if (step.click) await (await one(page, step.click)).click();
    else if (step.hover) await (await one(page, step.hover)).hover();
    else if (step.fill) await (await one(page, step.fill)).fill(step.text ?? '');
    else if (step.press) await page.keyboard.press(step.press);
    else throw Error(`no step ${JSON.stringify(step)}: click, hover, fill or press`);
  }
  if (shows) await one(page, shows);
}

// Reads until two readings in a row are equal, so that a script or a transition has come to its end.
async function settled(page, control, wanted, timeout) {
  const end = Date.now() + timeout;
  for (let before; ; ) {
    const now = await control.evaluate(look, wanted);
    if (JSON.stringify(now) === before) return now;
    if (Date.now() > end) throw Error(`it still changes after ${timeout} ms`);
    before = JSON.stringify(now);
    await page.waitForTimeout(50);
  }
}

// One side of one run, on a page of its own. Nothing is clicked for a built-in state, and "pressed" is never released.
async function open(browser, side, viewport, timeout) {
  if (side.notOpened) throw Error(side.notOpened);
  const context = await browser.newContext({
    viewport: { width: viewport, height: 900 },
    colorScheme: side.theme.colorScheme,
  });
  try {
    const page = await context.newPage();
    page.setDefaultTimeout(timeout);
    const response = await page.goto(side.url, { timeout: 30000 });
    if (response && response.status() >= 400) throw Error(`HTTP ${response.status()} at ${side.url}`);
    return await within(timeout * 10, reach(page, side, timeout));
  } finally {
    await context.close();
  }
}

// A page that is stuck in a script answers nothing, and the calls that read it have no limit of their own.
function within(ms, work) {
  let timer;
  const late = new Promise((_, no) => {
    timer = setTimeout(() => no(Error(`the page gave no answer in ${ms} ms`)), ms);
  });
  return Promise.race([work, late]).finally(() => clearTimeout(timer));
}

async function reach(page, side, timeout) {
  await page.evaluate((set) => {
    for (const [name, value] of Object.entries(set))
      if (name === 'class') document.documentElement.classList.add(value);
      else document.documentElement.setAttribute(name, value);
  }, side.theme.set);
  await steps(page, side.before);
  const { act } = side.way;
  if (!act) await steps(page, side.way);
  const control = await one(page, side.selector);
  if (act) await page.evaluate(() => document.activeElement?.blur());
  if (act === 'hover' || act === 'pressed') await control.hover();
  if (act === 'pressed') await page.mouse.down();
  if (act === 'focus') {
    await page.keyboard.press('Shift'); // after a click, browsers show the focus ring only once a key was used
    await control.focus();
  }
  const wanted = { properties: PROPERTIES, holds: HOLDS[act] ?? '*', set: side.theme.set };
  const { text, problem, ...reading } = await settled(page, control, wanted, timeout);
  if (problem) throw Error(problem);
  const [named] = (await control.ariaSnapshot()).split('\n');
  return { ...reading, content: { text, 'role and name': named.replace(/^- /, '') } };
}

/** Opens every run of the plan on both sides. A side that does not open leaves `notOpened` on the run. */
export async function visit(browser, runs, timeout = 5000) {
  const seen = [];
  for (const run of runs) {
    const [guide, product] = await Promise.allSettled(
      [run.guide, run.product].map((side) => open(browser, side, run.viewport, timeout)),
    );
    const why = [
      ['guide', guide],
      ['product', product],
    ]
      .filter(([, side]) => side.status === 'rejected')
      .map(([host, side]) => `${host}: ${side.reason.message.split('\n')[0]}`);
    seen.push({ ...run, guide: guide.value, product: product.value, ...(why.length && { notOpened: why.join('; ') }) });
  }
  return seen;
}

async function launch(folder, engine) {
  const load = createRequire(join(resolve(folder), 'package.json'));
  for (const id of ['playwright', 'playwright-core', '@playwright/test']) {
    let playwright;
    try {
      playwright = load(id);
    } catch {
      continue;
    }
    return playwright[engine].launch().catch((error) => refuse(`${engine} does not start: ${error.message.split('\n')[0]}`));
  }
  return refuse(`no Playwright in ${resolve(folder)}: run this in the project that has it, or name its folder with --playwright`);
}

async function main(args) {
  const text = { type: 'string' };
  const axes = { states: text, themes: text, viewports: text };
  let parsed;
  try {
    parsed = parseArgs({
      args,
      allowPositionals: true,
      options: {
        ...axes,
        pair: { type: 'string', multiple: true },
        playwright: { type: 'string', default: '.' },
        engine: { type: 'string', default: 'chromium' },
        timeout: { type: 'string', default: '5000' },
        json: { type: 'boolean' },
      },
    });
  } catch (error) {
    refuse(error.message);
  }
  const { values, positionals } = parsed;
  if (positionals.length !== (values.pair ? 0 : 1)) refuse('give one list, or pairs');
  const given = Object.keys(axes).filter((key) => values[key]);
  if (given.length && !values.pair) refuse(`--${given[0]} goes with --pair; a list names its own`);
  if (!(Number(values.timeout) > 0)) refuse(`--timeout "${values.timeout}" is no number of milliseconds`);
  if (!['chromium', 'firefox', 'webkit'].includes(values.engine)) refuse(`no engine "${values.engine}"`);
  let list;
  if (values.pair) {
    const split = given.map((key) => [key, values[key].split(',').map((v) => (key === 'viewports' ? Number(v) : v))]);
    list = fromPairs(values.pair, Object.fromEntries(split));
  } else
    try {
      list = JSON.parse(readFileSync(positionals[0], 'utf8'));
    } catch (error) {
      refuse(`the list: ${error.message}`);
    }
  const folder = values.pair ? process.cwd() : dirname(resolve(positionals[0]));
  const runs = await plan(list, folder);
  const copied = list.copies && copies(list.copies, folder, refuse);
  const browser = await launch(values.playwright, values.engine);
  try {
    const seen = await visit(browser, runs, Number(values.timeout));
    const result = judge(seen, list.accepted);
    if (values.json) console.log(JSON.stringify({ ...result, copies: copied }, null, 2));
    else console.log([`${values.engine} ${browser.version()}`, ...report(seen, result, copied)].join('\n'));
    return exitCode(result);
  } finally {
    await browser.close();
  }
}

if (process.argv[1] && existsSync(process.argv[1]) && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href)
  process.exitCode = await main(process.argv.slice(2)).catch((error) => {
    if (!(error instanceof Refused)) throw error;
    console.error(`${error.message}\n${USAGE}`);
    return 2;
  });
