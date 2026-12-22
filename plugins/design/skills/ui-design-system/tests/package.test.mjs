import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { homedir, tmpdir } from 'node:os';
import { basename, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { answer, check, digest, pack, serve, sourceLink } from '../scripts/package.mjs';

const skill = fileURLToPath(new URL('../', import.meta.url));
const env = Object.fromEntries(Object.entries(process.env).filter(([name]) => !name.startsWith('GIT_')));
// A repository whose build copies src/ into the output, with one file that is never listed.
function project(t, plan = {}, files = {}) {
  const dir = realpathSync(mkdtempSync(join(tmpdir(), 'package-test-')));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const repo = join(dir, 'repo');
  mkdirSync(join(repo, 'src'), { recursive: true });
  const all = {
    'build.mjs': "import { cpSync } from 'node:fs'; cpSync('src', process.argv[2], { recursive: true });",
    'src/index.html': '<h1>Guide</h1>',
    'src/notes.txt': 'internal',
    'plan.json': JSON.stringify({
      build: ['node', 'build.mjs'],
      prefix: '/library/guide/',
      entry: 'index.html',
      source: 'https://code.example/blob/{revision}/{path}',
      files: ['index.html'],
      ...plan,
    }),
    ...files,
  };
  for (const [name, body] of Object.entries(all)) writeFileSync(join(repo, name), body);
  const git = (...args) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t.example', ...args], { cwd: repo, env, encoding: 'utf8' }).trim();
  git('init', '-q');
  git('add', '-A');
  git('commit', '-qm', 'one', '--no-verify');
  const out = join(dir, 'out');
  return { dir, repo, git, out, run: (revision = 'HEAD') => pack(repo, revision, 'plan.json', out) };
}

test('a package holds only the listed files of the named commit, and never replaces an older package', (t) => {
  const { repo, git, out, run } = project(t);
  const first = git('rev-parse', 'HEAD');
  git('tag', 'v1');
  writeFileSync(join(repo, 'src/index.html'), '<h1>Later</h1>');
  const receipt = run('v1');
  assert.equal(receipt.revision, first);
  assert.deepEqual(readdirSync(join(out, 'site')).sort(), ['build.json', 'index.html']);
  assert.equal(readFileSync(join(out, 'site/index.html'), 'utf8'), '<h1>Guide</h1>');
  assert.deepEqual(JSON.parse(readFileSync(join(out, 'site/build.json'), 'utf8')), { revision: first });
  assert.deepEqual(JSON.parse(readFileSync(join(out, 'receipt.json'), 'utf8')), receipt);
  assert.throws(() => run('v1'), /EEXIST/);
});

test('the same commit packs to the same receipt, from a subfolder and inside a hook of another repository', (t) => {
  const { dir, repo, out, run } = project(t);
  const receipt = run();
  const saved = process.env.GIT_DIR;
  process.env.GIT_DIR = join(dir, 'another');
  t.after(() => (saved === undefined ? delete process.env.GIT_DIR : (process.env.GIT_DIR = saved)));
  assert.deepEqual(pack(join(repo, 'src'), 'HEAD', 'plan.json', out + '-2'), receipt);
});

test('a plan that cannot give a sound package is refused before a folder is written', (t) => {
  for (const [plan, why] of [
    [{ prefix: '/' }, /prefix must be a path below the root/],
    [{ source: 'http://code.example/{revision}/{path}' }, /source must be https/],
    [{ source: 'https://code.example/main/{path}' }, /source must be https/],
    [{ files: ['index.html', 'build.json'] }, /build\.json is written by pack/],
    [{ entry: 'start.html' }, /Not in files: start\.html/],
    [{ states: { 'other.html#a': {} } }, /Not in files: other\.html/],
    [{ files: ['index.html', 'absent.css'] }, /The build did not write absent\.css/],
    [{ files: ['index.html', '../tree/plan.json'] }, /Outside the build output/],
    [{ build: ['node', '-e', 'console.error("no compiler"); process.exit(3)'] }, /node -e failed: no compiler/],
  ]) {
    const { out, run } = project(t, plan);
    assert.throws(() => run(), why);
    assert(!existsSync(out));
  }
  assert.throws(() => project(t).run('no-such-tag'), /git rev-parse failed/);
});

test('a private path of this machine stops the package: the home folder, the checkout and the build folder', (t) => {
  const refused = /A private path of this machine is in index\.html/;
  assert.throws(() => project(t, {}, { 'src/index.html': homedir() + '/notes' }).run(), refused);
  const leak = "import { writeFileSync } from 'node:fs'; writeFileSync(process.argv[2] + '/index.html', process.cwd());";
  assert.throws(() => project(t, {}, { 'build.mjs': leak }).run(), refused);
  const own = project(t);
  writeFileSync(join(own.repo, 'src/index.html'), own.repo);
  own.git('commit', '-qam', 'two', '--no-verify');
  assert.throws(() => own.run(), refused);
  // An account whose home is the root folder has no private home path.
  const saved = process.env.HOME;
  process.env.HOME = '/';
  t.after(() => (process.env.HOME = saved));
  assert.equal(homedir(), '/');
  project(t).run();
});

test('the server gives the listed files below the prefix and a plain 404 for the rest', async (t) => {
  const { out, run } = project(t);
  const receipt = run();
  writeFileSync(join(out, 'site/stray.html'), 'not listed');
  const server = await serve(join(out, 'site'), receipt);
  t.after(server.close);
  const { origin } = new URL(server.base);
  const get = async (path) => {
    const r = await fetch(origin + path);
    return [r.status, r.headers.get('content-type')];
  };
  for (const path of ['', 'index.html', 'index.html?v=1']) assert.deepEqual(await get('/library/guide/' + path), [200, 'text/html; charset=utf-8']);
  assert.deepEqual(await get('/library/guide/build.json'), [200, 'application/json']);
  for (const path of ['/', '/index.html', '/xlibrary/guidindex.html', '/library/guide/stray.html', '/library/guide/%zz', '/library/guide/constructor'])
    assert.deepEqual(await get(path), [404, 'text/plain'], path);
  rmSync(join(out, 'site/index.html'));
  assert.equal((await get('/library/guide/index.html'))[0], 404);
});

test('an answer counts only when it is the packed file', async (t) => {
  const page = '<h1>Start</h1>';
  const html = 'text/html';
  const answers = {
    '/g/index.html': [200, html, page],
    '/g/a.css': [200, 'text/css', 'p{}'],
    '/g/fallback.css': [200, html, page],
    '/g/other-fallback.css': [200, html, '<h1>Not found</h1>'],
    '/g/fallback.html': [200, html, page],
    '/g/changed.html': [200, html, '<h1>Edited</h1>'],
    '/g/changed.css': [200, 'text/css', 'a{}'],
    '/g/never.html': [200, html, '<h1>Hello</h1>'],
    '/g/extra.txt': [200, 'text/plain', 'x'],
    '/g/constructor': [200, 'text/plain', 'x'],
    '/g/gone.html': [410, html, page],
    '/g/moved.html': [302, html, '', '/login'],
    '/login': [200, html, 'Sign in'],
  };
  const server = createServer((request, response) => {
    const [status, type, body, location] = answers[request.url];
    response.writeHead(status, { 'content-type': type, ...(location && { location }) });
    response.end(body);
  });
  await new Promise((done) => server.listen(0, '127.0.0.1', done));
  t.after(() => (server.close(), server.closeAllConnections()));
  const base = `http://127.0.0.1:${server.address().port}/g/`;
  const files = { 'index.html': digest(page), 'a.css': digest('p{}') };
  for (const path of ['fallback.css', 'other-fallback.css', 'fallback.html', 'changed.html', 'changed.css', 'gone.html', 'moved.html']) files[path] = digest(path);
  files['gone.html'] = digest(page);
  for (const [path, code] of [
    ['index.html', undefined],
    ['a.css', undefined],
    ['fallback.css', 'html-fallback'],
    ['other-fallback.css', 'html-fallback'],
    ['fallback.html', 'html-fallback'],
    ['never.html', 'html-fallback'],
    ['changed.html', 'changed-file'],
    ['changed.css', 'changed-file'],
    ['extra.txt', 'unlisted-file'],
    ['constructor', 'unlisted-file'],
    ['gone.html', 'missing-file'],
    ['moved.html', 'outside-prefix'],
  ])
    assert.equal((await answer(base + path, base, files))?.[0], code, path);
});

test('a source link names the packed revision and a file that exists there', () => {
  const receipt = { source: 'https://code.example/blob/{revision}/{path}', revision: 'abc', tracked: ['src/a b.ts'] };
  const codes = (href) => sourceLink(href, receipt)?.map(([code]) => code);
  assert.deepEqual(codes('https://code.example/blob/abc/src/a%20b.ts#L3'), []);
  assert.deepEqual(codes('https://code.example/blob/main/src/a%20b.ts'), ['source-revision']);
  assert.deepEqual(codes('https://code.example/blob/abc/src/gone.ts'), ['source-missing']);
  assert.equal(codes('https://code.example/issues/1'), undefined);
});

// Stands in for a browser that opens every page and finds no links. package-probe.mjs uses real ones.
const browser = {
  browserType: () => ({ name: () => 'none' }),
  version: () => '0',
  newContext: async () => ({
    route: async () => {},
    close: async () => {},
    newPage: async () => ({ on() {}, goto: async () => {}, evaluate: async () => [] }),
  }),
};
test('a deployed address works without its last slash, and a missing stamp is a stale build', async (t) => {
  const { out, run } = project(t);
  const receipt = run();
  const server = await serve(join(out, 'site'), receipt);
  t.after(server.close);
  assert.deepEqual((await check(browser, receipt, server.base.slice(0, -1))).problems, []);
  rmSync(join(out, 'site/build.json'));
  assert.deepEqual((await check(browser, receipt, server.base)).problems, [
    `stale-revision: build.json: served no revision, expected ${receipt.revision}`,
  ]);
});

test('the bundled plan packs: source-only inputs stay out, and their links name the revision', (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'package-test-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const repo = join(dir, 'repo');
  cpSync(skill, repo, { recursive: true, filter: (path) => basename(path) !== 'node_modules' });
  const git = (...args) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t.example', ...args], { cwd: repo, env });
  git('init', '-q');
  git('add', '-A');
  git('commit', '-qm', 'one', '--no-verify');
  const out = join(dir, 'out');
  const r = spawnSync(process.execPath, [join(skill, 'scripts/package.mjs'), 'pack', repo, 'HEAD', 'assets/example/guide-package.json', out], { env, encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const { revision } = JSON.parse(readFileSync(join(out, 'receipt.json'), 'utf8'));
  assert.deepEqual(readdirSync(join(out, 'site/example')).sort(), ['controls.css', 'generated.css', 'index.html', 'undo.html']);
  const sheet = readFileSync(join(out, 'site/guide/component-repair.html'), 'utf8');
  assert(sheet.includes(`href="https://code.example/library/blob/${revision}/assets/example/system.json"`));
  assert(sheet.includes('href="../example/index.html#compact.dark.failed"'));
  const wrong = spawnSync(process.execPath, [join(skill, 'scripts/package.mjs'), 'check'], { env, encoding: 'utf8' });
  assert.equal(wrong.status, 1);
  assert.match(wrong.stderr, /^Usage: /);
});
