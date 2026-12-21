// Drives a browser, Chromium unless told otherwise, for scripts/verify-kit.py: reads one JSON job from stdin, prints one JSON result per page.
//
//   job:    { playwright: <project folder>, engine: chromium|firefox|webkit, pages: [{ html, routes: { "kit/": <folder>, … }, steps: [step, …] }] }
//   result: [{ results: [one per step], errors: [page errors], blocked: [urls outside the routes] }]
//
// Every request is answered from `routes` or aborted, so nothing leaves the machine. `at` is a JavaScript expression
// that gives an element. Steps:
//   { eval }  { hover: at }  { click: at }  { tabTo: at }  { down: key }  { up: key }  { away: true }
//   { ax: at }   the computed role and name of the element, from the browser's accessibility tree
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const job = JSON.parse(fs.readFileSync(0, 'utf8'));
const engines = createRequire(path.join(path.resolve(job.playwright), 'package.json'))('playwright');
const HOST = 'http://kit.test/';
const TYPES = { '.css': 'text/css', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml' };

const browser = await engines[job.engine ?? 'chromium'].launch();
const out = [];
try {
  for (const spec of job.pages) {
    const context = await browser.newContext({ reducedMotion: 'reduce', colorScheme: 'light', viewport: { width: 1200, height: 1600 } });
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    const errors = [], blocked = [], results = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.route('**/*', (route) => {
      const url = route.request().url();
      const rel = url.startsWith(HOST) ? decodeURIComponent(url.slice(HOST.length).split(/[?#]/)[0]) : null;
      if (rel === '') return route.fulfill({ contentType: 'text/html', body: spec.html });
      const prefix = rel === null ? undefined : Object.keys(spec.routes).find((p) => rel.startsWith(p));
      const file = prefix && path.join(spec.routes[prefix], rel.slice(prefix.length));
      if (file && fs.existsSync(file)) return route.fulfill({ contentType: TYPES[path.extname(file)] ?? 'text/plain', body: fs.readFileSync(file) });
      blocked.push(url);
      return route.abort();
    });
    const element = async (at) => {
      const handle = (await page.evaluateHandle(at)).asElement();
      if (!handle) throw new Error(`no element for ${at}`);
      return handle;
    };
    const centre = async (at) => {
      const box = await (await element(at)).boundingBox();
      if (!box) throw new Error(`no box for ${at}`);
      return [box.x + box.width / 2, box.y + box.height / 2];
    };
    try {
      await page.goto(HOST, { waitUntil: 'load' });
      for (const step of spec.steps) {
        let value = null;
        if (step.eval) value = await page.evaluate(step.eval);
        else if (step.hover) await page.mouse.move(...await centre(step.hover));
        else if (step.click) await page.mouse.click(...await centre(step.click));
        else if (step.away) await page.mouse.move(0, 0);
        else if (step.down) await page.keyboard.down(step.down);
        else if (step.up) await page.keyboard.up(step.up);
        else if (step.tabTo) {
          const target = await element(step.tabTo);
          for (let i = 0; i < 50 && !value; i++) { await page.keyboard.press('Tab'); value = await target.evaluate((el) => el === document.activeElement); }
        } else if (step.ax) {
          const cdp = await context.newCDPSession(page);
          const { result } = await cdp.send('Runtime.evaluate', { expression: step.ax });
          const { nodes } = await cdp.send('Accessibility.getPartialAXTree', { objectId: result.objectId, fetchRelatives: false });
          value = { role: nodes[0]?.role?.value ?? '', name: nodes[0]?.name?.value ?? '' };
        }
        results.push(value ?? null);
      }
    } catch (error) { errors.push(String(error.message).split('\n')[0]); }
    out.push({ results, errors, blocked });
    await context.close();
  }
} finally { await browser.close(); }
process.stdout.write(JSON.stringify(out));
