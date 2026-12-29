// geom.mjs against geom-expected.json: what the Python original gave for the same calls, recorded once on 2026-12-28.
// The file is fixed: a difference is a fault in geom.mjs, not a reason to record it again. For a new function, add
// lines with values worked out some other way than by running it.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import * as g from "./geom.mjs";

const CASES = JSON.parse(readFileSync(new URL("./geom-expected.json", import.meta.url), "utf8"));

function close(got, want, where) {
  if (typeof want === "number") {
    assert.equal(typeof got, "number", where);
    return assert.ok(Math.abs(got - want) <= 1e-9 * Math.max(1, Math.abs(want)), `${where}: ${got} is not ${want}`);
  }
  if (want === null || typeof want !== "object") return assert.equal(got, want, where);
  assert.deepEqual(Object.keys(got), Object.keys(want), `${where}: keys or length`);
  for (const k of Object.keys(want)) close(got[k], want[k], `${where}.${k}`);
}

test("every function gives the recorded values", () => {
  CASES.forEach(({ fn, args, gives, fails }, i) => {
    const where = `line ${i + 2}, ${fn}`;
    const run = () => {
      const r = g[fn](...args);
      return fn === "similarity" ? [r[0]([3, 4]), r[1], r[2]] : r;   // similarity gives a function: compare what it does to [3, 4]
    };
    if (fails) return assert.throws(run, (x) => `${x}` === `Error: ${fails}`, where);
    close(run(), gives, where);
  });
});

test("every exported function has a recorded value", () => {
  const recorded = new Set(CASES.map((c) => c.fn));
  assert.deepEqual(Object.keys(g).filter((k) => typeof g[k] === "function" && !recorded.has(k)), []);
});

test("a whole number keeps its zeros (the original dropped them: 10 became 1)", () => {
  assert.equal(g.fmt(10, 0), "10");
});

test("KAPPA, and a direction that needs its frame named", () => {
  assert.equal(g.KAPPA, 0.5522847498307936);
  assert.throws(() => g.contour_direction([[[0, 0], [1, 0]], [[1, 0], [0, 0]]]), /^TypeError: y_up must be true or false/);
});
