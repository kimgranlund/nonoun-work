import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

test('the published parts search finds raw values and skips selectors and fragments', (t) => {
  const page = readFileSync(new URL('../references/outside-list.md', import.meta.url), 'utf8');
  const command = page.match(/^grep .* parts\.css$/m)[0];
  const cwd = mkdtempSync(join(tmpdir(), 'parts-'));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  const skip = [
    '.card:hover #add { color: var(--ink) }',
    'a:not(.b, #bad) { color: var(--ink) }',
    '.a:focus-within #facade, .b { color: var(--ink) }',
    '.card:hover #add{color:var(--ink)}',
    '#feedback { display: none; }', '#add {}', '#facade {}', 'a#bad:hover {}',
    '.icon { fill: url(#fade); }', '.card { padding: var(--space); color: var(--ink); }',
  ];
  const find = [
    '.x { background: linear-gradient(#fff, var(--b)) }',
    ...['abc', 'ABCD', '123456', 'abcd7890'].map(hex => '.card { color:#' + hex + '; }'),
    ...['px', 'rem', 'em', 'vh', 'vw', 'dvh', 'ch', '%'].map(unit => '  width: 50' + unit + ';'),
    '#add:hover { border: solid #abc; }', '  color: var(--ref-blue);',
    '  color: rgb(0 0 0);', '@media (min-width: 40em) {',
  ];
  writeFileSync(join(cwd, 'parts.css'), [...skip, ...find, ''].join('\n'));
  const result = execFileSync('sh', ['-c', command], { cwd, encoding: 'utf8' });
  assert.deepEqual(result.trimEnd().split('\n'), find.map((line, i) => (skip.length + i + 1) + ':' + line));
});

test('the source audit locates both colors and the component that reads the project token', (t) => {
  const guide = readFileSync(new URL('../SKILL.md', import.meta.url), 'utf8');
  const command = guide.match(/`(grep [^`\n]+)`/)?.[1];
  assert.ok(command, 'missing source audit search');
  const cwd = mkdtempSync(join(tmpdir(), 'color-'));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  writeFileSync(join(cwd, 'tokens.css'), '/* Project policy: both buttons use --action */\n:root { --action: #163480; }\n');
  const read = '.save { background: var(--action) }';
  const copy = '.reset { background: #183480 }';
  const search = (reset) => {
    writeFileSync(join(cwd, 'parts.css'), [read, reset, ''].join('\n'));
    return execFileSync('sh', ['-c', command], { cwd, encoding: 'utf8' });
  };
  const hits = search(copy);
  assert.ok(hits.includes('parts.css:1:' + read));
  for (const [source, value] of [['tokens.css:2', '#163480'], ['parts.css:2', '#183480']]) {
    assert.ok(hits.split('\n').some(line => line.startsWith(source + ':') && line.includes(value)));
    assert.ok(guide.includes(`\`${source}\` (\`${value}\`)`), 'check the reported source and value');
  }
  const fixed = search(copy.replace('#183480', 'var(--action)'));
  assert.doesNotMatch(fixed, /#183480/);
  assert.match(fixed, /parts.css:2:.*var\(--action\)/);
});
