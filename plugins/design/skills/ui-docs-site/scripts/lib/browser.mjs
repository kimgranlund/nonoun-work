// Finds Playwright in the project (or beside this skill) and starts Chromium. CHROME_PATH names a browser to use.
import { createRequire } from 'node:module';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { extname } from 'node:path';
export async function launch() {
  let pw; for (const base of [process.cwd(), ...(process.env.PLAYWRIGHT_FROM ? [process.env.PLAYWRIGHT_FROM] : [])]) for (const name of ['playwright', 'playwright-core', '@playwright/test']) { if (pw) break; try { pw = await import(pathToFileURL(createRequire(join(base, 'x.js')).resolve(name)).href); } catch { /* try the next */ } }
  if (!pw) { console.error('NOT RUN: Playwright is not installed here. Run this in a project that has it (npm install -D playwright), or set PLAYWRIGHT_FROM to one.'); process.exit(3); }
  const chromium = pw.chromium ?? pw.default.chromium;
  for (const o of [process.env.CHROME_PATH && { executablePath: process.env.CHROME_PATH }, { channel: 'chrome' }, {}].filter(Boolean)) try { return await chromium.launch(o); } catch { /* try the next */ }
  console.error('NOT RUN: no browser started. Run "npx playwright install chromium", or set CHROME_PATH.'); process.exit(3);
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
