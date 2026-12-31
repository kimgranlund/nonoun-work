// An explicit project or browser is the only one to try.
import { createRequire } from 'node:module';
import { extname, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { existsSync, readFileSync, statSync } from 'node:fs';

async function findChromium(project) {
  const require = createRequire(resolve('x.js'));
  for (const name of ['playwright', 'playwright-core', '@playwright/test']) {
    // A bare package name can also resolve in a parent project or on NODE_PATH.
    const target = project === undefined ? name : resolve(project, 'node_modules', name);
    try {
      const pw = await import(pathToFileURL(require.resolve(target)).href);
      const chromium = pw.chromium ?? pw.default?.chromium;
      if (typeof chromium?.launch === 'function') return chromium;
    } catch { /* try the next package */ }
  }
}

function notRun(reason) {
  console.error(`NOT RUN: ${reason}`);
  process.exit(3);
}

export async function launch() {
  const { PLAYWRIGHT_FROM: project, CHROME_PATH: executablePath } = process.env;
  const chromium = project !== '' && await findChromium(project);
  if (!chromium) {
    if (project !== undefined) notRun('PLAYWRIGHT_FROM does not name a project with Playwright.');
    notRun('Playwright is not installed here. Run this in a project that has it (npm install -D playwright), or set PLAYWRIGHT_FROM to one.');
  }
  if (executablePath !== undefined) {
    if (executablePath) try { return await chromium.launch({ executablePath }); } catch { /* report below */ }
    notRun('The browser named by CHROME_PATH did not start.');
  }
  for (const options of [{ channel: 'chrome' }, {}]) {
    try { return await chromium.launch(options); } catch { /* try the next browser */ }
  }
  notRun('No browser started. Run "npx playwright install chromium", or set CHROME_PATH.');
}
const TYPES = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.woff': 'font/woff', '.md': 'text/markdown' };
/** Serves addresses from folders, so a page can be tested against a local build: [['https://cdn.example/kit@1/', '/path/to/kit']]. What no folder has is noted, and refused unless `open`. */
export const serve = (maps, { missing, open }) => async (route) => {
  const url = route.request().url().split(/[?#]/)[0];
  for (const [prefix, folder] of maps) if (url.startsWith(prefix)) { const f = join(folder, decodeURIComponent(url.slice(prefix.length))); if (existsSync(f) && statSync(f).isFile()) return route.fulfill({ body: readFileSync(f), contentType: TYPES[extname(f)] ?? 'application/octet-stream', headers: { 'access-control-allow-origin': '*' } }); }
  if (url.startsWith('data:') || url.startsWith('blob:')) return route.continue();
  if (open) return route.continue();
  missing.add(url); return route.abort();
};
/** Reads --name value flags; a name in `many` may come more than once. */
export const flags = (argv, many = [], bare = []) => { const o = { _: [] }; for (let i = 0; i < argv.length; i++) { const m = /^--(.+)/.exec(argv[i]); if (!m) o._.push(argv[i]); else if (bare.includes(m[1])) o[m[1]] = true; else if (many.includes(m[1])) (o[m[1]] ??= []).push(argv[++i]); else o[m[1]] = argv[++i]; } return o; };
export const mapsOf = (list = []) => list.map((x) => { const i = x.lastIndexOf('='); return [x.slice(0, i), x.slice(i + 1)]; });
