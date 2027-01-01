#!/usr/bin/env node
import './node-version.mjs';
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
// accepted difference that no longer applies. 2: a wrong argument or list, no Playwright, no browser, or a crash.
import { readFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { parseArgs } from 'node:util';
import { one, launch, steps, within } from './drift-browser.mjs';
import { journey } from './journey.mjs';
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
function look(el, { properties, holds, set, before }) {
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
  const read = (style, at, names) => {
    const of = (name) => style.getPropertyValue(name);
    for (const name of names) {
      const hidden =
        (name === 'border-color' && of('border-width') === '0px') ||
        (/outline-(color|width|offset)/.test(name) && of('outline-style') === 'none');
      const value = hidden ? 'not shown' : of(name);
      styles[at + name] = value;
      if (CSS.supports('color', value)) pixels[at + name] = paint(value);
    }
  };
  read(getComputedStyle(el), '', properties);
  for (const pseudo of ['::before', '::after']) {
    const style = getComputedStyle(el, pseudo);
    styles[pseudo] = style.content;
    if (style.content !== 'none') read(style, `${pseudo} `, [...properties, 'width', 'height']);
  }
  const box = el.getBoundingClientRect();
  // Playwright's hover follows a control that moves away. The place where the control was has to be on it still.
  const axes = [
    ['x', 'width'],
    ['y', 'height'],
  ];
  const away =
    before &&
    axes.some(([at, size]) => {
      const place = before[at] + before[size] / 2;
      return place < box[at] || place > box[at] + box[size];
    });
  const lost = Object.entries(set).find(([name, value]) =>
    name === 'class'
      ? !document.documentElement.classList.contains(value)
      : document.documentElement.getAttribute(name) !== value,
  );
  return {
    width: box.width,
    height: box.height,
    styles,
    pixels,
    inside: el.querySelectorAll('*').length,
    text: el.innerText?.replace(/\s+/g, ' '), // an SVG element has none
    problem: lost
      ? `the page did not keep ${lost[0]}="${lost[1]}" on its root element`
      : !el.matches(holds)
        ? 'the control did not take this state'
        : away
          ? 'the control moves away from the pointer'
          : undefined,
  };
}

// Only on request, in a disposable browser context. Let the browser resolve layers,
// specificity, importance and media conditions. Restore each candidate in the same task.
function gapSource(el) {
  const property = 'column-gap';
  const read = () => getComputedStyle(el).getPropertyValue(property);
  const marker = read() === '971px' ? '972px' : '971px';
  function test(style, origin) {
    const value = style.getPropertyValue(property);
    if (!value && !style.gap) return;
    const original = value ? property + ': ' + value : 'gap: ' + style.gap;
    const saved = style.cssText;
    const priority = style.getPropertyPriority(property);
    try {
      style.setProperty(property, marker, priority);
      if (read() === marker) return origin + ' { ' + original + (priority ? ' !important' : '') + ' }';
    } finally {
      style.cssText = saved;
    }
  }
  function scan(parent) {
    let rules;
    try { rules = parent.cssRules; } catch { return; } // cross-origin sheet
    for (const rule of rules ?? []) {
      // matches() would resolve :scope against the target and miss scoped or nested rules.
      if (rule.selectorText && rule.style) {
        const found = test(rule.style, rule.selectorText);
        if (found) return found;
      }
      const found = scan(rule.styleSheet ?? rule);
      if (found) return found;
    }
  }
  const inline = test(el.style, 'inline');
  if (inline) return inline;
  const root = el.getRootNode();
  for (const sheet of [...root.styleSheets, ...root.adoptedStyleSheets]) {
    const found = scan(sheet);
    if (found) return found;
  }
  return 'source unavailable';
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
    const response = await page.goto(side.url, { timeout: timeout * 10 });
    // Firefox gives no response for a file.
    if (response?.status() >= 400) throw Error(`HTTP ${response.status()} at ${side.url}`);
    return await within(timeout * 10, reach(page, side, timeout));
  } finally {
    await context.close();
  }
}

async function reach(page, side, timeout) {
  await page.evaluate((set) => {
    for (const [name, value] of Object.entries(set))
      if (name === 'class') document.documentElement.classList.add(value);
      else document.documentElement.setAttribute(name, value);
  }, side.theme.set);
  await steps(page, side.before);
  await page.evaluate(() => document.activeElement.blur());
  await steps(page, side.way);
  if (side.theme.rendered)
    await journey(page, 'pointer', [{ name: 'theme paint', rendered: side.theme.rendered, timeout }]);
  const { act } = side.way;
  const control = await one(page, side.selector);
  let before;
  if (act === 'hover' || act === 'pressed') {
    await control.scrollIntoViewIfNeeded();
    before = await control.boundingBox();
    await control.hover();
  }
  if (act === 'pressed') await page.mouse.down();
  // As from the keyboard: after a click, Firefox and WebKit show no focus ring for a plain focus().
  if (act === 'focus') await control.evaluate((el) => el.focus({ focusVisible: true }));
  const properties = side.traceGap ? [...PROPERTIES, 'column-gap'] : PROPERTIES;
  const wanted = { properties, holds: HOLDS[act] ?? '*', set: side.theme.set, before };
  const { text, problem, ...reading } = await settled(page, control, wanted, timeout);
  if (problem) throw Error(problem);
  const [named] = (await control.ariaSnapshot()).split('\n');
  if (side.traceGap) reading.gapSource = await control.evaluate(gapSource);
  return { ...reading, content: { text, 'role and name': named.replace('- ', '') } };
}

// Opens every run of the plan on both sides. `notOpened` says why a side did not open.
async function visit(browser, runs, timeout) {
  const seen = [];
  for (const run of runs) {
    const sides = {};
    const why = [];
    // One after the other: Firefox gives focus and the pressed state to one page at a time.
    for (const host of ['guide', 'product'])
      try {
        sides[host] = await open(browser, run[host], run.viewport, timeout);
      } catch (error) {
        why.push(`${host}: ${error.message.split('\n')[0]}`);
      }
    seen.push({ ...run, guide: sides.guide, product: sides.product, notOpened: why.join('; ') });
  }
  return seen;
}

async function main() {
  const text = { type: 'string' };
  const axes = { states: text, themes: text, viewports: text };
  let parsed;
  try {
    parsed = parseArgs({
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
  if (!(values.timeout > 0)) refuse(`--timeout "${values.timeout}" is no number of milliseconds`);
  if (!['chromium', 'firefox', 'webkit'].includes(values.engine)) refuse(`no engine "${values.engine}"`);
  let list;
  if (values.pair) {
    const split = given.map((key) => [key, values[key].split(',').map((v) => (key === 'viewports' ? Number(v) : v))]);
    list = fromPairs(values.pair, Object.fromEntries(split));
  } else
    try {
      list = JSON.parse(readFileSync(positionals[0]));
    } catch (error) {
      refuse(`the list: ${error.message}`);
    }
  const folder = values.pair ? process.cwd() : dirname(positionals[0]);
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

process.exitCode = await main().catch((error) => {
  console.error(error instanceof Refused ? `${error.message}\n${USAGE}` : error);
  return 2;
});
