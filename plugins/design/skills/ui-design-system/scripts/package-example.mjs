import './node-version.mjs';
// The build command of assets/example/guide-package.json: writes the example and its guide into OUTPUT.
//   node scripts/package-example.mjs OUTPUT REVISION
import { execFileSync } from 'node:child_process';
import { cpSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { generate } from './generate.mjs';

const base = fileURLToPath(new URL('../', import.meta.url));
const [output, revision] = process.argv.slice(2);
const { source } = JSON.parse(readFileSync(join(base, 'assets/example/guide-package.json'), 'utf8'));
const data = JSON.parse(execFileSync(process.execPath, [join(base, 'scripts/example.mjs'), '--shared-label']));
data.revision = revision;
data.components[0].example = 'index.html#compact.dark.failed';
// The whole example goes beside the guide. The plan decides which of its files are packed.
cpSync(join(base, 'assets/example'), join(output, 'example'), { recursive: true });
generate(data, join(output, 'example'), join(output, 'guide'), {
  linkExamples: true,
  sourceUrl: (path) => source.replace('{revision}', revision).replace('{path}', 'assets/example/' + path),
});
