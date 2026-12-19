// Shared by check-jig.mjs and check-token-inventory.mjs: where the page is, and Playwright from the run folder.
import { existsSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { pathToFileURL } from "node:url";

// Thrown when a check cannot run at all: the scripts print "cannot check: <reason>" and exit 2.
export class CannotCheck extends Error {}

export function locate(target) {
  if (/^https?:\/\//.test(target)) return { url: target, folder: null };
  const file = path.resolve(target);
  if (!existsSync(file)) throw new CannotCheck(`no such page: ${file}`);
  return { url: pathToFileURL(file).href, folder: path.dirname(file) };
}

export function loadPlaywright(folders) {
  for (const folder of folders) {
    try {
      return createRequire(folder + path.sep)("playwright");
    } catch (error) {
      if (error.code !== "MODULE_NOT_FOUND") throw new CannotCheck(`playwright failed to load from ${folder}: ${error.message}`);
    }
  }
  throw new CannotCheck(`playwright does not resolve from ${folders.join(" or ")}; run this from a project that has it installed`);
}
