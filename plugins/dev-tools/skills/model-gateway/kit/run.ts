// node kit/run.ts [file]: runs the kit against the gateway that the file connects, without one against ours.
// It calls no provider and costs nothing. It ends with 1 when a check is red.

import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { runKit } from './checks.ts';
import type { Subject } from './checks.ts';

const file = process.argv[2];
const { default: subject }: { default: Subject } = await import(file ? pathToFileURL(resolve(file)).href : './ours.ts');
const results = await runKit(subject);
for (const { check, format, problem, skipped } of results) {
  if (problem !== undefined) console.log(`RED ${format}: ${check}\n    ${problem}`);
  else console.log(`${skipped ? '-- ' : 'ok '} ${format}: ${check}${skipped ? ` (not checked: ${skipped})` : ''}`);
}
const checked = results.filter(({ skipped }) => !skipped);
const red = checked.filter(({ problem }) => problem !== undefined).length;
console.log(`${subject.name}: ${checked.length - red} of ${checked.length} checks hold`);
process.exitCode = red > 0 ? 1 : 0;
