// press.mjs without a browser: the keys, what counts as a reaction, the verdict, the report and refusals.
// What a page does is checked by scripts/press-probe.mjs, with Playwright, in the browser suite.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createServer, request as send } from 'node:http';
import { connect, createServer as createTcpServer } from 'node:net';
import { openProxy } from '../scripts/press-proxy.mjs';
import { attempts, exitCode, moved, reaction, report, shape, verdict } from '../scripts/press-core.mjs';

const command = fileURLToPath(new URL('../scripts/press.mjs', import.meta.url));
const quiet = { places: [], requests: [] };
const reading = (over = {}) => ({ places: { 0: '<html>\n', '0/1': '<p id="x">\nold' }, scrolled: {}, url: 'u', bare: false, focus: '0/1', focused: '<p>', near: false, tree: 't', ...over });
const what = (over, { noise = quiet, attempt = 'click' } = {}) => reaction(reading(), reading(over), noise, attempt);

test('each kind of control gets its own keys', () => {
  const keys = (kind) => attempts({ kind }, 'keyboard').join(' ');
  for (const [kind, wanted] of [
    ['a', 'Enter'],
    ['link', 'Enter'],
    ['checkbox', 'Space'],
    ['switch', 'Space'],
    ['radio', 'Space ArrowDown'],
    ['range', 'ArrowRight ArrowLeft'],
    ['slider', 'ArrowRight ArrowLeft'],
    ['spinbutton', 'ArrowUp ArrowDown'],
    ['combobox', 'ArrowDown Enter Space'],
    ['picker', 'ArrowDown'],
    ['text', '1 Delete'],
    ['button', 'Enter Space'],
    ['tab', 'Enter Space'],
  ])
    assert.equal(keys(kind), wanted, kind);
  assert.deepEqual(attempts({ kind: 'button' }, 'pointer'), ['click']);
  assert.deepEqual(attempts({ kind: 'range' }, 'pointer'), ['drag right', 'drag left']);
  assert.deepEqual(attempts({ kind: 'slider' }, 'pointer'), ['drag right', 'drag left']);
});

test('a reaction is a change of the page, the address, the focus, the accessibility tree or the scroll position', () => {
  assert.equal(what({}), undefined);
  assert.equal(what({ places: { 0: '<html>\n', '0/1': '<p id="x">\nnew' } }), 'the page changed at <p id="x">');
  assert.equal(what({ places: { 0: '<html>\n' } }), 'the page changed at <p id="x">');
  assert.equal(what({ places: { ...reading().places, '0/2': '<hr>\n' } }), 'the page changed at <hr>');
  assert.equal(what({ places: { ...reading().places, '0/2': `<${'x'.repeat(200)}>` } }).length, 'the page changed at '.length + 90);
  assert.equal(what({ url: 'v' }), 'the address changed to v');
  assert.equal(what({ focus: '0/2' }), 'the focus moved to <p>');
  assert.equal(what({ focus: '0/2', near: true }), undefined);
  assert.equal(what({ tree: 's' }), 'the accessibility tree changed');
  assert.equal(what({ scrolled: { 0: '9 0' } }), 'the page scrolled');
  assert.equal(what({ scrolled: { 0: '9 0' } }, { attempt: 'Enter' }), 'the page scrolled');
  assert.equal(what({ scrolled: { 0: '9 0' } }, { attempt: 'Space' }), undefined);
  assert.equal(what({ scrolled: { 0: '9 0' }, bare: true }), undefined);
});

test('what changes without a press is no reaction', () => {
  assert.equal(what({ places: { 0: '<html>\n', '0/1': '<p id="x">\nnew' } }, { noise: { places: ['0/1'] } }), undefined);
  assert.equal(what({ tree: 's' }, { noise: { places: [], tree: true, shape: true } }), undefined);
  const clock = (text) => `- button "a: ${text}" [expanded]\n- paragraph: at ${text}\n- text: "${text}"`;
  assert.equal(shape(clock('1')), '- button [expanded]\n- paragraph\n- text');
  const tree = (after, noise) => reaction(reading({ tree: clock('1') }), reading({ tree: after }), { places: [], ...noise }, 'click');
  assert.equal(tree(clock('2'), { tree: true }), undefined);
  assert.equal(tree(clock('2') + '\n- text: more', { tree: true }), 'the accessibility tree changed');
  assert.equal(tree(clock('2') + '\n- text: more', { tree: true, shape: true }), undefined);
  assert.deepEqual(moved({ a: 1, b: 1 }, { a: 2, c: 1 }, ['b']), ['a', 'c']);
});

test('the verdict', () => {
  const plain = {};
  const off = { says: 'disabled' };
  for (const [control, tried, wanted] of [
    [plain, {}, ['nothing changed', undefined]],
    [plain, { why: 'it does not take the focus' }, ['nothing changed', 'it does not take the focus']],
    [plain, { reacted: 'x' }, ['reacted', 'x']],
    [plain, { failed: 'x' }, ['not tried', 'x']],
    [plain, { why: 'out of sight' }, ['no verdict', 'out of sight until it has the focus']],
    [off, { looksSame: true }, ['refuses', 'disabled, and it looks the same without that']],
    [off, { looksSame: false }, ['no verdict', 'disabled, and it shows']],
    [off, { looksSame: true, reacted: 'x' }, ['reacted', 'x']],
    [{ chosen: 'aria-current' }, {}, ['no verdict', 'aria-current: it is chosen already']],
    [{ marked: true }, {}, ['illustration only', 'marked in the page']],
    [{ marked: true, ...off }, { looksSame: true }, ['illustration only', 'marked in the page']],
    [{ marked: true }, { reacted: 'x' }, ['reacted', 'x; it is marked as an illustration']],
    [{ marked: true }, { failed: 'x' }, ['not tried', 'x']],
    [off, { failed: 'x', reacted: 'y' }, ['reacted', 'y']],
  ])
    assert.deepEqual(verdict(control, tried), wanted);
});

test('the exit code', () => {
  const code = (label) => exitCode([{ results: [{ class: 'reacted' }, { class: label }] }]);
  for (const label of ['nothing changed', 'refuses', 'not tried']) assert.equal(code(label), 1, label);
  for (const label of ['no verdict', 'illustration only', 'reacted']) assert.equal(code(label), 0, label);
});

test('the report says what happened, what a reaction does not prove, and what was not looked at', () => {
  const result = (control, how, label, why) => ({ control, how, class: label, why });
  const lines = report(
    [
      {
        address: 'a.html',
        hidden: 2,
        frames: 1,
        noise: ['<p id="clock">', 'GET http://x/'],
        tree: 'the tree was not compared',
        results: [
          result('1. a', 'pointer', 'reacted', 'x'),
          result('1. a', 'keyboard', 'reacted', 'Enter: x'),
          result('2. b', 'pointer', 'nothing changed'),
          result('2. b', 'keyboard', 'nothing changed'),
        ],
      },
      { address: 'b.html', hidden: 1, results: [{ control: 'the page', class: 'not tried', why: 'HTTP 404' }] },
    ],
    { width: 600 },
  );
  assert.deepEqual(lines, [
    'a.html',
    '  nothing changed   2. b, pointer and keyboard',
    '  reacted           1. a, pointer: x',
    '  reacted           1. a, keyboard: Enter: x',
    'b.html',
    '  not tried         the page, every input: HTTP 404',
    '',
    'By control and input: 2 nothing changed, 0 refuses, 1 not tried, 0 no verdict, 0 illustration only, 2 reacted',
    'A reaction is no proof of the right reaction. Look at what each control did.',
    'Not looked at: 3 hidden controls, 1 frames, what appears only after a press, other themes and any width but 600 px,',
    '  other keys, touch, and controls without a native element, a role, an onclick or a hand cursor',
    'Ways to a server that were looked at: page changes, downloads, web requests, WebSockets and WebRTC. Any other way out was not looked at.',
    '  a.html: 2 things that change without a press, such as <p id="clock">',
    '  a.html: the tree was not compared',
  ]);
});

test('the command refuses wrong arguments with exit code 2', (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'press-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const side = { selector: '.a' };
  const list = (over) => JSON.stringify({ guide: 'g.html', product: 'p.html', controls: [{ name: 'A', guide: side, product: side }], ...over });
  mkdirSync(join(dir, 'design'));
  writeFileSync(join(dir, 'design/ok.json'), list());
  writeFileSync(join(dir, 'broken.json'), '{');
  writeFileSync(join(dir, 'lost.json'), list({ guide: undefined }));
  for (const [args, why] of [
    [[], /^give an address or a list/],
    [['a.html', '--nonsense'], /nonsense/],
    [['a.html', '--width', 'wide'], /^--width "wide" is no number above 0/],
    [['a.html', '--wait', '0'], /^--wait "0" is no number above 0/],
    [['a.html', '--timeout', 'x'], /^--timeout "x" is no number above 0/],
    [['a.html', '--engine', 'opera'], /^no engine "opera"/],
    [['broken.json'], /^the list: /],
    [['none.json'], /^the list: ENOENT/],
    [['lost.json'], /^the list: A: guide: the list gives no address/],
    [['design/ok.json'], /^no Playwright in /],
    [['a.html'], /^no Playwright in /],
    [['a.html', '--engine', 'firefox'], /^no Playwright in /],
    [['a.html', '--engine', 'webkit'], /^no Playwright in /],
  ]) {
    const r = spawnSync(process.execPath, [command, ...args], { cwd: dir, encoding: 'utf8', env: { ...process.env, NODE_PATH: '' } });
    assert.equal(r.status, 2, args.join(' ') + r.stderr);
    assert.match(r.stderr, why);
    assert.match(r.stderr, /^usage: node press\.mjs .+\n +\[--width .+\n$/m);
  }
});

test('a crash is shown whole, with exit code 2', (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'press-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  mkdirSync(join(dir, 'node_modules/playwright'), { recursive: true });
  // A browser that can do nothing.
  writeFileSync(join(dir, 'node_modules/playwright/index.js'), 'exports.chromium = { launch: async () => ({}) };');
  const r = spawnSync(process.execPath, [command, 'a.html'], { cwd: dir, encoding: 'utf8' });
  assert.equal(r.status, 2);
  assert.match(r.stderr, /^TypeError: .+\n +at /);
  assert.doesNotMatch(r.stderr, /usage/);
});

/** A proxy before a web server and a server that sends back what it gets. */
async function net(work) {
  const told = [];
  const got = [];
  const left = [];
  const web = createServer((request, response) => {
    got.push(`${request.method} ${request.url} ${request.headers.host} ${request.headers.mine}`);
    if (request.url === '/slow') return void response.on('close', () => left.push('request'));
    response.writeHead(201, 'Made', { 'set-cookie': ['a=1', 'b=2'] });
    response.write('one ');
    request.on('data', (data) => response.write(data)).on('end', () => response.end('two'));
  });
  const echo = createTcpServer((socket) => socket.on('error', () => {}).on('close', () => left.push('connection')).on('data', (data) => (got.push(String(data)), socket.write(data))));
  for (const server of [web, echo]) await new Promise((ready) => server.listen(0, '127.0.0.1', ready));
  const proxy = await openProxy((...request) => told.push(request.join(' ')), (host) => told.push(host));
  const at = new URL(proxy.address);
  const ask = (url, how = {}, body) =>
    new Promise((done, failed) => {
      const request = send({ host: at.hostname, port: at.port, path: url, agent: false, headers: { host: new URL(url).host, mine: 'yes' }, ...how }, (answer) => {
        let text = '';
        answer.on('data', (data) => (text += data)).on('end', () => done({ status: answer.statusCode, message: answer.statusMessage, cookies: answer.headers['set-cookie'], text }));
      }).on('error', failed);
      if (body) request.write(body);
      request.end();
    });
  /** A connection to the proxy: what came back so far, and whether it was closed. */
  const line = (first) => {
    const socket = connect(at.port, at.hostname, () => socket.write(first));
    const state = { text: '', closed: false, send: (data) => socket.write(data), end: () => socket.destroy() };
    socket.on('data', (data) => (state.text += data)).on('close', () => (state.closed = true)).on('error', () => {});
    return state;
  };
  try {
    await work({ proxy, told, got, left, ask, line, web: `127.0.0.1:${web.address().port}`, echo: `127.0.0.1:${echo.address().port}` });
  } finally {
    proxy.close();
    web.closeAllConnections();
    web.close();
    echo.close();
  }
}
const until = async (holds) => {
  for (let left = 200; left && !holds(); left--) await new Promise((done) => setTimeout(done, 10));
  assert(holds(), String(holds));
};
const moment = () => new Promise((done) => setTimeout(done, 100));

test('the proxy passes a request on until the block, and refuses it then', () =>
  net(async ({ proxy, told, got, ask, web }) => {
    const url = `http://${web}/a?b=1`;
    assert.deepEqual(await ask(url, { method: 'POST' }, 'body '), { status: 201, message: 'Made', cookies: ['a=1', 'b=2'], text: 'one body two' });
    assert.deepEqual(got, [`POST /a?b=1 ${web} yes`]);
    await assert.rejects(ask('http://127.0.0.1:1/'), { code: 'ECONNRESET' });
    assert.equal(proxy.held(url), false);
    assert.equal(proxy.saw(`${url}#part`), true);
    assert.equal(proxy.saw(`http://${web}/other`), false);
    proxy.block();
    assert.equal((await ask(url)).status, 204);
    assert.equal(got.length, 1);
    assert.deepEqual(told, [`POST ${url}`, 'GET http://127.0.0.1:1/', `GET ${url}`]);
    assert.equal(proxy.held(`http://${web}/other`), false);
    assert.equal(proxy.held(`${url}#part`), true);
    assert.equal(proxy.held(url), false, 'a refusal counts once');
  }));

test('the proxy joins an open connection, and closes only an encrypted one after the block', () =>
  net(async ({ proxy, told, got, line, echo }) => {
    const hello = `CONNECT ${echo} HTTP/1.1\r\nHost: ${echo}\r\n\r\n`;
    const [plain, secret] = [line(hello), line(hello)];
    await until(() => [plain, secret].every(({ text }) => text.startsWith('HTTP/1.1 200')));
    plain.send('plain');
    secret.send('\x16secret');
    await until(() => plain.text.endsWith('plain') && secret.text.endsWith('secret'));
    proxy.block();
    await moment();
    assert(!plain.closed && !secret.closed);
    plain.send('more');
    secret.send('more');
    await until(() => secret.closed);
    await moment();
    assert.equal(plain.closed, false);
    assert.deepEqual(got.sort(), ['\x16secret', 'plain']);
    const late = line(hello);
    await until(() => late.closed);
    assert.equal(late.text, '');
    assert.deepEqual(told, [echo, echo, echo]);
    assert.equal(proxy.held(`https://${echo}/file`), true);
    proxy.close();
    await until(() => plain.closed);
  }));

test('the proxy passes on what comes with the request for a connection, and that either side has left', () =>
  net(async ({ told, got, left, line, web, echo }) => {
    const both = line(`CONNECT ${echo} HTTP/1.1\r\nHost: ${echo}\r\n\r\nearly`);
    await until(() => both.text.endsWith('early'));
    both.end();
    await until(() => left.includes('connection'));
    const slow = line(`GET http://${web}/slow HTTP/1.1\r\nHost: ${web}\r\n\r\n`);
    await until(() => got.some((text) => text.startsWith('GET /slow')));
    slow.end();
    await until(() => left.includes('request'));
    const nobody = line('CONNECT 127.0.0.1:1 HTTP/1.1\r\nHost: x\r\n\r\n');
    await until(() => nobody.closed);
    // An address leaves out port 80. Whether anybody is there does not matter.
    line('CONNECT 127.0.0.1:80 HTTP/1.1\r\nHost: x\r\n\r\n');
    await until(() => told.includes('127.0.0.1:80'));
    await moment();
  }));

test('the proxy reaches a server at an IPv6 address', async (t) => {
  const server = createTcpServer((socket) => socket.on('error', () => {}).end('six'));
  const there = await new Promise((done) => server.on('error', () => done(false)).listen(0, '::1', () => done(true)));
  if (!there) return t.skip('no IPv6 here');
  await net(async ({ line }) => {
    const six = line(`CONNECT [::1]:${server.address().port} HTTP/1.1\r\nHost: x\r\n\r\n`);
    await until(() => six.text.endsWith('six'));
  }).finally(() => server.close());
});

test('the proxy names a connection without the port of https', () =>
  net(async ({ proxy, told, line }) => {
    proxy.block();
    const late = line('CONNECT example.org:443 HTTP/1.1\r\nHost: example.org\r\n\r\n');
    await until(() => late.closed);
    assert.deepEqual(told, ['example.org']);
    assert.equal(proxy.held('https://example.org/file'), true);
    assert.equal(proxy.saw('https://example.org/'), true);
  }));

test('the proxy passes on a WebSocket that is asked for without CONNECT', () =>
  net(async ({ proxy, told, got, line, echo }) => {
    const hello = `GET ws://${echo}/a?b HTTP/1.1\r\nHost: ${echo}\r\nConnection: Upgrade\r\nUpgrade: websocket\r\n\r\n`;
    const first = line(hello);
    await until(() => first.text);
    assert.equal(got[0], `GET /a?b HTTP/1.1\r\nHost: ${echo}\r\nConnection: Upgrade\r\nUpgrade: websocket\r\n\r\n`);
    proxy.block();
    const late = line(hello);
    await until(() => late.closed);
    assert.equal(got.length, 1);
    assert.deepEqual(told, [echo, echo]);
    first.end();
  }));

test('a browser that crashed is replaced', (t) => {
  const folder = mkdtempSync(join(tmpdir(), 'press-'));
  t.after(() => rmSync(folder, { recursive: true }));
  const fake = join(folder, 'node_modules', 'playwright');
  mkdirSync(fake, { recursive: true });
  // Each browser dies with its first page.
  writeFileSync(
    join(fake, 'index.js'),
    `let made = 0;
    exports.chromium = { async launch() {
      const name = ++made;
      let alive = true;
      return { isConnected: () => alive, version: () => '1', close: async () => {}, browserType: () => ({ name: () => 'chromium' }),
        async newContext() { alive = false; throw Error('browser ' + name + ' died'); } };
    } };`,
  );
  const { stdout } = spawnSync(process.execPath, [command, 'http://a.test/', 'http://b.test/', '--playwright', folder], { encoding: 'utf8' });
  assert.match(stdout, /a\.test\/\n.*browser 1 died\nhttp:\/\/b\.test\/\n.*browser 5 died/);
});
