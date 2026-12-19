#!/usr/bin/env node
// Check a rendered token reference against the token source it documents and the components that use it, in Chromium.
//
//   node check-token-inventory.mjs <page.html or http URL>
//     prints one line per check: "pass <id> <detail>", "fail <id> <detail>" or "skip <id> <detail>"
//     exit 0  nothing failed
//     exit 1  a check failed
//     exit 2  prints "cannot check: <reason>" (no Playwright, no browser, the page does not load, no token source)
//   node check-token-inventory.mjs --fixtures [<cases.json>]
//     copies the example a cases file names (default fixtures/token-inventory.json) into a fresh folder for each case,
//     applies that case's edits, checks it, and compares the failing ids with the case's expect list.
//     exit 0  every case failed exactly the ids it expects, and a case that expects none printed no skip line
//
// Playwright is not shipped with the skill. It is loaded from the folder you run this in, then from the page's folder.
//
// The page marks what is checked:
//   <link rel="stylesheet" data-token-source> or <style data-token-source>   the declarations: the inventory's scope.
//       A "/* group: <name> */" comment names the semantic group of the declarations after it, up to the next one
//       or the end of the top-level block. A name declared again under another selector (a theme) is an override.
//   [data-token-reference]                    one root. data-token-themes="light dark" names each theme, mounted as
//                                              data-theme on <html>; data-token-exclude="--a --b" names declared names
//                                              left out on purpose.
//   [data-token="--name"]                     one reference row inside the root, in a [data-token-group="<group>"].
//                                              Rows inside [data-token-example] are samples and never count.
//   [data-token-value] / [data-token-value="<theme>"]   the value the row shows, in every theme or in that one.
//   [data-token-copy]                         the row's copy control. Pressing it must copy exactly var(--name).
//   [data-token-requires="<property>:--name ..."]   anywhere on the page: a component whose property must follow the token.
//
// The checks:
//   load        no console error and no uncaught page error, from navigation to the end of the run
//   source      the token source has declarations, and each excluded name is declared
//   missing     every declared name in scope has a reference row
//   duplicate   no name has more than one reference row (rows are counted, never deduplicated)
//   undeclared  every reference row names a declared name in scope (a removed token still documented fails here)
//   group       each row sits in the group its source declaration names
//   value       in each mounted theme, the value a row shows equals the token resolved inside that theme
//   copy        each row's copy control copies var(--name) for that row's name
//   usage       each required property moves when its token is set to a probe value on the component, then restored

import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { CannotCheck, loadPlaywright, locate } from "./browser.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const USAGE = "usage: node check-token-inventory.mjs <page.html or http URL> | --fixtures [<cases.json>]";

function parseArgs(args) {
  if (args[0] === "--fixtures" && args.length <= 2) return { fixtures: path.resolve(args[1] ?? path.join(HERE, "fixtures/token-inventory.json")) };
  if (args.length === 1 && !args[0].startsWith("--")) return { target: args[0] };
  throw new CannotCheck(USAGE);
}

// Every custom property declared in a stylesheet's text: name, the selector it sits under, and its group.
function parseSource(text) {
  const decls = [];
  const stack = [];
  let group = null;
  let buffer = "";
  let i = 0;
  while (i < text.length) {
    if (text.startsWith("/*", i)) {
      const end = text.indexOf("*/", i + 2);
      const mark = text.slice(i + 2, end < 0 ? text.length : end).match(/^\s*group:\s*([\w-]+)/);
      if (mark) group = mark[1];
      i = end < 0 ? text.length : end + 2;
      continue;
    }
    const c = text[i];
    if (c === "{") {
      stack.push(buffer.trim());
      buffer = "";
    } else if (c === "}") {
      stack.pop();
      if (stack.length === 0) group = null;
      buffer = "";
    } else if (c === ";") {
      buffer = "";
    } else if (c === ":" && stack.length && /^--[\w-]+$/.test(buffer.trim())) {
      decls.push({ name: buffer.trim(), selector: stack.at(-1), group });
      let depth = 0;
      for (i += 1; i < text.length; i += 1) {
        if (text[i] === "(") depth += 1;
        else if (text[i] === ")") depth -= 1;
        else if ((text[i] === ";" || text[i] === "}") && depth <= 0) break;
      }
      buffer = "";
      continue;
    } else {
      buffer += c;
    }
    i += 1;
  }
  return decls;
}

async function readSheet(href) {
  const url = new URL(href);
  if (url.protocol === "file:") return readFileSync(fileURLToPath(url), "utf8");
  const response = await fetch(url);
  if (!response.ok) throw new CannotCheck(`token source ${href} answered ${response.status}`);
  return response.text();
}

// Installed before the page runs: records what a copy control writes, through the async clipboard or a copy event.
function recordCopies() {
  window.__tokenCopies = [];
  const keep = (text) => window.__tokenCopies.push(String(text));
  const clipboard = {
    writeText: (text) => (keep(text), Promise.resolve()),
    readText: () => Promise.resolve(window.__tokenCopies.at(-1) ?? ""),
    write: async (items) => {
      for (const item of items) if (item.types.includes("text/plain")) keep(await (await item.getType("text/plain")).text());
    },
  };
  Object.defineProperty(Navigator.prototype, "clipboard", { get: () => clipboard, configurable: true });
  const setData = DataTransfer.prototype.setData;
  DataTransfer.prototype.setData = function (type, value) {
    if (/^text(\/plain)?$/i.test(type)) keep(value);
    return setData.call(this, type, value);
  };
}

// Page-side helpers, installed once per page: a value's kind, and a value resolved to a comparable form in a host.
function installHelpers() {
  const PROBES = { color: "color", length: "margin-left", number: "flex-grow" };
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  const rgba = (color) => {
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, 1, 1);
    const d = ctx.getImageData(0, 0, 1, 1).data;
    return `rgba(${d[0]}, ${d[1]}, ${d[2]}, ${d[3]})`;
  };
  const kindOf = (value) => Object.keys(PROBES).find((kind) => CSS.supports(PROBES[kind], value)) ?? "text";
  // The computed form of value as a <kind>, read on a probe inside host, so a theme on any ancestor applies.
  const resolve = (host, kind, value) => {
    if (kind === "text") return value.trim();
    const probe = document.createElement("span");
    probe.style.cssText = "position:absolute;visibility:hidden";
    probe.style.setProperty(PROBES[kind], value);
    host.append(probe);
    const out = getComputedStyle(probe).getPropertyValue(PROBES[kind]);
    probe.remove();
    return kind === "color" ? rgba(out) : out;
  };
  const describe = (el) => `${el.tagName.toLowerCase()}${el.classList.length ? "." + [...el.classList].join(".") : ""} "${el.textContent.trim().slice(0, 24)}"`;
  window.__tokenHelpers = { PROBES, rgba, kindOf, resolve, describe };
}

const mount = (page, theme) =>
  page.evaluate((theme) => {
    if (theme === null) document.documentElement.removeAttribute("data-theme");
    else document.documentElement.setAttribute("data-theme", theme);
    return new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
  }, theme);

const list = (items, more = "") => items.join(", ") + more;

async function runChecks(page, url) {
  const results = [];
  const record = (status, id, detail) => results.push({ status, id, detail });
  const problems = [];
  page.on("console", (message) => {
    if (message.type() === "error") problems.push(`console error: ${message.text()}`);
  });
  page.on("pageerror", (error) => problems.push(`page error: ${error.message}`));
  try {
    await page.goto(url, { waitUntil: "load" });
  } catch (error) {
    throw new CannotCheck(`the page did not load: ${error.message.split("\n")[0]}`);
  }
  await page.evaluate(installHelpers);

  const shape = await page.evaluate(() => {
    const roots = document.querySelectorAll("[data-token-reference]");
    if (roots.length !== 1) return { error: `${roots.length} [data-token-reference] elements, expected 1` };
    const root = roots[0];
    const words = (name) => (root.getAttribute(name) ?? "").trim().split(/\s+/).filter(Boolean);
    const rows = Array.from(root.querySelectorAll("[data-token]"))
      .filter((el) => !el.closest("[data-token-example]"))
      .map((el) => ({ name: el.getAttribute("data-token"), group: el.closest("[data-token-group]")?.getAttribute("data-token-group") ?? null }));
    const sources = Array.from(document.querySelectorAll("[data-token-source]"), (el) =>
      el.tagName === "LINK" ? { href: el.href } : { text: el.textContent },
    );
    return { rows, sources, themes: words("data-token-themes"), exclude: words("data-token-exclude"), originalTheme: document.documentElement.getAttribute("data-theme") };
  });
  if (shape.error) throw new CannotCheck(shape.error);
  if (!shape.sources.length) throw new CannotCheck("no [data-token-source] stylesheet names the declarations");

  // source
  const decls = [];
  for (const source of shape.sources) decls.push(...parseSource(source.text ?? (await readSheet(source.href))));
  const sourceGroup = new Map();
  const selectors = new Map();
  for (const decl of decls) {
    if (!sourceGroup.has(decl.name)) sourceGroup.set(decl.name, decl.group);
    selectors.set(decl.name, new Set([...(selectors.get(decl.name) ?? []), decl.selector]));
  }
  const excluded = new Set(shape.exclude);
  const declared = [...sourceGroup.keys()].filter((name) => !excluded.has(name));
  const overrides = [...selectors].filter(([, s]) => s.size > 1).map(([name]) => name);
  const staleExclusions = shape.exclude.filter((name) => !sourceGroup.has(name));
  if (!decls.length) record("fail", "source", "the token source declares no custom property");
  else if (staleExclusions.length) record("fail", "source", `excluded but not declared: ${list(staleExclusions)}`);
  else record("pass", "source", `${decls.length} declarations, ${declared.length} names in scope, ${overrides.length} overridden in a theme, ${excluded.size} excluded`);

  // missing, duplicate, undeclared: rows counted as rendered, never deduplicated
  const counts = new Map();
  for (const row of shape.rows) counts.set(row.name, (counts.get(row.name) ?? 0) + 1);
  const inScope = new Set(declared);
  const missing = declared.filter((name) => !counts.has(name));
  const tally = ` (${shape.rows.length} rows for ${declared.length} declared names${shape.rows.length === declared.length ? ": a count alone would pass" : ""})`;
  if (missing.length) record("fail", "missing", `declared but not documented: ${list(missing, tally)}`);
  else record("pass", "missing", `all ${declared.length} declared names have a row`);
  const duplicates = [...counts].filter(([, n]) => n > 1);
  if (duplicates.length) record("fail", "duplicate", `more than one row: ${list(duplicates.map(([name, n]) => `${name} (${n} rows)`), tally)}`);
  else record("pass", "duplicate", `${shape.rows.length} rows, one per name`);
  const undeclared = [...counts.keys()].filter((name) => !inScope.has(name));
  if (undeclared.length) record("fail", "undeclared", `documented but not declared in scope: ${list(undeclared.map((name) => (excluded.has(name) ? `${name} (excluded)` : name)))}`);
  else record("pass", "undeclared", "every row names a declared token");

  // group
  const misplaced = shape.rows.filter((row) => inScope.has(row.name) && sourceGroup.get(row.name) !== null && row.group !== sourceGroup.get(row.name));
  if (misplaced.length) record("fail", "group", list(misplaced.map((row) => `${row.name} is under ${row.group ?? "no group"}, the source puts it in ${sourceGroup.get(row.name)}`)));
  else record("pass", "group", `every row in its source group (${[...new Set(declared.map((name) => sourceGroup.get(name)))].join(", ")})`);

  // value: each theme mounted in turn; shown and token both resolved on a probe inside the row
  const themes = shape.themes.length ? shape.themes : [null];
  const wrong = [];
  let compared = 0;
  for (const theme of themes) {
    if (theme !== null) await mount(page, theme);
    const out = await page.evaluate(
      ({ theme, scope }) => {
        const { PROBES, kindOf, resolve } = window.__tokenHelpers;
        const faults = [];
        let n = 0;
        for (const row of document.querySelector("[data-token-reference]").querySelectorAll("[data-token]")) {
          const name = row.getAttribute("data-token");
          if (row.closest("[data-token-example]") || !scope.includes(name)) continue;
          const at = theme === null ? "" : ` in ${theme}`;
          const cells = Array.from(row.querySelectorAll("[data-token-value]"));
          const cell = cells.find((c) => c.getAttribute("data-token-value") === theme) ?? cells.find((c) => !c.getAttribute("data-token-value"));
          if (!cell) {
            faults.push(`${name} shows no value${at}`);
            continue;
          }
          const raw = getComputedStyle(row).getPropertyValue(name).trim();
          const kind = kindOf(raw);
          const shown = cell.textContent.trim();
          n += 1;
          if (kind !== "text" && !CSS.supports(PROBES[kind], shown)) {
            faults.push(`${name}${at} shows "${shown}", not a ${kind}`);
            continue;
          }
          const want = resolve(row, kind, kind === "text" ? raw : `var(${name})`);
          const got = resolve(row, kind, shown);
          if (want !== got) faults.push(`${name}${at} shows ${shown} (${got}), the token resolves to ${want}`);
        }
        return { faults, n };
      },
      { theme, scope: declared },
    );
    wrong.push(...out.faults);
    compared += out.n;
  }
  await mount(page, shape.originalTheme);
  const themeNote = themes[0] === null ? "the page's own theme" : `themes ${themes.join(", ")}`;
  if (wrong.length) record("fail", "value", list(wrong));
  else record("pass", "value", `${compared} shown values equal their tokens, resolved in ${themeNote}`);

  // copy
  const copy = await page.evaluate(async () => {
    const faults = [];
    let n = 0;
    const rows = Array.from(document.querySelector("[data-token-reference]").querySelectorAll("[data-token]")).filter((el) => !el.closest("[data-token-example]"));
    if (!rows.some((row) => row.querySelector("[data-token-copy]"))) return { none: true };
    for (const row of rows) {
      const name = row.getAttribute("data-token");
      const control = row.querySelector("[data-token-copy]");
      if (!control) {
        faults.push(`${name} has no copy control`);
        continue;
      }
      const before = window.__tokenCopies.length;
      control.click();
      await new Promise((done) => setTimeout(done, 0));
      const copied = window.__tokenCopies.slice(before).at(-1);
      n += 1;
      if (copied === undefined) faults.push(`${name}: copy wrote nothing`);
      else if (copied !== `var(${name})`) faults.push(`${name}: copy wrote "${copied}", expected "var(${name})"`);
    }
    return { faults, n };
  });
  if (copy.none) record("skip", "copy", "no row has a [data-token-copy] control");
  else if (copy.faults.length) record("fail", "copy", list(copy.faults));
  else record("pass", "copy", `${copy.n} copy controls each wrote var(--name) for their row`);

  // usage: perturb the token on the component itself, so only a property that reads it can move
  const bypass = [];
  let pairs = 0;
  for (const theme of themes) {
    if (theme !== null) await mount(page, theme);
    const out = await page.evaluate((theme) => {
      const { kindOf, resolve, rgba, describe } = window.__tokenHelpers;
      const SENTINEL = { color: "rgb(1, 2, 3)", length: "37px", number: "7" };
      const faults = [];
      let n = 0;
      const at = theme === null ? "" : ` in ${theme}`;
      for (const el of document.querySelectorAll("[data-token-requires]")) {
        for (const pair of el.getAttribute("data-token-requires").trim().split(/\s+/)) {
          const [property, token] = pair.split(":");
          const raw = getComputedStyle(el).getPropertyValue(token ?? "").trim();
          if (!property || !token || !raw) {
            faults.push(`${describe(el)} requires "${pair}", which names no declared token`);
            continue;
          }
          const kind = kindOf(raw);
          if (kind === "text") {
            faults.push(`${describe(el)}: ${token} is "${raw}", not a colour, length or number to probe`);
            continue;
          }
          const value = el.style.getPropertyValue(token);
          const priority = el.style.getPropertyPriority(token);
          el.style.setProperty(token, SENTINEL[kind]);
          const computed = getComputedStyle(el).getPropertyValue(property);
          const got = kind === "color" ? rgba(computed) : computed;
          const want = resolve(el, kind, SENTINEL[kind]);
          if (value) el.style.setProperty(token, value, priority);
          else el.style.removeProperty(token);
          n += 1;
          if (got !== want) faults.push(`${describe(el)} ${property} does not follow ${token}${at} (stays ${computed})`);
        }
      }
      return { faults, n };
    }, theme);
    bypass.push(...out.faults);
    pairs += out.n;
  }
  await mount(page, shape.originalTheme);
  if (!pairs && !bypass.length) record("skip", "usage", "no [data-token-requires] component on the page");
  else if (bypass.length) record("fail", "usage", list([...new Set(bypass)]));
  else record("pass", "usage", `${pairs} required properties followed their token, in ${themeNote}`);

  if (problems.length) results.unshift({ status: "fail", id: "load", detail: problems.join("; ") });
  else results.unshift({ status: "pass", id: "load", detail: "no console error, no page error" });
  return results;
}

async function checkPage(browser, url) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  try {
    await context.addInitScript(recordCopies);
    return await runChecks(await context.newPage(), url);
  } finally {
    await context.close();
  }
}

// Each case starts from a clean copy of the example; each edit must match its file exactly once.
async function runFixtures(browser, file) {
  let spec;
  try {
    spec = JSON.parse(readFileSync(file, "utf8"));
  } catch (error) {
    throw new CannotCheck(`cannot read ${file}: ${error.message}`);
  }
  const example = path.resolve(path.dirname(file), spec.example);
  let bad = 0;
  for (const kase of spec.cases) {
    const dir = mkdtempSync(path.join(tmpdir(), "token-inventory-"));
    try {
      cpSync(example, dir, { recursive: true });
      const faults = [];
      for (const edit of kase.edits) {
        const target = path.join(dir, edit.file);
        const text = readFileSync(target, "utf8");
        const hits = text.split(edit.from).length - 1;
        if (hits !== 1) faults.push(`edit in ${edit.file} matches ${hits} times, expected once: ${JSON.stringify(edit.from)}`);
        else writeFileSync(target, text.replace(edit.from, edit.to));
      }
      let lines = [];
      if (!faults.length) {
        const results = await checkPage(browser, pathToFileURL(path.join(dir, spec.page)).href);
        lines = results.map((r) => `${r.status} ${r.id} ${r.detail}`);
        const failed = results.filter((r) => r.status === "fail").map((r) => r.id);
        const want = [...kase.expect].sort();
        if (failed.slice().sort().join(" ") !== want.join(" ")) faults.push(`failed [${failed.join(" ")}], expected [${want.join(" ")}]`);
        if (!want.length && results.some((r) => r.status === "skip")) faults.push("a check skipped on the valid case");
      }
      if (faults.length) bad += 1;
      console.log(`${faults.length ? "BAD " : "ok  "} ${kase.name}: ${faults.length ? faults.join("; ") : kase.expect.length ? `fails ${kase.expect.join(" and ")} as expected` : "passes as expected"}`);
      for (const line of lines) console.log(`       ${line}`);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  }
  console.log(`token inventory fixtures: ${spec.cases.length} cases, ${bad} not as expected`);
  return bad ? 1 : 0;
}

async function main(args) {
  const options = parseArgs(args);
  const where = options.target ? locate(options.target) : { url: null, folder: null };
  const { chromium } = loadPlaywright([process.cwd(), where.folder].filter(Boolean));
  let browser;
  try {
    browser = await chromium.launch();
  } catch (error) {
    throw new CannotCheck(`Chromium did not start: ${error.message.split("\n")[0]}`);
  }
  try {
    if (options.fixtures) return await runFixtures(browser, options.fixtures);
    const results = await checkPage(browser, where.url);
    for (const result of results) console.log(`${result.status} ${result.id} ${result.detail}`);
    return results.some((result) => result.status === "fail") ? 1 : 0;
  } finally {
    await browser.close();
  }
}

main(process.argv.slice(2)).then(
  (code) => {
    process.exitCode = code;
  },
  (error) => {
    console.log(`cannot check: ${error instanceof CannotCheck ? error.message : (error.stack ?? error)}`);
    process.exitCode = 2;
  },
);
