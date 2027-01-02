// Offline test of start-bridge.sh and of the skill's session gate (T-1201). Run: node --test bridge.test.mjs
// The script runs with a temporary HOME, a dummy bridge package and a PATH that holds only stubs and links to the
// local tools it needs, so a missing stub fails instead of reaching a real ngrok, npm, curl or server.
// Paths come from this file, so a scratch copy of the skill folder tests that copy.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync, execFileSync } from 'node:child_process';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('../', import.meta.url));
const SKILL = readFileSync(new URL('../SKILL.md', import.meta.url), 'utf8');
const EVALS = JSON.parse(readFileSync(new URL('../evals/evals.json', import.meta.url), 'utf8'));

const PORT = '18934';
const UPSTREAM = `https://127.0.0.1:${PORT}`;
const TOKEN = 'deadbeef'.repeat(6);
const SECRET = 'dummy-secret-value-123';
const SIGNUP = /dashboard\.ngrok\.com|sign up/i;
const BLOCK = /Figma custom connector|MCP server URL|Bearer/;

const REAL = ['mkdir', 'grep', 'tail', 'awk', 'seq', 'cat', 'tr', 'sed', 'dirname', 'bash', 'env'];
const HOLD = `if [ "$HOLD" = 1 ]; then
  echo $$ >>"$T/pids"
  exec /bin/sleep 10
fi`;
const STUBS = {
  // Diagnostics go to stderr and the exit code is the case's.
  ngrok: 'if [ "$1 $2" = "config check" ]; then printf "%s\\n" "${NGROK_MSG:-}" >&2; exit "${NGROK_RC:-0}"; fi\necho "ngrok $*" >>"$T/launches"\n' + HOLD,
  npm: `echo "npm $*" >>"$T/npm"
case "$*" in
  *setup-tls*) [ "\${TLS_RC:-0}" = 0 ] && mkdir -p certs && : >certs/cert.pem && : >certs/key.pem; exit "\${TLS_RC:-0}" ;;
  *ci*) [ "\${CI_RC:-0}" = 0 ] && mkdir -p node_modules; exit "\${CI_RC:-0}" ;;
  *start*) echo "AUTH TOKEN (required on every request): ${TOKEN}" ;;
esac
${HOLD}`,
  mkcert: ':',
  git: ':',
  sleep: ':',
  lsof: '[ "${SERVER_UP:-1}" = 1 ]',
  // detach() runs a command through perl: record the launch, and answer as the server would.
  perl: `while [ "$1" != "--" ]; do shift; done; shift
echo "$*" >>"$T/launches"
case "$1" in npm) echo "AUTH TOKEN (required on every request): ${TOKEN}" ;; esac`,
  // The Nth read of the tunnel list gets tunnels.N, and every later read the last one; anything else is the 401 probe.
  curl: `case "$*" in
  *api/tunnels*)
    echo read >>"$T/reads"; n=$(grep -c read "$T/reads")
    if [ "$HOLD" = 1 ] && [ "$(grep -c . "$T/pids")" != 2 ]; then n=1; fi
    while [ ! -f "$T/tunnels.$n" ]; do n=$((n - 1)); done
    cat "$T/tunnels.$n" ;;
  *) echo "$*" >>"$T/probes"; printf %s "\${PROBE:-401}" ;;
esac`,
};

const tunnel = (host, addr = UPSTREAM) => ({ proto: 'https', public_url: `https://${host}`, config: { addr } });
const PREFERRED = tunnel('preferred.invalid');
const OTHER = tunnel('other.invalid');

/** One run of the script. `tunnels` holds the tunnel list for each read of the ngrok API. */
function run({ env = {}, tunnels = [[PREFERRED]], certs = true, deps = true, without = [] } = {}) {
  const T = mkdtempSync(join(tmpdir(), 'bridge-test-'));
  try {
    const bin = join(T, 'bin'); const home = join(T, 'home'); const bridge = join(T, 'bridge');
    for (const d of [bin, home, join(bridge, 'certs')]) mkdirSync(d, { recursive: true });
    writeFileSync(join(bridge, 'package.json'), '{}');
    if (certs) for (const f of ['cert.pem', 'key.pem']) writeFileSync(join(bridge, 'certs', f), '');
    if (deps) mkdirSync(join(bridge, 'node_modules'));
    symlinkSync(process.execPath, join(bin, 'node'));
    for (const name of REAL) symlinkSync(execFileSync('/bin/sh', ['-c', `command -v ${name}`], { encoding: 'utf8' }).trim(), join(bin, name));
    const plugin = join(T, 'plugin root');
    mkdirSync(join(plugin, 'skills'), { recursive: true });
    symlinkSync(ROOT, join(plugin, 'skills/make-figma-agent-connector'));
    for (const [name, body] of Object.entries(STUBS)) {
      if (without.includes(name)) continue;
      if (env.HOLD && ['perl', 'sleep'].includes(name)) {
        symlinkSync(name === 'perl' ? '/usr/bin/perl' : '/bin/sleep', join(bin, name));
        continue;
      }
      writeFileSync(join(bin, name), `#!/bin/bash\n${body}\n`);
      chmodSync(join(bin, name), 0o755);
    }
    tunnels.forEach((list, i) => writeFileSync(join(T, `tunnels.${i + 1}`), typeof list === 'string' ? list : JSON.stringify({ tunnels: list })));
    const command = /`(bash "\$\{CLAUDE_PLUGIN_ROOT\}\/skills\/make-figma-agent-connector\/scripts\/start-bridge\.sh")`/.exec(SKILL)?.[1];
    assert.ok(command, 'launch command in SKILL.md');
    const r = spawnSync('/bin/bash', ['-c', command], {
      encoding: 'utf8', timeout: 60000,
      env: { CLAUDE_PLUGIN_ROOT: plugin, HOME: home, PATH: bin, T, FIGMA_BRIDGE_DIR: bridge, FIGMA_BRIDGE_PORT: PORT, FIGMA_BRIDGE_TOKEN: TOKEN, ...env },
    });
    const lines = (f) => (existsSync(join(T, f)) ? readFileSync(join(T, f), 'utf8').trim().split('\n') : []);
    const pids = lines('pids').map(Number).filter(pid => Number.isSafeInteger(pid) && pid > 1);
    const survivors = pids.filter(pid => {
      try { process.kill(pid, 0); } catch (e) { if (e.code === 'ESRCH') return false; throw e; }
      process.kill(pid, 'SIGKILL');
      return true;
    });
    return { pids, survivors, code: r.status, out: r.stdout, err: r.stderr, all: r.stdout + r.stderr, launches: lines('launches'), reads: lines('reads').length, probes: lines('probes'), npm: lines('npm') };
  } finally { rmSync(T, { recursive: true, force: true }); }
}

const DOMAIN = { FIGMA_BRIDGE_TUNNEL_DOMAIN: 'preferred.invalid' };
const urlOf = (r) => /MCP server URL:\s+(\S+)/.exec(r.out)?.[1];

test('the documented command works under a spaced plugin root and prints the form and feed together', () => {
  const r = run();
  assert.equal(r.code, 0, r.all);
  const header = /`(=== Figma custom connector[^`]+)`/.exec(SKILL)?.[1];
  assert.ok(header && r.out.split('\n').includes(header));
  assert.match(r.out, /Additional header: +Authorization\nHeader value: +Bearer /);
  assert.ok(r.out.includes(`Monitor({ ws: { url: "wss://127.0.0.1:${PORT}/events", protocols: ["bridge-token.${TOKEN}"] } })`));
});

test('outside Git without an explicit bridge, explain how to locate it', () => {
  const r = run({ env: { FIGMA_BRIDGE_DIR: '' } });
  assert.equal(r.code, 3);
  assert.match(r.err, /Git root.*FIGMA_BRIDGE_DIR/);
  assert.deepEqual(r.launches, []);
});

test('a failed probe stops both detached processes and withholds the URL', () => {
  const r = run({ env: { SERVER_UP: '0', HOLD: '1', PROBE: '502' }, tunnels: [[], [OTHER]] });
  assert.equal(r.code, 4, r.all);
  assert.equal(r.pids.length, 2);
  assert.deepEqual(r.survivors, []);
  assert.match(r.err, /expected 401.*502/);
  assert.doesNotMatch(r.all, /other\.invalid|Bearer/);
});

for (const tool of ['curl', 'lsof', 'perl']) {
  test(`missing ${tool} stops a fresh launch before starting anything`, () => {
    const r = run({ without: [tool], env: { SERVER_UP: '0' } });
    assert.equal(r.code, 3, r.all);
    assert.ok(r.err.includes(tool));
    assert.deepEqual(r.launches, []);
  });
}

// ---- #442 tunnel selection

for (const [name, tunnels] of [
  ['requested host last', [[OTHER, PREFERRED]]],
  ['requested host first', [[PREFERRED, OTHER]]],
  ['list changes after the first read', [[PREFERRED], [OTHER]]],
  ['a malformed public_url comes first', [[{ ...PREFERRED, public_url: 'not a url' }, PREFERRED]]],
]) {
  test(`#442 reuse selects the requested host with one read: ${name}`, () => {
    const r = run({ env: DOMAIN, tunnels });
    assert.equal(r.code, 0, r.all);
    assert.equal(urlOf(r), 'https://preferred.invalid/mcp');
    assert.equal(r.reads, 1);
    assert.deepEqual(r.launches, []);
    assert.match(r.probes[0], /https:\/\/preferred\.invalid\/mcp/);
    assert.doesNotMatch(r.all, /other\.invalid|unreserved ngrok hostname/);
  });
}

test('#442 the requested host compares without regard to case', () => {
  assert.equal(run({ env: { FIGMA_BRIDGE_TUNNEL_DOMAIN: 'Preferred.Invalid' } }).code, 0);
});

for (const [name, list] of [
  ['wrong host', [OTHER]],
  ['wrong upstream', [tunnel('preferred.invalid', 'https://127.0.0.1:9999')]],
  ['host and upstream right in different entries', [OTHER, tunnel('preferred.invalid', 'https://127.0.0.1:9999')]],
  ['requested host over http', [{ ...PREFERRED, public_url: 'http://preferred.invalid' }]],
  ['requested host only as a prefix', [tunnel('preferred.invalid.other.invalid')]],
]) {
  test(`#442 no connector block for a tunnel that does not match: ${name}`, () => {
    const r = run({ env: DOMAIN, tunnels: [list] });
    assert.equal(r.code, 4, r.all);
    assert.doesNotMatch(r.all, BLOCK);
    assert.deepEqual(r.probes, []);
  });
}

test('#442 a mismatch is explained and starts no second tunnel', () => {
  const r = run({ env: DOMAIN, tunnels: [[OTHER]] });
  assert.match(r.err, /other\.invalid/);
  assert.match(r.err, /preferred\.invalid/);
  assert.deepEqual(r.launches, []);
});

test('#442 a new tunnel that comes up under another host is a mismatch', () => {
  const r = run({ env: DOMAIN, tunnels: [[], [OTHER]] });
  assert.equal(r.code, 4, r.all);
  assert.equal(r.launches.length, 1);
  assert.match(r.err, /other\.invalid.*preferred\.invalid/);
  assert.doesNotMatch(r.all, BLOCK);
});

test('#442 a new tunnel is polled until the requested host is up', () => {
  const r = run({ env: DOMAIN, tunnels: [[], '', [OTHER], [OTHER, PREFERRED]] });
  assert.equal(r.code, 0, r.all);
  assert.equal(urlOf(r), 'https://preferred.invalid/mcp');
  assert.equal(r.reads, 4);
  assert.match(r.launches[0], /--domain=preferred\.invalid/);
});

test('#442 without a domain, reuse works and warns about the hostname', () => {
  const r = run({ tunnels: [[OTHER]] });
  assert.equal(r.code, 0, r.all);
  assert.equal(urlOf(r), 'https://other.invalid/mcp');
  assert.match(r.out, /unreserved ngrok hostname/);
});

test('#442 an endpoint that does not answer 401 gets no connector block', () => {
  const r = run({ env: { ...DOMAIN, PROBE: '200' } });
  assert.equal(r.code, 4);
  assert.doesNotMatch(r.all, BLOCK);
});

// ---- #443 ngrok config check

for (const [name, msg] of [
  ['syntax', `ERROR: yaml: line 3: did not find expected key near authtoken: ${SECRET}`],
  ['syntax that reads like a missing token', `ERROR: parsing ngrok.yml: invalid syntax, missing authtoken quote: ${SECRET}`],
  ['permission', `ERROR: open /home/u/ngrok.yml: permission denied (authtoken ${SECRET})`],
  ['unknown', `ERROR: something else ${SECRET}`],
  ['empty', ''],
]) {
  test(`#443 a config check that fails for another reason exits 3: ${name}`, () => {
    const r = run({ env: { NGROK_RC: '1', NGROK_MSG: msg } });
    assert.equal(r.code, 3, r.all);
    assert.match(r.err, /ngrok config check/);
    assert.doesNotMatch(r.all, SIGNUP);
    assert.ok(!r.all.includes(SECRET));
    assert.deepEqual(r.launches, []);
  });
}

for (const msg of ['ERROR: no authtoken configured', 'ERROR: authtoken is not configured', 'ERROR: Usage of ngrok requires a verified account and authtoken. ERR_NGROK_4018']) {
  test(`#443 explicit missing-token evidence exits 2 with the signup steps: ${msg}`, () => {
    const r = run({ env: { NGROK_RC: '1', NGROK_MSG: `${msg}\n${SECRET}` } });
    assert.equal(r.code, 2, r.all);
    assert.match(r.err, SIGNUP);
    assert.ok(!r.all.includes(SECRET));
    assert.deepEqual(r.launches, []);
  });
}

test('#443 a valid config check proceeds, whatever it prints', () => {
  assert.equal(run({ env: { NGROK_MSG: 'no authtoken configured' } }).code, 0);
});

// ---- #444 preparation

const FRESH = { SERVER_UP: '0' };
for (const [name, opts] of [
  ['dependency install', { deps: false }],
  ['TLS setup', { certs: false }],
  ['fresh server start', { env: FRESH }],
]) {
  test(`#444 npm absent exits 3 before any launch: ${name}`, () => {
    const r = run({ ...opts, without: ['npm'] });
    assert.equal(r.code, 3, r.all);
    assert.match(r.err, /start-bridge: npm is not on PATH.*Node\.js/);
    assert.deepEqual(r.launches, []);
  });
}

for (const [name, opts, stage] of [
  ['npm ci', { deps: false, env: { ...FRESH, CI_RC: '17' } }, /dependency install failed.*npm ci/],
  ['setup-tls', { certs: false, env: { ...FRESH, TLS_RC: '18' } }, /TLS certificate setup failed.*npm run setup-tls/],
]) {
  test(`#444 a silent ${name} failure exits 5, names the stage and launches nothing`, () => {
    const r = run(opts);
    assert.equal(r.code, 5, r.all);
    assert.match(r.err, stage);
    assert.deepEqual(r.launches, []);
  });
}

test('#444 setup from nothing succeeds and launches the server and the tunnel', () => {
  const r = run({ certs: false, deps: false, env: FRESH, tunnels: [[], [OTHER]] });
  assert.equal(r.code, 0, r.all);
  assert.equal(r.npm.length, 2);
  assert.equal(r.launches.length, 2);
  assert.match(r.out, new RegExp(`Bearer ${TOKEN}`));
});

test('#444 prepared reuse needs neither npm nor mkcert', () => {
  const r = run({ without: ['npm', 'mkcert'] });
  assert.equal(r.code, 0, r.all);
  assert.deepEqual(r.launches, []);
});

// ---- #445 session gate in SKILL.md

/** The `## Session status` table: evidence id -> { launch, status }. */
function statusTable(text) {
  const section = text.split(/^## /m).find((s) => s.startsWith('Session status')) ?? '';
  const rows = section.split('\n').filter((l) => /^\| `/.test(l)).map((l) => l.split('|').slice(1, -1).map((c) => c.trim().replaceAll('`', '')));
  return new Map(rows.map(([id, , launch, status]) => [id, { launch, status }]));
}

/** What is wrong with the workflow in `text`; empty when it holds. */
function workflowProblems(text, scenarios) {
  const problems = [];
  const guard = text.search(/^## Session preflight$/m);
  const launch = text.search(/bash "\$\{CLAUDE_PLUGIN_ROOT\}\S*start-bridge\.sh"/);
  if (launch < 0) problems.push('no launch step');
  if (guard < 0) problems.push('no session preflight');
  else {
    if (guard > launch) problems.push('the preflight comes after the launch');
    const body = text.slice(guard).split(/^## /m)[1];
    for (const [what, re] of [['Monitor with ws', /`Monitor`[^.]*`ws`/], ['the current session', /this session/i], ['a stop', /\bstop\b/i], ['Claude Code', /Claude Code/]]) {
      if (!re.test(body)) problems.push(`the preflight does not name ${what}`);
    }
  }
  const table = statusTable(text);
  for (const s of scenarios) {
    const row = table.get(s.id);
    if (!row) problems.push(`no status row for ${s.id}`);
    else for (const k of ['launch', 'status']) if (row[k] !== s.expected[k]) problems.push(`${s.id}: ${k} is "${row[k]}", expected "${s.expected[k]}"`);
  }
  const connected = [...table].filter(([, r]) => r.status === 'connected').map(([id]) => id);
  if (connected.join() !== 'current-session-open') problems.push(`connected is claimed by: ${connected.join() || 'nothing'}`);
  return problems;
}

const SCENARIOS = EVALS.session_scenarios ?? [];

test('#445 the four session scenarios are recorded and only one is connected', () => {
  assert.deepEqual(SCENARIOS.map((s) => s.id), ['shell-only', 'attempted', 'forked', 'current-session-open']);
  assert.deepEqual(SCENARIOS.filter((s) => s.expected.status === 'connected').map((s) => s.id), ['current-session-open']);
  assert.equal(SCENARIOS[0].expected.launch, 'no');
});

test('#445 the skill gates setup on this session and claims a connection only for an open feed', () => {
  assert.deepEqual(workflowProblems(SKILL, SCENARIOS), []);
});

test('#445 negative controls: a removed or late preflight and a claim from an attempt or a fork fail', () => {
  const section = /^## Session preflight\n[\s\S]*?(?=^## )/m.exec(SKILL)?.[0];
  assert.ok(section, 'the skill has a preflight section');
  const removed = SKILL.replace(section, '');
  assert.ok(workflowProblems(removed, SCENARIOS).includes('no session preflight'));
  assert.ok(workflowProblems(`${removed}\n${section}`, SCENARIOS).includes('the preflight comes after the launch'));
  for (const id of ['attempted', 'forked']) {
    const claimed = SKILL.replace(new RegExp(`^(\\| \`${id}\` .*\\| )\`[^\`]+\` \\|$`, 'm'), '$1`connected` |');
    assert.notEqual(claimed, SKILL);
    assert.ok(workflowProblems(claimed, SCENARIOS).some((p) => p.startsWith('connected is claimed by')), id);
  }
});
