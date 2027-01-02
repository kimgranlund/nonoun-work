import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const read = file => readFileSync(new URL('../' + file, import.meta.url), 'utf8').replaceAll('\r\n', '\n');

test('the combined job leads to the repair guide and leaves a single state in scope', () => {
  const skill = read('SKILL.md');
  assert.ok(skill.includes('(references/foundations.md#combined-brand-and-ui-guide)'));
  assert.match(read('references/foundations.md'), /^## Combined brand and UI guide$/m);
  assert.ok(skill.includes('(references/repair-guide.md)'));
  assert.match(skill, /pressed state of this button.*Skip strategy and territory work/);
});

test('every opening link reaches a distinct decision in the same source', () => {
  const guide = read('references/repair-guide.md');
  const source = read('references/repair-foundation.md');
  const opening = guide.split('\n## ')[0];
  const destinations = [...opening.matchAll(/\]\(repair-foundation\.md#([a-z0-9-]+)\)/g)].map(m => m[1]);
  assert.deepEqual(destinations, ['decision-7', 'idea', 'audience', 'promise', 'pillars',
    'creative-territories', 'voice', 'unresolved-decisions']);
  const sections = source.split('\n## ').slice(1);
  for (const id of destinations) {
    const matches = sections.filter(s => s.split('\n')[0].toLowerCase().replaceAll(' ', '-') === id);
    assert.equal(matches.length, 1, id);
    assert.ok(matches[0].split('\n').slice(1).join('\n').trim(), id);
  }
});

test('a changed source flags the static examples even when links still resolve', () => {
  const source = read('references/repair-foundation.md');
  // Refresh only after checking the card, review, error and email against the new decisions.
  const revision = '3dff2d607327f0711c738576596ee74139568c9be22102caae2a326cbbd05c51';
  const stale = text => createHash('sha256').update(text).digest('hex') !== revision;
  assert.equal(stale(source), false, 'Foundation drift: recheck repair-guide.md against repair-foundation.md');
  assert.equal(stale(source.replace('each revised estimate', 'only the first estimate')), true);
});

test('the specialist handoff leads back to the review rule, layout and voice', () => {
  const route = 'references/foundations.md#carry-decisions-between-steps';
  assert.ok(read('SKILL.md').includes('(' + route + ')'));
  const handoff = read('references/foundations.md').split('## Carry decisions between steps\n')[1]?.split('\n## ')[0];
  assert.ok(handoff);
  assert.ok(handoff.includes('(repair-guide.md)'));
  const source = read('references/repair-foundation.md');
  for (const heading of ['Decision 7', 'Creative territories', 'Voice']) {
    const anchor = heading.toLowerCase().replaceAll(' ', '-');
    assert.ok(handoff.includes('(repair-foundation.md#' + anchor + ')'), heading);
    assert.ok(source.includes('\n## ' + heading + '\n'), heading);
  }
});
