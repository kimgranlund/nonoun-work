import './node-version.mjs';
// Packs a guide from a named revision, then serves only its listed files below its real path and checks them there.
//   node scripts/package.mjs pack REPOSITORY REVISION PLAN_IN_REPOSITORY NEW_FOLDER
//   node scripts/package.mjs check PACKED_FOLDER TRUSTED_PLAYWRIGHT_ENTRY [chromium|webkit|firefox] [DEPLOYED_URL]
// pack runs the build command of the plan, so use it on a trusted repository. check reads the packed folder only: it
// needs no repository and no credentials. Neither publishes. NEW_FOLDER/site is what may be published,
// NEW_FOLDER/receipt.json stays inside. package-probe.mjs proves each rule on broken copies.
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { homedir, tmpdir } from 'node:os';
import { dirname, extname, join, resolve, sep } from 'node:path';
import { pathToFileURL } from 'node:url';

const STAMP = 'build.json';
const REVISION_PATH = '{revision}/{path}';
const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json',
  '.svg': 'image/svg+xml',
};
export const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');
const isPage = (path) => /\.html?$/.test(path);
const encode = (value) => JSON.stringify(value, null, 2) + '\n';
function requireThat(test, why) {
  if (!test) throw Error(why);
}
function decode(value) {
  try {
    return decodeURIComponent(value);
  } catch {
    return undefined;
  }
}
// The packed file a URL below the base names. A folder means its index.html.
function fileOf(url, base) {
  const path = decode(url.slice(base.length).split(/[?#]/)[0]);
  return path === '' || path?.endsWith('/') ? path + 'index.html' : path;
}

export function pack(repository, revision, planPath, folder) {
  // A hook sets GIT_DIR and GIT_INDEX_FILE for its own repository, which may be another one.
  const env = Object.fromEntries(Object.entries(process.env).filter(([name]) => !name.startsWith('GIT_')));
  const run = (cwd, command, args, more) => {
    const r = spawnSync(command, args, { cwd, env: { ...env, ...more }, encoding: 'utf8', maxBuffer: 2 ** 28 });
    requireThat(r.status === 0, `${command} ${args[0]} failed: ${r.error?.message ?? r.stderr.trim()}`);
    return r.stdout;
  };
  const root = realpathSync(run(repository, 'git', ['rev-parse', '--show-toplevel']).trim());
  const sha = run(root, 'git', ['rev-parse', '--verify', '--end-of-options', revision + '^{commit}']).trim();
  const scratch = realpathSync(mkdtempSync(join(tmpdir(), 'guide-package-')));
  try {
    // The committed files alone. The checkout, with its uncommitted edits, is never read.
    const tree = join(scratch, 'tree');
    const index = { GIT_INDEX_FILE: join(scratch, 'index') };
    run(root, 'git', ['read-tree', sha], index);
    run(root, 'git', ['checkout-index', '--all', '--prefix=' + tree + '/'], index);
    const tracked = run(root, 'git', ['ls-tree', '-r', '-z', '--name-only', sha]).split('\0').filter(Boolean);
    const { build, prefix, entry, source, files, states = {} } = JSON.parse(readFileSync(join(tree, planPath), 'utf8'));
    requireThat(/^\/(?:[\w.-]+\/)+$/.test(prefix), 'prefix must be a path below the root, such as /library/guide/');
    requireThat(source.startsWith('https://') && source.endsWith('/' + REVISION_PATH), 'source must be https://…/' + REVISION_PATH);
    requireThat(!files.includes(STAMP), STAMP + ' is written by pack');
    for (const path of [entry, ...Object.keys(states).map((link) => link.split('#')[0])])
      requireThat(files.includes(path), 'Not in files: ' + path);
    const output = join(scratch, 'output');
    mkdirSync(output);
    run(tree, build[0], [...build.slice(1), output, sha]);
    const home = homedir();
    const secrets = [scratch, root, ...(home === '/' ? [] : [home])];
    const bodies = files.map((path) => {
      const from = join(output, path);
      requireThat(existsSync(from), 'The build did not write ' + path);
      requireThat(realpathSync(from).startsWith(output + sep), 'Outside the build output: ' + path);
      const body = readFileSync(from);
      requireThat(!secrets.some((secret) => body.includes(secret)), 'A private path of this machine is in ' + path);
      return [path, body];
    });
    const receipt = {
      revision: sha,
      prefix,
      entry,
      source,
      states,
      files: Object.fromEntries(bodies.map(([path, body]) => [path, digest(body)])),
      tracked,
    };
    // Refuses an existing folder, so no file of an older build can stay behind.
    mkdirSync(folder);
    for (const [path, body] of [...bodies, [STAMP, encode({ revision: sha })]]) {
      mkdirSync(dirname(join(folder, 'site', path)), { recursive: true });
      writeFileSync(join(folder, 'site', path), body);
    }
    writeFileSync(join(folder, 'receipt.json'), encode(receipt));
    return receipt;
  } finally {
    rmSync(scratch, { recursive: true, force: true });
  }
}

// A static server on this machine for the listed files and the build stamp. Every other path is a 404.
export async function serve(site, { prefix, files }) {
  const server = createServer((request, response) => {
    const path = request.url.startsWith(prefix) ? fileOf(request.url, prefix) : undefined;
    const known = (path === STAMP || Object.hasOwn(files, path)) && existsSync(join(site, path));
    response.writeHead(known ? 200 : 404, {
      'content-type': known ? (TYPES[extname(path)] ?? 'application/octet-stream') : 'text/plain',
    });
    response.end(known ? readFileSync(join(site, path)) : 'Not found');
  });
  await new Promise((done) => server.listen(0, '127.0.0.1', done));
  return {
    base: `http://127.0.0.1:${server.address().port}${prefix}`,
    close: () => new Promise((done) => (server.close(done), server.closeAllConnections())),
  };
}

// Compares one answer with the packed file. Returns [code, detail], or undefined when the bytes are the packed ones.
export async function answer(url, base, files) {
  const path = fileOf(url, base);
  const response = await fetch(url);
  const body = digest(Buffer.from(await response.arrayBuffer()));
  if (!response.url.startsWith(base)) return ['outside-prefix', 'redirects to ' + response.url];
  if (response.status !== 200) return ['missing-file', 'HTTP ' + response.status];
  const listed = Object.hasOwn(files, path);
  if (listed && files[path] === body) return undefined;
  // A host that answers every miss with its start page also says 200, so a status alone proves nothing.
  const html = /^text\/html/.test(response.headers.get('content-type') ?? '');
  if (html && (!listed || !isPage(path) || Object.values(files).includes(body)))
    return ['html-fallback', 'HTTP 200 with an HTML page in place of this file'];
  return listed ? ['changed-file', 'not the packed bytes'] : ['unlisted-file', 'served, but not in the package'];
}

// Returns undefined for a link that is not a source link, and otherwise a list of problems, empty when it is right.
export function sourceLink(href, { source, revision, tracked }) {
  const root = source.slice(0, -REVISION_PATH.length);
  if (!href.startsWith(root)) return undefined;
  const [named, ...path] = href.slice(root.length).split(/[?#]/)[0].split('/');
  if (named !== revision) return [['source-revision', `names ${named}, not the packed revision`]];
  return tracked.includes(decode(path.join('/'))) ? [] : [['source-missing', 'no such file at the packed revision']];
}

// Runs in the page. Lists what the link promised and the page does not show.
function unseen([id, shows]) {
  if (shows)
    return Object.entries(shows)
      .filter(([selector, text]) => {
        const el = document.querySelector(selector);
        return !el?.getClientRects().length || (text !== true && el.textContent.trim() !== text);
      })
      .map(([selector]) => selector);
  const found = !id || id.toLowerCase() === 'top' || document.getElementById(id) || document.getElementsByName(id).length;
  return found ? [] : ['no element has this id'];
}

export async function check(browser, receipt, url) {
  const base = url.endsWith('/') ? url : url + '/';
  const { origin } = new URL(base);
  const { files, states, revision, entry } = receipt;
  const problems = new Map();
  const name = (href) => (href.startsWith(base) ? href.slice(base.length) : href.startsWith(origin + '/') ? href.slice(origin.length) : href);
  function report(href, [code, detail], from) {
    const key = `${code}: ${name(href)}`;
    if (!problems.has(key)) problems.set(key, `${key}: ${detail}${from ? ', from ' + from : ''}`);
  }
  const checked = new Map();
  async function sound(href, from) {
    const file = href.split('#')[0];
    if (!checked.has(file)) {
      const problem = await answer(file, base, files);
      checked.set(file, !problem);
      if (problem) report(file, problem, from);
    }
    return checked.get(file);
  }
  const urlOf = (path) => base + path.split('/').map(encodeURIComponent).join('/');

  const stamp = await fetch(base + STAMP).then((r) => r.json()).catch(() => undefined);
  if (stamp?.revision !== revision)
    report(base + STAMP, ['stale-revision', `served ${stamp?.revision ?? 'no revision'}, expected ${revision}`]);
  for (const path of Object.keys(files)) await sound(urlOf(path));

  const queue = [entry, ...Object.keys(states)].map((link) => {
    const [path, id] = link.split('#');
    return [urlOf(path) + (id === undefined ? '' : '#' + id)];
  });
  const followed = new Set();
  const sources = new Set();
  const external = new Set();
  const requested = new Map();
  for (const [href, from] of queue) {
    if (followed.has(href)) continue;
    followed.add(href);
    if (!(await sound(href, from)) || !isPage(fileOf(href, base))) continue;
    const here = name(href);
    const context = await browser.newContext();
    try {
      // Nothing outside the prefix is fetched, so a preview cannot borrow a file from elsewhere.
      await context.route('**/*', (route) => (route.request().url().startsWith(base) ? route.continue() : route.abort()));
      const page = await context.newPage();
      page.on('request', (request) => {
        const target = request.url();
        if (!/^https?:/.test(target)) return;
        if (!target.startsWith(base)) report(target, ['outside-prefix', 'requested'], here);
        else if (!requested.has(target)) requested.set(target, here);
      });
      await page.goto(href);
      const hash = href.slice(href.split('#')[0].length);
      const key = fileOf(href, base) + hash;
      const shows = states[key];
      const wanted = [decode(hash.slice(1)) ?? hash.slice(1), shows];
      let missing = await page.evaluate(unseen, wanted);
      for (let i = 0; i < 40 && missing.length; i++) {
        await new Promise((done) => setTimeout(done, 25));
        missing = await page.evaluate(unseen, wanted);
      }
      if (missing.length) report(href, [shows ? 'state-not-shown' : 'missing-fragment', missing.join(', ')], from);
      for (const link of await page.evaluate(() => [...document.links].map((a) => a.href))) {
        const problem = sourceLink(link, receipt);
        if (link.startsWith(base)) queue.push([link, here]);
        else if (problem) {
          sources.add(link);
          for (const p of problem) report(link, p, here);
        } else if (link.startsWith(origin + '/')) report(link, ['outside-prefix', 'linked'], here);
        else external.add(link);
      }
    } finally {
      await context.close();
    }
  }
  for (const [href, from] of requested) await sound(href, from);
  return {
    revision,
    browser: `${browser.browserType().name()} ${browser.version()}`,
    files: Object.keys(files).length,
    localLinks: followed.size,
    states: Object.keys(states).length,
    sourceLinks: sources.size,
    externalLinksNotFollowed: external.size,
    problems: [...problems.values()],
  };
}

export async function launch(entry, engine) {
  const playwright = await import(pathToFileURL(resolve(entry)).href);
  return (playwright[engine] ?? playwright.default?.[engine]).launch();
}

async function main([mode, ...args]) {
  if (mode === 'pack' && args.length === 4) {
    const receipt = pack(...args);
    console.log(`${Object.keys(receipt.files).length} files packed from ${receipt.revision}`);
    return;
  }
  const [folder, entry, engine = 'chromium', url] = args;
  requireThat(
    mode === 'check' && entry && args.length < 5 && ['chromium', 'webkit', 'firefox'].includes(engine),
    'Usage: node scripts/package.mjs pack REPOSITORY REVISION PLAN_IN_REPOSITORY NEW_FOLDER\n' +
      '       node scripts/package.mjs check PACKED_FOLDER TRUSTED_PLAYWRIGHT_ENTRY [chromium|webkit|firefox] [DEPLOYED_URL]',
  );
  const receipt = JSON.parse(readFileSync(join(folder, 'receipt.json'), 'utf8'));
  const browser = await launch(entry, engine);
  const server = url ? undefined : await serve(join(folder, 'site'), receipt);
  try {
    const record = await check(browser, receipt, url ?? server.base);
    console.log(encode({ coverage: url ? 'deployed' : 'packaged preview', at: url ?? receipt.prefix, ...record }).trimEnd());
    if (record.problems.length) process.exitCode = 1;
  } finally {
    await browser.close();
    await server?.close();
  }
}
if (process.argv[1] && existsSync(process.argv[1]) && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href)
  await main(process.argv.slice(2)).catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
