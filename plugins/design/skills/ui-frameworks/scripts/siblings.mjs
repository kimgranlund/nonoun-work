// Finds the parts of ui-colors, ui-geometry and ui-materials that this skill's scripts read.
//
//   import { sibling } from './siblings.mjs';
//   sibling('ui-geometry/scripts/derive.mjs')   the absolute path of that file in the first folder that has it
//
// The folders are tried in this order: the one SKILLS_DIR names, when set, to use other versions of those skills; then
// scripts/peers/, the generated copies this skill ships. When neither has the file, the error names each place tried.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));

/** The folders a sibling skill is looked up in, in order, without repeats. */
export function skillDirs() {
  const dirs = [];
  if (process.env.SKILLS_DIR) dirs.push(path.resolve(process.env.SKILLS_DIR));
  dirs.push(path.join(here, 'peers'));
  return [...new Set(dirs)];
}

/** The absolute path of `rel` (a path that starts with the sibling skill's name) in the first folder that has it. */
export function sibling(rel) {
  const tried = skillDirs().map((dir) => path.join(dir, rel));
  const found = tried.find((file) => fs.existsSync(file));
  if (found) return found;
  throw new Error(`cannot find the sibling skill file ${rel}; tried:\n${tried.map((file) => `  ${file}`).join('\n')}\nCopy scripts/peers/ from this skill again, or set SKILLS_DIR to the folder that holds the sibling skill.`);
}
