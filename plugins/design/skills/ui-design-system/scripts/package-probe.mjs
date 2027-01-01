import './node-version.mjs';
// Packs the bundled guide from a commit, checks it in a browser below its real path, then breaks copies of the package.
//   node scripts/package-probe.mjs TRUSTED_PLAYWRIGHT_ENTRY [chromium|webkit|firefox]
// Each broken copy must give exactly the named problems, and each valid neighbor none. Needs git.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { appendFileSync, cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { basename, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { check, digest, launch, pack, serve } from './package.mjs';

const skill = fileURLToPath(new URL('../', import.meta.url));
const [entry, engine = 'chromium', ...extra] = process.argv.slice(2);
assert(
  entry && !extra.length && ['chromium', 'webkit', 'firefox'].includes(engine),
  'Usage: node scripts/package-probe.mjs TRUSTED_PLAYWRIGHT_ENTRY [chromium|webkit|firefox]',
);
const INDEX = 'guide/index.html';
const REPAIR = 'guide/component-repair.html';
const EXAMPLE = 'example/index.html';
const FAILED = EXAMPLE + '#compact.dark.failed';
const add = (html) => ['</main>', html + '</main>'];
// Another host. A check that lets a page reach it would hide a file the package lacks.
let reached = 0;
const elsewhere = createServer((request, response) => (reached++, response.end()));
await new Promise((done) => elsewhere.listen(0, '127.0.0.1', done));
const OTHER = `http://127.0.0.1:${elsewhere.address().port}/x.js`;

// [what is broken, expected problems, file, from, to]. The receipt takes the new digest, so only the named rule can
// see the change. An object in place of a file sets: drop (a file the server lacks), fallback (the host answers a miss
// with the index), old (serve the older package), raw (keep the old digest), receipt (a change to
// what is expected, or to the site).
const broken = [
  ['missing document, its fragment exists on the current page', ['missing-file: guide/absent.html'], INDEX, ...add('<a href="absent.html#workflows">x</a>')],
  ['asset with a path from the root', ['outside-prefix: /sheet.css'], REPAIR, 'href="sheet.css"', 'href="/sheet.css"'],
  ['HTML fallback in place of a stylesheet', ['html-fallback: guide/sheet.css'], { drop: 'guide/sheet.css', fallback: true }],
  ['HTML fallback in place of a listed page', ['html-fallback: ' + REPAIR], { drop: REPAIR, fallback: true }],
  ['HTML fallback for a linked page that was never packed', ['html-fallback: guide/absent.html'], { fallback: true }, INDEX, ...add('<a href="absent.html">x</a>')],
  ['stale build stamp', ['stale-revision: build.json'], 'build.json', /"[0-9a-f]{40}"/, `"${'0'.repeat(40)}"`],
  ['package of an older revision', ['changed-file: ' + INDEX, 'stale-revision: build.json'], { old: true }],
  ['listed file missing on the host, though no page links to it', ['missing-file: guide/sources.json'], { drop: 'guide/sources.json' }],
  ['page changed after packing', ['changed-file: ' + REPAIR], { raw: true }, REPAIR, 'Repair', 'Mend'],
  ['fragment exists on the linking page only', ['missing-fragment: guide/component-repair.html#workflows'], INDEX, ...add('<a href="component-repair.html#workflows">x</a>')],
  ['malformed escape that is no ID', ['missing-fragment: guide/index.html#50%'], INDEX, ...add('<a href="#50%">x</a>')],
  ['link to a file left out of the package', ['missing-file: example/system.json'], REPAIR, ...add('<a href="../example/system.json">x</a>')],
  ['link above the prefix', ['outside-prefix: /index.html'], REPAIR, ...add('<a href="/index.html">x</a>')],
  ['request to another host', ['outside-prefix: ' + OTHER], REPAIR, ...add(`<script src="${OTHER}"></script>`)],
  ['missing file that only a script requests', ['missing-file: guide/absent.svg'], REPAIR, ...add('<script>new Image().src = "absent.svg"</script>')],
  ['source link to a branch', ['source-revision: https://code.example/library/blob/main/assets/example/system.json'], REPAIR, /blob\/\w{40}(\/assets\/example\/system)/, 'blob/main$1'],
  ['state not restored', ['state-not-shown: ' + FAILED], EXAMPLE, 'location.hash.slice(1)', "''"],
  ['recovery set but not visible', ['state-not-shown: ' + FAILED], EXAMPLE, "$('recover').hidden = !recover;", ''],
  ['wrong message in the state', ['state-not-shown: ' + FAILED], EXAMPLE, 'The repair failed. The item is unchanged.', 'The repair failed.'],
  ['listed state that no page links to', ['missing-file: example/absent.html'], { receipt: (r) => (r.states['example/absent.html#x'] = { p: true }) }],
];
function pour(receipt, site, file, body) {
  writeFileSync(join(site, file), body);
  receipt.files[file] = digest(body);
}
const valid = [
  ['link to #top', INDEX, ...add('<a href="#top">x</a>')],
  ['link to a folder', REPAIR, ...add('<a href="./">x</a>')],
  ['named anchor', INDEX, ...add('<a name="old"></a><a href="#old">x</a>')],
  ['encoded fragment', INDEX, ...add('<p id="é">x</p><a href="#%C3%A9">x</a>')],
  ['malformed escape that is an ID', INDEX, ...add('<p id="50%">x</p><a href="#50%">x</a>')],
  ['target drawn shortly after the load', INDEX, ...add('<a href="#late">x</a><p>x</p><script>setTimeout(() => { document.querySelector("main > p").id = "late"; }, 200)</script>')],
  ['blob request', INDEX, ...add('<script>new Image().src = URL.createObjectURL(new Blob(["x"]))</script>')],
  ['link to a packed download', { receipt: (r, site) => pour(r, site, 'guide/all.zip', 'zip') }, INDEX, ...add('<a href="all.zip">x</a>')],
];

const scratch = mkdtempSync(join(tmpdir(), 'ui-design-system-package-'));
// The host that a fallback rule turns into one that never says 404.
async function withFallback(inner) {
  const { origin } = new URL(inner.base);
  const front = createServer(async (request, response) => {
    let r = await fetch(origin + request.url);
    if (r.status === 404) r = await fetch(inner.base + INDEX);
    response.writeHead(200, { 'content-type': r.headers.get('content-type') });
    response.end(Buffer.from(await r.arrayBuffer()));
  });
  await new Promise((done) => front.listen(0, '127.0.0.1', done));
  return {
    base: inner.base.replace(origin, 'http://127.0.0.1:' + front.address().port),
    close: () => new Promise((done) => (front.close(done), front.closeAllConnections())),
  };
}
let browser;
let n = 0;
async function attempt(packages, rest) {
  const options = typeof rest[0] === 'object' ? rest[0] : {};
  const [file, from, to] = typeof rest[0] === 'object' ? rest.slice(1) : rest;
  const receipt = structuredClone(packages.receipt);
  const site = join(scratch, 'copy-' + n++);
  cpSync(join(options.old ? packages.old : packages.current, 'site'), site, { recursive: true });
  if (file) {
    const before = readFileSync(join(site, file), 'utf8');
    const after = before.replace(from, to);
    assert.notEqual(after, before, 'This edit changed nothing: ' + file);
    writeFileSync(join(site, file), after);
    if (Object.hasOwn(receipt.files, file) && !options.raw) receipt.files[file] = digest(after);
  }
  if (options.drop) rmSync(join(site, options.drop));
  options.receipt?.(receipt, site);
  const server = await serve(site, receipt);
  const host = options.fallback ? await withFallback(server) : server;
  try {
    return await check(browser, receipt, host.base);
  } finally {
    if (host !== server) await host.close();
    await server.close();
  }
}

let failures = 0;
function line(ok, text) {
  if (!ok) failures++;
  console.log(ok ? text : 'FAIL ' + text);
}
try {
  const repo = join(scratch, 'repo');
  cpSync(skill, repo, { recursive: true, filter: (path) => basename(path) !== 'node_modules' });
  const git = (...args) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t.example', ...args], { cwd: repo, encoding: 'utf8' });
  git('init', '-q');
  git('add', '-A');
  git('commit', '-qm', 'one', '--no-verify');
  const plan = 'assets/example/guide-package.json';
  const packages = { old: join(scratch, 'old'), current: join(scratch, 'current') };
  pack(repo, 'HEAD', plan, packages.old);
  git('commit', '-qm', 'two', '--no-verify', '--allow-empty');
  // An uncommitted edit: a package built from the checkout would show it.
  appendFileSync(join(repo, 'assets/example/undo.html'), '<!-- not committed -->\n');
  packages.receipt = pack(repo, 'HEAD', plan, packages.current);
  browser = await launch(entry, engine);

  const record = await attempt(packages, []);
  line(!record.problems.length, 'ok   packaged preview ' + JSON.stringify(record));
  const committed = !readFileSync(join(packages.current, 'site/example/undo.html'), 'utf8').includes('not committed');
  line(committed, 'ok   built from the commit, not from the checkout');
  for (const [what, ...rest] of valid) {
    const { problems } = await attempt(packages, rest);
    line(!problems.length, `ok   ${what}${problems.map((p) => '\n     ' + p).join('')}`);
  }
  for (const [what, expected, ...rest] of broken) {
    const { problems } = await attempt(packages, rest);
    const named = problems.map((p) => p.split(': ').slice(0, 2).join(': ')).sort();
    // An older package differs in every page that prints its revision, so there the list only has to include these.
    const ok = rest[0].old ? expected.every((p) => named.includes(p)) : named.join('\n') === expected.join('\n');
    line(ok, `red  ${what}: ${problems.slice(0, 2).join(' | ') || 'no problem reported'}`);
  }
  line(!reached, `ok   the other host got ${reached} requests`);
  console.log(`${engine} ${browser.version()}: ${valid.length} valid neighbors, ${broken.length} broken copies, ${failures} failures`);
} finally {
  await browser?.close();
  elsewhere.close();
  elsewhere.closeAllConnections();
  rmSync(scratch, { recursive: true, force: true });
}
process.exitCode = failures ? 1 : 0;
