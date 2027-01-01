#!/usr/bin/env node
import './node-version.mjs';
// Check that a page meets the jig contract, in Chromium.
//
//   node check-jig.mjs <page.html or http URL> [--save <file>]
//     prints one line per check: "pass <id> <detail>", "fail <id> <detail>" or "skip <id> <detail>",
//     and for effects one line per probe, which can also be "unchecked effects <detail>"
//     exit 0  nothing failed
//     exit 1  a check failed
//     exit 2  prints "cannot check: <reason>" (no Playwright, no browser, the page does not load)
//   node check-jig.mjs --fixtures <group> [<cases.json>]
//     runs one named group (round-trip, view, effects) of fixtures/jig.json: each case is a fresh copy of the example with
//     that case's edits, checked, and compared with the failing ids and lines it expects.
//     exit 0  every case is as expected
//     exit 1  a case is not
//     exit 2  no such group, or a group with no cases
//
// Playwright is not shipped with the skill. It is loaded from the folder you run this in,
// then from the page's folder, so run it from a project that has Playwright installed.
//
// The checks:
//   load         no console error and no uncaught page error, from navigation to the end of the run
//   markers      one [data-jig] with a known kind, one [data-jig-canvas], at least one [data-jig-constant]
//   changeset    window.jig.changeSet() validates, its kind equals data-jig, and changes is empty at load
//   edit         ArrowUp in the first visible number constant gives exactly one change, with that control's path
//   refuse-base  importSet refuses that change set once its base identity is altered, and applies nothing
//   refuse-from  importSet refuses it once the first change's from is altered, and applies nothing
//   round-trip   on a fresh, isolated load of the page, still at its base, importSet takes the unaltered change set and the
//                export after it is the same, apart from createdAt and context
//   view         with that edit in place, each [data-jig-view] control and a smaller window change the canvas
//                but not the export: everything apart from createdAt (export time) and context (the viewpoint) is unchanged.
//                A select is tried at every enabled option, then at the one it started on.
//   effects      each consumer window.jig.probes declares for the edited path shows its expected value on the canvas before
//                and after that edit. Judged apart from edit: a valid export can sit beside a stale canvas. "unchecked" marks
//                a path with no probe, a path this run does not edit, and a probe for another context; it fails nothing.
// With --save, the change set captured by the edit check is written to the file.

import { writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { CannotCheck, loadPlaywright, locate } from "./browser.mjs";
import { readCases, runCases } from "./run-fixtures.mjs";
import { validate } from "./validate-changeset.mjs";

const CASES = path.join(path.dirname(fileURLToPath(import.meta.url)), "fixtures/jig.json");
const USAGE = "usage: node check-jig.mjs <page.html or http URL> [--save <file>] | --fixtures <group> [<cases.json>]";
const VIEWPORT = { width: 1280, height: 800 };
const KINDS = ["system", "component", "layout", "theme"];
const NUMBER_CONTROL = "input[type=number], [role=spinbutton]";
// The only fields a view change may move: the export time and the viewpoint itself.
const VOLATILE = ["createdAt", "context"];
const VIEW_CONTROL = "input, select, button";
// Layout snaps boxes to 1/64 px, so a number read from the canvas may be this far from the declared one.
const TOLERANCE = 0.02;
// How long a transition on the canvas may run before it is measured as it stands.
const SETTLE_LIMIT = 2000;
const NARROW = { width: 640, height: 800 };

function parseArgs(args) {
  if (args[0] === "--fixtures" && args[1] && !args[1].startsWith("--") && args.length <= 3) return { group: args[1], cases: path.resolve(args[2] ?? CASES) };
  let target = null;
  let save = null;
  for (let i = 0; i < args.length; i += 1) {
    if (args[i] === "--save" && args[i + 1]) save = args[(i += 1)];
    else if (target === null && !args[i].startsWith("--")) target = args[i];
    else throw new CannotCheck(USAGE);
  }
  if (target === null) throw new CannotCheck(USAGE);
  return { target, save };
}

function equal(a, b) {
  if (a === b) return true;
  if (a === null || b === null || typeof a !== "object" || typeof b !== "object" || Array.isArray(a) !== Array.isArray(b)) return false;
  const keys = Object.keys(a);
  return keys.length === Object.keys(b).length && keys.every((key) => Object.hasOwn(b, key) && equal(a[key], b[key]));
}

// A copy of the change set that claims another base. Null when it names no identity to alter.
function withAlteredBase(set) {
  const copy = structuredClone(set);
  let altered = false;
  for (const key of ["sha256", "version", "revision"]) {
    const value = copy.base?.[key];
    if (typeof value !== "string" || value === "") continue;
    copy.base[key] = key === "sha256" ? (value[0] === "0" ? "1" : "0") + value.slice(1) : `${value}-altered`;
    altered = true;
  }
  return altered ? copy : null;
}

// A copy whose first change claims another starting value, one that still differs from its to.
function withAlteredFrom(set) {
  const copy = structuredClone(set);
  const change = copy.changes[0];
  if (typeof change.from === "number") change.from = [change.from - 1, change.from + 1].find((value) => value !== change.to);
  else change.from = `${change.from}-altered`;
  return copy;
}

// The change set without its volatile fields: what a view change must leave alone.
function semantic(set) {
  const copy = { ...set };
  for (const key of VOLATILE) delete copy[key];
  return copy;
}

// The top-level fields where two change sets differ, ignoring the volatile ones.
function moved(a, b) {
  const sa = semantic(a);
  const sb = semantic(b);
  return [...new Set([...Object.keys(sa), ...Object.keys(sb)])].filter((key) => !equal(sa[key], sb[key]));
}

// What the canvas looks like, as data: its box, text and markup, and the paint, transform and scroll of it and every ancestor.
const viewPrint = (page) =>
  page.evaluate(() => {
    const canvas = document.querySelector("[data-jig-canvas]");
    const box = canvas.getBoundingClientRect();
    const chain = [];
    for (let el = canvas; el; el = el.parentElement) {
      const s = getComputedStyle(el);
      chain.push([s.backgroundColor, s.backgroundImage, s.transform, s.scale, s.translate, s.zoom, el.scrollLeft, el.scrollTop]);
    }
    return JSON.stringify({ box: [box.x, box.y, box.width, box.height], window: [innerWidth, innerHeight, scrollX, scrollY], markup: canvas.outerHTML, text: canvas.innerText, chain });
  });

const settle = (page) => page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));

const readSet = (page) =>
  page.evaluate(() => {
    if (!window.jig || typeof window.jig.changeSet !== "function") return { error: "window.jig.changeSet is not a function" };
    try {
      return { set: window.jig.changeSet() };
    } catch (error) {
      return { error: `window.jig.changeSet() threw: ${error && error.message}` };
    }
  });

const importAndRead = (page, set) =>
  page.evaluate((text) => {
    if (typeof window.jig.importSet !== "function") return { error: "window.jig.importSet is not a function" };
    try {
      const refusals = window.jig.importSet(text);
      const set = window.jig.changeSet();
      return { refusals, changes: set.changes, set };
    } catch (error) {
      return { error: `window.jig.importSet() threw: ${error && error.message}` };
    }
  }, JSON.stringify(set));

// Waits for the canvas to come to rest: two frames, then its running transitions and finite animations.
async function settleCanvas(page) {
  await settle(page);
  await page.evaluate((limit) => {
    const running = document.querySelector("[data-jig-canvas]")?.getAnimations({ subtree: true }) ?? [];
    const finite = running.filter((a) => a.playState === "running" && Number.isFinite(a.effect?.getComputedTiming().endTime));
    return Promise.race([Promise.allSettled(finite.map((a) => a.finished)), new Promise((done) => setTimeout(done, limit))]).then(() => {});
  }, SETTLE_LIMIT);
  await settle(page);
}

// window.jig.probes as data. Null when the jig declares none.
const readProbes = (page) =>
  page.evaluate(() => {
    try {
      return JSON.parse(JSON.stringify(window.jig.probes ?? null));
    } catch (error) {
      return { error: `window.jig.probes cannot be read: ${error && error.message}` };
    }
  });

// What is wrong with one probe's declaration, or null.
function probeFault(probe) {
  const isValue = (value) => Number.isFinite(value) || (typeof value === "string" && value !== "");
  const isObject = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
  if (!isObject(probe)) return "it is not an object";
  if (typeof probe.selector !== "string" || !probe.selector) return "it has no selector";
  if ((probe.property === undefined) === (probe.box === undefined)) return "name one of property or box";
  if (probe.property !== undefined && (typeof probe.property !== "string" || !probe.property)) return "property is not a CSS property name";
  if (probe.box !== undefined && probe.box !== "width" && probe.box !== "height") return "box is not width or height";
  if (!isValue(probe.before) || !isValue(probe.after)) return "before and after must each be a number or a string";
  if (probe.context !== undefined && !isObject(probe.context)) return "context is not an object";
  return null;
}

// Each probe's value on every canvas element it selects. A pixel or bare number comes back as a number, the rest as text.
const measure = (page, probes) =>
  page.evaluate((probes) => {
    const canvas = document.querySelector("[data-jig-canvas]");
    return probes.map(({ selector, property, box }) => {
      try {
        return {
          values: Array.from(canvas.querySelectorAll(selector), (el) => {
            if (box) return el.getBoundingClientRect()[box];
            const text = getComputedStyle(el).getPropertyValue(property).trim();
            return /^-?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?(px)?$/i.test(text) ? parseFloat(text) : text;
          }),
        };
      } catch (error) {
        return { error: error.message };
      }
    });
  }, probes);

const matches = (seen, want) => (typeof want === "number" ? typeof seen === "number" && Math.abs(seen - want) <= TOLERANCE : String(seen) === want || (typeof seen === "number" && `${seen}px` === want));

const pairs = (object, keys) => keys.map((key) => `${key}=${typeof object[key] === "string" ? object[key] : JSON.stringify(object[key])}`).join(", ");

// The probes for the edited path, sorted before the edit: results that need no measurement, and the ones to measure.
function sortProbes(declared, path, context) {
  const early = [];
  const live = [];
  const note = (status, detail) => early.push({ status, id: "effects", detail });
  if (declared?.error) note("fail", declared.error);
  else if (declared !== null && (typeof declared !== "object" || Array.isArray(declared))) note("fail", "window.jig.probes is not an object keyed by path");
  else {
    const all = declared ?? {};
    const own = Object.hasOwn(all, path) ? all[path] : [];
    if (!Array.isArray(own)) note("fail", `${path} is not a list of probes`);
    else if (!own.length) note("unchecked", `${path}: window.jig.probes declares nothing for it`);
    else {
      own.forEach((probe, i) => {
        const fault = probeFault(probe);
        if (fault) return note("fail", `${path} probe ${i + 1} is malformed: ${fault}`);
        const keys = Object.keys(probe.context ?? {});
        const name = `${path} ${probe.selector} ${probe.box ? `box ${probe.box}` : probe.property}${keys.length ? ` in ${pairs(probe.context, keys)}` : ""}`;
        if (!keys.every((key) => equal(probe.context[key], context[key]))) return note("unchecked", `${name}: the canvas is at ${pairs(context, keys)}`);
        live.push({ ...probe, name });
      });
    }
    for (const other of Object.keys(all)) {
      if (other !== path) note("unchecked", `${other}: ${all[other]?.length ?? 0} probes not run, this check edits ${path}`);
    }
  }
  return { early, live };
}

// One probe's verdict. Every element it selects must match, before and after.
function judge(probe, before, after) {
  const line = (status, seen) => ({ status, id: "effects", detail: `${probe.name}: expected ${probe.before} to ${probe.after}, observed ${seen}` });
  if (before.error || after.error) return { status: "fail", id: "effects", detail: `${probe.name}: ${before.error ?? after.error}` };
  if (!before.values.length && !after.values.length) return line("fail", "no such element on the canvas");
  if (before.values.length !== after.values.length) return line("fail", `${before.values.length} elements before and ${after.values.length} after`);
  const moves = before.values.map((value, i) => ({ text: `${value} to ${after.values[i]}`, ok: matches(value, probe.before) && matches(after.values[i], probe.after) }));
  const wrong = moves.filter((move) => !move.ok);
  const shown = [...new Set((wrong.length ? wrong : moves).map((move) => move.text))].join("; ");
  const share = moves.length > 1 ? ` on ${wrong.length || moves.length} of ${moves.length} elements` : "";
  return line(wrong.length ? "fail" : "pass", shown + share);
}

// Imports the exported set into a fresh page that shares nothing with the edited one, and says what is wrong, or null.
async function importOnFreshPage(browser, url, exported, watch) {
  const context = await browser.newContext({ viewport: VIEWPORT });
  try {
    const page = await context.newPage();
    watch(page);
    await page.goto(url, { waitUntil: "load" });
    await settle(page);
    const base = await readSet(page);
    if (base.error) return `on a fresh page ${base.error}`;
    const faults = validate(base.set);
    if (faults.length) return `on a fresh page the change set is not valid: ${faults.join("; ")}`;
    if (base.set.changes.length) return `a fresh page starts with ${base.set.changes.length} changes, so an import proves nothing`;
    if (!equal(base.set.base, exported.base)) return "a fresh page names another base than the export";
    const out = await importAndRead(page, exported);
    if (out.error) return out.error;
    if (!Array.isArray(out.refusals)) return "importSet did not return an array";
    if (out.refusals.length) return `importSet refused its own export: ${out.refusals[0]}`;
    await settle(page);
    const after = await readSet(page);
    if (after.error) return `after import ${after.error}`;
    const lost = moved(after.set, exported);
    return lost.length ? `after import on a fresh page the export differs in ${lost.join(", ")}` : null;
  } catch (error) {
    return `the fresh page failed: ${error.message.split("\n")[0]}`;
  } finally {
    await context.close();
  }
}

async function runChecks(page, url, save) {
  const results = [];
  const record = (status, id, detail) => results.push({ status, id, detail });
  // A set: the fresh page of round-trip repeats what the first page said at load.
  const problems = new Set();
  const watch = (watched) => {
    watched.on("console", (message) => {
      if (message.type() === "error") problems.add(`console error: ${message.text()}`);
    });
    watched.on("pageerror", (error) => problems.add(`page error: ${error.message}`));
  };
  watch(page);

  try {
    await page.goto(url, { waitUntil: "load" });
  } catch (error) {
    throw new CannotCheck(`the page did not load: ${error.message.split("\n")[0]}`);
  }

  // markers
  const marks = await page.evaluate(() => ({
    kinds: Array.from(document.querySelectorAll("[data-jig]"), (el) => el.getAttribute("data-jig")),
    canvases: document.querySelectorAll("[data-jig-canvas]").length,
    constants: document.querySelectorAll("[data-jig-constant]").length,
  }));
  const markerFaults = [];
  if (marks.kinds.length !== 1) markerFaults.push(`${marks.kinds.length} [data-jig] elements, expected 1`);
  else if (!KINDS.includes(marks.kinds[0])) markerFaults.push(`data-jig is "${marks.kinds[0]}", expected one of ${KINDS.join(", ")}`);
  if (marks.canvases !== 1) markerFaults.push(`${marks.canvases} [data-jig-canvas] elements, expected 1`);
  if (marks.constants < 1) markerFaults.push("no [data-jig-constant]");
  if (markerFaults.length) record("fail", "markers", markerFaults.join("; "));
  else record("pass", "markers", `data-jig="${marks.kinds[0]}", 1 canvas, ${marks.constants} constant${marks.constants === 1 ? "" : "s"}`);

  // changeset
  const atLoad = await readSet(page);
  if (atLoad.error) {
    record("fail", "changeset", atLoad.error);
  } else {
    const faults = validate(atLoad.set);
    if (!faults.length && atLoad.set.kind !== marks.kinds[0]) faults.push(`kind is "${atLoad.set.kind}" but data-jig is "${marks.kinds[0]}"`);
    if (!faults.length && atLoad.set.changes.length !== 0) faults.push(`${atLoad.set.changes.length} changes at load, expected none`);
    if (faults.length) record("fail", "changeset", faults.join("; "));
    else record("pass", "changeset", `valid ${atLoad.set.$schema}, kind ${atLoad.set.kind}, no changes at load`);
  }

  // edit
  let exported = null;
  let effects = [{ status: "unchecked", id: "effects", detail: "no edit was made, so nothing was measured" }];
  if (atLoad.error) {
    record("skip", "edit", "no change set to read");
  } else {
    const picked = await page.evaluate((selector) => {
      for (const holder of document.querySelectorAll("[data-jig-constant]")) {
        const control = holder.matches(selector) ? holder : holder.querySelector(selector);
        if (!control || !control.checkVisibility({ visibilityProperty: true })) continue;
        control.focus();
        return { path: holder.getAttribute("data-jig-constant") };
      }
      return null;
    }, NUMBER_CONTROL);
    if (!picked) {
      record("skip", "edit", `no visible [data-jig-constant] is or contains ${NUMBER_CONTROL}`);
    } else {
      // The canvas is measured around the key press, and judged below whatever the export turns out to be.
      const probes = sortProbes(await readProbes(page), picked.path, atLoad.set?.context ?? {});
      await settleCanvas(page);
      const before = await measure(page, probes.live);
      await page.keyboard.press("ArrowUp");
      await settleCanvas(page);
      const shown = await measure(page, probes.live);
      effects = [...probes.live.map((probe, i) => judge(probe, before[i], shown[i])), ...probes.early];
      const after = await readSet(page);
      const faults = [];
      if (after.error) faults.push(after.error);
      else {
        faults.push(...validate(after.set));
        const changes = Array.isArray(after.set?.changes) ? after.set.changes : [];
        if (changes.length !== 1) faults.push(`${changes.length} changes after ArrowUp in ${picked.path}, expected 1`);
        else if (changes[0].path !== picked.path) faults.push(`the change is at ${changes[0].path}, but the control says ${picked.path}`);
      }
      if (faults.length) {
        record("fail", "edit", faults.join("; "));
      } else {
        exported = after.set;
        const change = exported.changes[0];
        let saved = "";
        if (save) {
          try {
            writeFileSync(save, `${JSON.stringify(exported, null, 2)}\n`);
          } catch (error) {
            throw new CannotCheck(`cannot write ${save}: ${error.message}`);
          }
          saved = `, saved to ${save}`;
        }
        record("pass", "edit", `ArrowUp moved ${change.path} from ${change.from} to ${change.to}${saved}`);
      }
    }
  }

  // refuse-base, refuse-from, round-trip
  if (!exported) {
    for (const id of ["refuse-base", "refuse-from", "round-trip"]) record("skip", id, "the edit check gave no change set to import");
  } else {
    const refusal = async (id, altered, what) => {
      if (!altered) return record("skip", id, `the change set has no ${what} to alter`);
      const out = await importAndRead(page, altered);
      if (out.error) return record("fail", id, out.error);
      if (!Array.isArray(out.refusals) || out.refusals.length === 0) return record("fail", id, `importSet accepted a change set with an altered ${what}`);
      if (!equal(out.changes, exported.changes)) return record("fail", id, "importSet refused, but the changes moved");
      return record("pass", id, `refused: ${out.refusals[0]}`);
    };
    await refusal("refuse-base", withAlteredBase(exported), "base identity");
    await refusal("refuse-from", withAlteredFrom(exported), "from");

    // The edited page already holds this edit, so only a page at its base can show that the import applied it.
    const fault = await importOnFreshPage(page.context().browser(), url, exported, watch);
    const [change] = exported.changes;
    if (fault) record("fail", "round-trip", fault);
    else record("pass", "round-trip", `1 change restored on a fresh page: ${change.path} from ${change.from} to ${change.to}`);
  }

  // view: inspection moves the canvas, never the export. It runs last on the edited page, so a jig that fails it fails nothing else.
  if (!exported) {
    record("skip", "view", "the edit check gave no change set to hold");
  } else {
    const before = await readSet(page);
    const faults = [];
    const done = [];
    // One action: it must change the canvas and leave the export as it was. The first export fault ends the run,
    // since every action after it would be compared against a state the jig already lost.
    let broken = false;
    const act = async (name, action) => {
      if (broken) return;
      const print = await viewPrint(page);
      await action();
      await settle(page);
      if ((await viewPrint(page)) === print) faults.push(`${name} changed nothing on the canvas`);
      const after = await readSet(page);
      if (after.error) faults.push(`after ${name}: ${after.error}`);
      else if (after.set.changes.length === 0) faults.push(`after ${name} the edit is gone: no changes`);
      else if (moved(after.set, exported).length) faults.push(`after ${name} the export moved in ${moved(after.set, exported).join(", ")}`);
      else return done.push(name);
      broken = true;
    };
    if (before.error) faults.push(before.error);
    else if (before.set.changes.length === 0) faults.push("the edit did not survive to the view check");
    else if (moved(before.set, exported).length) faults.push(`before any view change the export had moved in ${moved(before.set, exported).join(", ")}`);
    else {
      const views = page.locator("[data-jig-view]");
      for (let i = 0; i < (await views.count()); i += 1) {
        const view = views.nth(i);
        const label = (await view.getAttribute("data-jig-view")) || (await view.getAttribute("aria-label")) || `view ${i + 1}`;
        const own = await view.evaluate((el, selector) => el.matches(selector), VIEW_CONTROL);
        const controls = own ? view : view.locator(VIEW_CONTROL);
        for (let j = 0; j < (await controls.count()); j += 1) {
          const control = controls.nth(j);
          if (!(await control.isVisible()) || !(await control.isEnabled())) continue;
          const shape = await control.evaluate((el) => ({ tag: el.tagName.toLowerCase(), type: el.type, value: el.value, checked: el.checked }));
          const name = `${label}=${shape.value || shape.tag}`;
          if (shape.type === "radio") {
            if (!shape.checked) await act(name, () => control.check());
          } else if (shape.type === "checkbox" || shape.tag === "button") {
            await act(`${label} ${shape.tag === "button" ? "pressed" : "toggled"}`, () => control.click());
          } else if (shape.tag === "select") {
            // By index, since two options may share a value. A disabled option or group cannot be picked, so it is not tried.
            const options = await control.evaluate((el) =>
              Array.from(el.options, (o, index) => ({ index, name: o.value || o.label || `option ${index + 1}`, selected: o.selected, off: o.disabled || Boolean(o.closest("optgroup")?.disabled) })).filter((o) => !o.off),
            );
            const original = options.filter((o) => o.selected);
            const others = options.filter((o) => !o.selected);
            for (const { index, name: value } of others) await act(`${label}=${value}`, () => control.selectOption({ index }));
            if (others.length && original.length) await act(`${label}=${original.map((o) => o.name).join("+")} (return)`, () => control.selectOption(original.map(({ index }) => ({ index }))));
          } else {
            await act(`${label} stepped`, async () => {
              await control.focus();
              await page.keyboard.press("ArrowUp");
            });
          }
        }
      }
      const wide = page.viewportSize();
      await act(`window ${NARROW.width}x${NARROW.height}`, () => page.setViewportSize(NARROW));
      if (wide) await page.setViewportSize(wide);
    }
    if (faults.length) record("fail", "view", faults.join("; "));
    else record("pass", "view", `${done.join(", ")}: the canvas changed each time and the export did not, apart from ${VOLATILE.join(" and ")}`);
  }

  results.push(...effects);

  // load is judged last: it covers the whole run.
  if (problems.size) results.unshift({ status: "fail", id: "load", detail: [...problems].join("; ") });
  else results.unshift({ status: "pass", id: "load", detail: "no console error, no page error" });
  return results;
}

async function checkPage(browser, url, save = null) {
  const context = await browser.newContext({ viewport: VIEWPORT });
  try {
    return await runChecks(await context.newPage(), url, save);
  } finally {
    await context.close();
  }
}

// The cases of one named group in a cases file.
function readGroup({ group, cases: file }) {
  const spec = readCases(file);
  const groups = spec.groups ?? {};
  if (!Object.hasOwn(groups, group)) throw new CannotCheck(`no fixture group "${group}" in ${file}; it has ${Object.keys(groups).join(", ") || "none"}`);
  if (!Array.isArray(groups[group]) || !groups[group].length) throw new CannotCheck(`the fixture group "${group}" in ${file} has no cases`);
  return { title: `jig fixtures ${group}`, example: path.resolve(path.dirname(file), spec.example), page: spec.page, cases: groups[group] };
}

async function main(args) {
  const options = parseArgs(args);
  const fixtures = options.group ? readGroup(options) : null;
  const where = fixtures ? { url: null, folder: null } : locate(options.target);
  const { chromium } = loadPlaywright([process.cwd(), where.folder].filter(Boolean));
  let browser;
  try {
    browser = await chromium.launch();
  } catch (error) {
    throw new CannotCheck(`Chromium did not start: ${error.message.split("\n")[0]}`);
  }
  try {
    if (fixtures) return await runCases({ ...fixtures, check: (url) => checkPage(browser, url) });
    const results = await checkPage(browser, where.url, options.save);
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
