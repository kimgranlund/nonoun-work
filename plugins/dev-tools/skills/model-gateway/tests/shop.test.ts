import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

test('the guide shows the partial text once and marks it incomplete', () => {
  const cwd = new URL('../', import.meta.url);
  const guide = readFileSync(new URL('SKILL.md', cwd), 'utf8').replaceAll('\r\n', '\n');
  const example = guide.match(/```ts\n([\s\S]*?)\n```/);
  assert.ok(example);
  const guard = `
    import assert from 'node:assert/strict';
    const send = globalThis.fetch;
    const paths = [];
    globalThis.fetch = async (url, options) => {
      const { hostname, pathname } = new URL(url);
      assert.equal(hostname, '127.0.0.1');
      assert.equal(options.redirect, 'manual');
      assert.ok(!Object.keys(options.headers).some(name => /authorization|api-key/i.test(name)));
      paths.push(pathname);
      return send(url, options);
    };
  `;
  const result = spawnSync(process.execPath, ['--input-type=module-typescript'], {
    cwd, env: {}, encoding: 'utf8', timeout: 15000,
    input: guard + example[1] + "\nassert.deepEqual(paths, ['/v1/responses', '/v1/messages']);",
  });
  assert.equal(result.status, 0, result.stderr);
  assert.equal(result.stdout, 'Rain in Oslo, 12 °C. [complete]\nRain in Oslo, [incomplete: interrupted]\n');
});
