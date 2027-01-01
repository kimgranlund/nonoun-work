#!/usr/bin/env node
import './node-version.mjs';
// Presses every control of a page, by pointer and by keyboard, and reports those where nothing happens.
//
//   node press.mjs <address or list.json> [...] [options]
//
//   --playwright <folder>   a project with Playwright 1.49 or later (default: the current folder)
//   --engine <name>         chromium (default), firefox or webkit
//   --width <px>            the width of the page (default 1280)
//   --mark <selector>       what marks an illustration in the page (default [data-illustration])
//   --wait <ms>             how long to wait for a reaction (default 1000)
//   --timeout <ms>          how long to wait for one step (default 5000); one visit gets ten times that
//
// How it finds controls, the output and the limits: references/press.md. The list is the one drift.mjs reads.
// Exit 0: no control was found dead or refusing. 1: nothing changed, a refusal, or a control or page that was not tried.
// 2: a wrong argument or list, no Playwright, no browser, or a crash.
import { readFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { launch, one, steps, within } from './drift-browser.mjs';
import { plan, Refused } from './drift-core.mjs';
import { attempts, elementAt, exitCode, moved, reaction, report, shape, verdict } from './press-core.mjs';
import { inPage } from './press-page.mjs';
import { openProxy } from './press-proxy.mjs';

const USAGE =
  'usage: node press.mjs <address or list.json> [...] [--playwright <folder>] [--engine chromium|firefox|webkit]\n' +
  '       [--width <px>] [--mark <selector>] [--wait <ms>] [--timeout <ms>]';
const refuse = (why) => {
  throw new Refused(why);
};
const OUT = 'NOT blocked, the server was asked';
const LOCAL = 'WebKit does not hold back everything on a local address: a download, or what a worker sends, may reach the server. Chromium and Firefox stop it.';
const pause = (ms) => new Promise((done) => setTimeout(done, ms));

// Firefox does not let a request for a file be stopped. So a file is served under a name that only this browser knows.
const FILES = 'http://guide.localhost';
// WebRTC sends past a proxy, unless the browser is started like this. WebKit has no such option.
const START = {
  chromium: { args: ['--force-webrtc-ip-handling-policy=disable_non_proxied_udp'] },
  firefox: { firefoxUserPrefs: { 'media.peerconnection.ice.proxy_only': true } },
};
// WebKit sends some requests to these past every proxy, in a form that a server may not understand. So there it gets none.
const LOCALS = ['localhost', '127.0.0.1', '[::1]'];
const isBare = (engine, { url }) => engine === 'webkit' && LOCALS.includes(new URL(url).hostname);
const served = (url) => (url.startsWith('file:') ? FILES + url.slice('file://'.length) : url);

/** The pages to open: { address, url, before, selectors }. A list gives the guide's pages and its controls there. */
async function pagesOf(args) {
  const pages = new Map();
  for (const arg of args) {
    if (!arg.endsWith('.json')) {
      const url = new URL(arg, pathToFileURL(process.cwd() + '/')).href;
      pages.set(url, { address: arg, url, before: {}, selectors: [] });
      continue;
    }
    let list;
    try {
      list = JSON.parse(readFileSync(arg));
    } catch (error) {
      refuse(`the list: ${error.message}`);
    }
    for (const { control, guide } of await plan(list, dirname(arg))) {
      if (guide.notOpened) refuse(`the list: ${control}: guide: ${guide.notOpened}`);
      const before = { do: guide.before.do, shows: guide.before.shows };
      const key = JSON.stringify([guide.url, before]);
      const page = pages.get(key) ?? { address: guide.url, url: guide.url, before, selectors: new Set() };
      page.selectors.add(guide.selector);
      pages.set(key, page);
    }
  }
  return [...pages.values()];
}

const read = async (page) => ({ ...(await page.evaluate(() => window.__press.read())), tree: await page.locator('body').ariaSnapshot() });
const differs = (a, b, noise) => moved(a.places, b.places, noise.places).length || moved(a.scrolled, b.scrolled).length;

/** Reads until three readings in a row are equal, so that a script or a transition has come to its end. */
async function settled(page, noise, timeout) {
  let before = await read(page);
  let equal = 0;
  for (let left = timeout / 100; left > 0; left--) {
    await pause(100);
    const now = await read(page);
    equal = differs(before, now, noise) ? 0 : equal + 1;
    if (equal === 2) return now;
    before = now;
  }
  throw Error(`it still changes after ${timeout} ms`);
}

/** Opens the page afresh and hands it to `work`. After `block()` nothing leaves the page, and each try is an event. */
async function visit(browser, place, noise, { width, mark, timeout }, work) {
  const events = [];
  const asked = [];
  const open = { events, asked, hosts: [] };
  let blocked = false;
  const event = (text, end = ' (blocked)') => blocked && events.push(text + end);
  const ask = (request) => {
    asked.push(request);
    if (blocked && !noise.requests.includes(request)) event(`asks for ${request}`);
  };
  const request = (method, url) => ask(`${method} ${url.split('?')[0]}`);
  const reach = (host) => {
    const connection = `a connection to ${host}`;
    if (!blocked) asked.push(connection);
    // A request to an http address comes with its address, and is never one of these.
    else if (noise.requests.some((known) => known.includes(host) && !known.includes(' http:'))) open.unsure = `or a request to ${host}, which cannot be told from those that the page makes by itself`;
    else open.hosts.push(`asks for ${connection} (blocked)`);
  };
  const proxy = await openProxy(request, reach);
  const engine = browser.browserType().name();
  const bypass = isBare(engine, place) ? LOCALS.join() : undefined;
  let context;
  try {
    context = await browser.newContext({ viewport: { width, height: 900 }, proxy: { server: proxy.address, bypass } });
    await context.route('**/*', async (route) => {
      const url = route.request().url();
      request(route.request().method(), url);
      if (blocked) return route.abort('aborted');
      if (!url.startsWith(FILES)) return route.continue();
      return route.fulfill({ path: fileURLToPath(url.replace(FILES, 'file://').split(/[?#]/)[0]) }).catch(() => route.fulfill({ status: 404, body: 'no such file' }));
    });
    await context.routeWebSocket(/.*/, (socket) => {
      ask(`a connection to ${socket.url().split('?')[0]}`);
      if (blocked) return;
      const server = socket.connectToServer();
      socket.onMessage((message) => (blocked ? event('sends a message') : server.send(message)));
    });
    await context.exposeBinding('__pressFar', (_, text) => event(text, ''));
    await context.addInitScript(inPage, { mark, engine });
    context.on('page', (opened) => {
      event('opens a window', '');
      // The browser tells this too late to stop it, and also when the request was refused. What the page made itself was asked of nobody.
      opened.on('download', (download) => {
        const made = download.url().startsWith('blob:');
        if (made) event(`downloads ${download.suggestedFilename()}`, ', which the page made itself');
        else event(`downloads ${download.url()}`, proxy.held(download.url()) ? undefined : ` (${OUT})`);
      });
    });
    const page = await context.newPage();
    page.setDefaultTimeout(timeout);
    page.on('close', () => event('closes the page', ''));
    page.on('filechooser', () => event('opens a file dialog'));
    page.on('dialog', async (dialog) => {
      await dialog.dismiss();
      event(`shows a message: ${dialog.message()}`, '');
    });
    const response = await page.goto(served(place.url), { timeout: timeout * 10 });
    if (response?.status() >= 400) throw Error(`HTTP ${response.status()}`);
    // WebKit goes straight to an address of this machine. What the page's own request did tells it, not a list of addresses.
    if (place.url.startsWith('http') && !proxy.saw(response.url())) place.past = true;
    return await within(
      timeout * 10,
      (async () => {
        await steps(page, place.before);
        // A page that keeps a request open never gets there.
        await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});
        const block = async () => {
          await page.evaluate(() => window.__press.arm());
          blocked = true;
          proxy.block();
        };
        return await work(Object.assign(open, { page, block }));
      })(),
    );
  } finally {
    await context?.close();
    proxy.close();
  }
}

/** The controls of a page, and what the page does while nobody touches it. */
async function survey({ page, asked }, { selectors }) {
  const missing = [];
  const extra = [];
  for (const selector of selectors)
    try {
      extra.push(await (await one(page, selector)).elementHandle());
    } catch (error) {
      missing.push(error.message);
    }
  const found = await page.evaluate((elements) => window.__press.list(elements), extra);
  const noise = { places: [] };
  const loaded = asked.length;
  const first = await read(page);
  const words = new Set();
  for (const end = Date.now() + 2500; Date.now() < end; await pause(100)) {
    const now = await read(page);
    for (const place of moved(first.places, now.places, noise.places)) {
      noise.places.push(place);
      words.add(elementAt(first, now, place));
    }
    noise.tree ||= now.tree !== first.tree;
    noise.shape ||= shape(now.tree) !== shape(first.tree);
  }
  noise.requests = asked.slice(loaded);
  if (noise.tree) words.add('the accessibility tree');
  for (const request of noise.requests) words.add(request);
  const tree = noise.shape
    ? 'the accessibility tree was not compared, because it changes without a press'
    : noise.tree && 'names and texts of the accessibility tree were not compared, because some change without a press';
  return { ...found, missing, noise, words: [...words], tree };
}

/** Watches the page after one attempt until something happens or the time is up. */
async function watch({ page, events, hosts }, before, noise, attempt, wait) {
  for (const end = Date.now() + wait; ; await pause(50)) {
    if (events.length) return events[0];
    const now = await read(page);
    const what = now.events[0] ?? reaction(before, now, noise, attempt);
    // The request behind a connection may still be reported by its full address, so the host alone comes last.
    if (what || Date.now() > end) return what ?? hosts[0];
  }
}

async function press(open, control, how, noise, { wait, timeout }) {
  const { page, block } = open;
  if (!(await page.evaluate((same) => window.__press.take(same), control))) throw Error('it was not there when the page was opened again');
  let spot;
  if (how === 'pointer') {
    spot = await page.evaluate(() => window.__press.aim());
    if (!spot) return { why: 'out of sight' };
    await page.mouse.move(spot.x, spot.y);
  } else if (!(await page.evaluate(() => window.__press.focus()))) return { why: 'it does not take the focus' };
  // What the pointer or the focus alone does is read before the press.
  const before = await settled(page, noise, timeout);
  const over = spot && (await page.evaluate((s) => window.__press.over(s), spot));
  if (over) return { why: `the pointer meets ${over}` };
  await block();
  for (const attempt of attempts(control, how)) {
    // Firefox lets a page close itself.
    const closed = (error) => {
      if (!page.isClosed()) throw error;
    };
    if (how === 'keyboard') await page.keyboard.press(attempt).catch(closed);
    else {
      await page.mouse.move(spot.x, spot.y);
      await page.mouse.down();
      if (attempt !== 'click') await page.mouse.move(spot.x + (attempt === 'drag right' ? 40 : -40), spot.y);
      await page.mouse.up();
    }
    const what = (await watch(open, before, noise, attempt, wait).catch(closed)) ?? open.events[0];
    if (what) {
      // Something may have got out as well. That is never left unsaid.
      await pause(300);
      const all = [...new Set([what, ...open.events.filter((text) => text.includes(OUT))])].join('; ');
      return { reacted: how === 'keyboard' ? `${attempt}: ${all}` : all };
    }
  }
  return { why: open.unsure };
}

const said = (error) => error.message.split('\n')[0];
async function tryPage(browsers, place, options) {
  // One that crashed would take every control that is left.
  const alive = async (i) => (browsers[i].isConnected() ? browsers[i] : (browsers[i] = await options.start()));
  let page;
  try {
    page = await visit(await alive(0), place, {}, options, (open) => survey(open, place));
  } catch (error) {
    return { address: place.address, results: [{ control: 'the page', class: 'not tried', why: said(error) }] };
  }
  const { noise } = page;
  const results = page.missing.map((why) => ({ control: 'a control of the list', class: 'not tried', why }));
  if (!page.controls.length) results.push({ control: 'the page', class: 'not tried', why: 'no control found' });
  const trial = async (lane, work) => visit(await alive(lane), place, noise, options, work).catch((error) => ({ failed: said(error) }));
  const tryOne = async (lane, control, i) => {
    const tries = {};
    for (const how of ['pointer', 'keyboard']) tries[how] = await trial(lane, (open) => press(open, control, how, noise, options));
    // On a page of its own, where neither the pointer nor the focus is on the control.
    const look =
      control.says &&
      (await trial(lane, async ({ page: fresh }) => {
        await fresh.evaluate((same) => window.__press.take(same), control);
        return { looksSame: await fresh.evaluate(() => window.__press.looksSame()) };
      }));
    return Object.entries(tries).map(([how, tried]) => {
      const [label, why] = verdict(control, { ...look, ...tried });
      return { control: `${i + 1}. ${control.role} "${control.name}" ${control.tag}`, how, class: label, why };
    });
  };
  const tried = [];
  const waiting = page.controls.entries();
  const run = async (_, lane) => {
    for (const [i, control] of waiting) tried[i] = await tryOne(lane, control, i);
  };
  await Promise.all(browsers.map(run));
  results.push(...tried.flat());
  return { address: place.address, results, hidden: page.hidden, frames: page.frames, noise: page.words, tree: page.tree };
}

async function main() {
  let parsed;
  try {
    parsed = parseArgs({
      allowPositionals: true,
      options: {
        playwright: { type: 'string', default: '.' },
        engine: { type: 'string', default: 'chromium' },
        width: { type: 'string', default: '1280' },
        mark: { type: 'string', default: '[data-illustration]' },
        wait: { type: 'string', default: '1000' },
        timeout: { type: 'string', default: '5000' },
      },
    });
  } catch (error) {
    refuse(error.message);
  }
  const { values, positionals } = parsed;
  if (!positionals.length) refuse('give an address or a list');
  for (const name of ['width', 'wait', 'timeout']) if (!(values[name] > 0)) refuse(`--${name} "${values[name]}" is no number above 0`);
  if (!['chromium', 'firefox', 'webkit'].includes(values.engine)) refuse(`no engine "${values.engine}"`);
  const pages = await pagesOf(positionals);
  const options = { mark: values.mark, width: Number(values.width), wait: Number(values.wait), timeout: Number(values.timeout), start: () => launch(values.playwright, values.engine, START[values.engine]) };
  // Four at once, each in a browser of its own: Firefox gives the focus to one page at a time.
  const browsers = [];
  try {
    while (browsers.length < 4) browsers.push(await options.start());
    const tried = [];
    for (const place of pages) tried.push(await tryPage(browsers, place, options));
    const head = [`${values.engine} ${browsers[0].version()}`];
    if (pages.some(({ past }) => past)) head.push(LOCAL);
    console.log([...head, ...report(tried, options)].join('\n').replaceAll(FILES, 'file://'));
    return exitCode(tried);
  } finally {
    await Promise.all(browsers.map((browser) => browser.close()));
  }
}

process.exitCode = await main().catch((error) => {
  console.error(error instanceof Refused ? `${error.message}\n${USAGE}` : error);
  return 2;
});
