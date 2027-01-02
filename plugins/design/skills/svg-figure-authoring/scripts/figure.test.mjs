// The checks of the skill: node --test (geom.test.mjs holds the geometry). The figures in ../assets/examples and
// in fixtures/ are compared with their .svg, which fixes the layout; the rest are planted faults and near misses.
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import * as g from "./geom.mjs";
import { loadStyle, makeKit, outline, render } from "./style.mjs";
import { compile, makeRouter } from "./layout.mjs";
import { validate } from "./spec.mjs";
import { check, ratio } from "./rules.mjs";

const SKILL = fileURLToPath(new URL("..", import.meta.url)), EXAMPLES = path.join(SKILL, "assets/examples"), FIXTURES = path.join(SKILL, "scripts/fixtures");
const theme = loadStyle(), s = makeKit(theme);
const temp = (t) => { const d = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "svg-figure-"))); t.after(() => fs.rmSync(d, { recursive: true, force: true })); return d; };
const run = (cli, ...args) => { const r = spawnSync(process.execPath, [cli, ...args], { encoding: "utf8", cwd: os.tmpdir() }); return { code: r.status, out: r.stdout, err: r.stderr }; };
const CLI = path.join(SKILL, "scripts/figure.mjs");
const put = (dir, files) => { fs.mkdirSync(dir, { recursive: true }); for (const [name, v] of Object.entries(files)) fs.writeFileSync(path.join(dir, name), typeof v === "string" ? v : JSON.stringify(v)); return dir; };
const read = (f) => fs.readFileSync(f, "utf8");

const FLOW = { kind: "flowchart", title: "T", desc: "D", nodes: [{ id: "a", label: "A" }, { id: "b", label: "B" }], edges: [{ from: "a", to: "b" }] };
const GRID = { kind: "diagram", title: "T", desc: "D", nodes: [{ id: "a", label: "A", at: [0, 0] }, { id: "b", label: "B", at: [1, 0] }], edges: [{ from: "a", to: "b" }] };

// ---------- the figures of the skill
for (const dir of [EXAMPLES, FIXTURES]) test(`${path.basename(dir)} are clean and match their .svg`, () => {
  const n = fs.readdirSync(dir).filter((f) => f.endsWith(".svg")).length, r = run(CLI, "check", "--figures", dir);
  assert.equal(r.code, 0, r.out + r.err);
  assert.match(r.out, new RegExp(`check: ${n} figures, 0 errors\\n$`));
});

test("the examples in the guide work as they stand", async (t) => {
  const guide = read(path.join(SKILL, "references/authoring-guide.md")), blocks = [...guide.matchAll(/^```(\w+)\n([^]*?)^```$/gm)].map(([, kind, code]) => [kind, code]);
  assert.deepEqual(blocks.map(([kind]) => kind), ["json", "js", "json", "json"]);
  const dir = temp(t), [spec, code, style, allow] = blocks.map(([, c]) => c);
  put(dir, { "a.json": spec, "b.mjs": code, "style.json": style });
  assert.match(run(CLI, "build", "--figures", dir, "--style", path.join(dir, "style.json")).out, /build: 2 figures, 0 errors/);
  const sc = scene(s.box([100, 100, 100, 60]), s.text([190, 135], "Gate"));
  assert.deepEqual([check(sc, theme).length, check(sc, theme, JSON.parse(allow))], [1, []]);
  for (const [, name] of guide.split("The geometry `g`")[1].split("## Style")[0].matchAll(/`([a-z]\w+)`/g)) assert.equal(typeof g[name], "function", name);
});

test("a dangling link cannot create a new file inside the skill", (t) => {
  const dir = temp(t), copy = path.join(dir, "copy"), target = path.join(copy, "assets/new.svg");
  fs.cpSync(SKILL, copy, { recursive: true });
  put(dir, { "flow.json": FLOW });
  const link = path.join(dir, "dangle.svg");
  fs.symlinkSync("copy/assets/new.svg", link);
  const r = run(path.join(copy, "scripts/figure.mjs"), "render", "--spec", path.join(dir, "flow.json"), "-o", link);
  assert.deepEqual([r.code, fs.existsSync(target), fs.lstatSync(link).isSymbolicLink()], [2, false, true]);
});

test("an unknown allow key stops rendering before the output is written", (t) => {
  const dir = temp(t), out = path.join(dir, "bad.svg");
  put(dir, { "bad.json": { ...FLOW, allow: [{ rule: "title", match: "x", reason: "y", typo: true }] } });
  const r = run(path.join(SKILL, "scripts/figure.mjs"), "render", "--spec", path.join(dir, "bad.json"), "-o", out);
  assert.deepEqual([r.code, fs.existsSync(out)], [2, false]);
  assert.match(r.err, /allow\[0\]: unknown key 'typo'/);
});

// ---------- the command, from a copy of the folder alone, reached through a link, from another folder
test("a copy of the folder does the whole job and stays as it is", (t) => {
  const dir = temp(t), skill = path.join(dir, "a copy"), project = put(path.join(dir, "project"), { "flow.json": FLOW, "style.json": { tokens: { dark: { accent: "#00ff00" } } } });
  fs.cpSync(SKILL, skill, { recursive: true });
  fs.symlinkSync(skill, path.join(dir, "link"));
  const cli = path.join(dir, "link/scripts/figure.mjs"), state = () => fs.readdirSync(skill, { recursive: true }).sort().map((f) => [f, fs.statSync(path.join(skill, f)).mtimeMs]);
  const before = state();
  fs.copyFileSync(path.join(EXAMPLES, "point-on-a-curve.mjs"), path.join(project, "curve.mjs"));
  const style = ["--style", path.join(project, "style.json")];

  let r = run(cli, "check", "--figures", project, ...style);
  assert.equal(r.code, 1);
  assert.match(r.out, /flow\.svg is missing or differs from its source; fix: run build/);
  r = run(cli, "build", "--figures", project, ...style);
  assert.deepEqual([r.code, r.err], [0, ""]);
  assert.match(r.out, /build: 2 figures, 0 errors/);
  assert.match(read(path.join(project, "flow.svg")), /\.fig-box-hi\{fill:#161a21;stroke:#00ff00;/);
  assert.equal(run(cli, "check", "--figures", project, ...style).code, 0);
  assert.equal(run(cli, "check", "--figures", project).code, 1, "without --style the style file counts as a figure, and the figures differ");
  fs.appendFileSync(path.join(project, "curve.svg"), " ");
  r = run(cli, "check", "--figures", project, ...style);
  assert.deepEqual([r.code, /FAIL .*curve\.mjs\n {5}curve\.svg is missing or differs/.test(r.out), /ok {3}.*flow\.json/.test(r.out)], [1, true, true], r.out);

  const out = path.join(dir, "one.svg");
  assert.deepEqual(run(cli, "render", "--spec", path.join(EXAMPLES, "library-loan.json"), "-o", out), { code: 0, out: "", err: "" });
  assert.equal(read(out), read(path.join(EXAMPLES, "library-loan.svg")));
  assert.equal(run(cli, "render", "--module", path.join(EXAMPLES, "point-on-a-curve.mjs")).out, read(path.join(EXAMPLES, "point-on-a-curve.svg")));

  for (const args of [["render", "--spec", path.join(project, "flow.json"), "-o", path.join(skill, "x.svg")], ["render", "--spec", path.join(project, "flow.json"), "-o", path.join(dir, "link/x.svg")]]) {
    r = run(cli, ...args);
    assert.deepEqual([r.code, /lies in the folder of the skill, which stays as it is; fix: write into your project/.test(r.err)], [2, true], r.err);
  }
  fs.symlinkSync(path.join(skill, "assets/examples/library-loan.svg"), path.join(dir, "linked.svg"));
  assert.match(run(cli, "render", "--spec", path.join(project, "flow.json"), "-o", path.join(dir, "linked.svg")).err, /lies in the folder of the skill/);
  const sibling = put(path.join(dir, "a copy 2"), {});
  assert.equal(run(cli, "render", "--spec", path.join(project, "flow.json"), "-o", path.join(sibling, "x.svg")).code, 0, "a folder whose name begins the same");
  const near = (p) => path.relative(fs.realpathSync(os.tmpdir()), p);
  assert.match(run(cli, "build", "--figures", near(project), ...style).out, /build: 2 figures, 0 errors/, "the style file is left out however the paths are written");
  assert.match(run(cli, "build", "--figures", project, "--style", near(style[1])).out, /build: 2 figures, 0 errors/);
  assert.match(run(cli, "build", "--figures", path.join(skill, "assets/examples")).out, /build: 3 figures, 3 errors/);
  assert.deepEqual(state(), before);
});

test("the command says what is wrong with a call or a file", (t) => {
  const dir = temp(t), at = (f) => path.join(dir, f);
  put(dir, { "flow.json": FLOW, "bad.json": "{ no", "wide.json": { ...FLOW, nodes: [{ id: "a", label: "A", rank: 1 }], edges: [], allow: [{ rule: "title", match: "x", reason: "y" }] }, "none.mjs": "export const x = 1;", "empty.mjs": "export const build = () => ({});", "breaks.mjs": "export const build = () => { throw new Error('the sum is wrong'); };" });
  put(at("mixed"), { "a.json": FLOW, "b.json": { ...FLOW, title: "", colour: "red" }, "c.mjs": "export const build = 1;", "d.json": { ...FLOW, allow: [{ rule: "title", match: "x", reason: "y" }] } });
  put(at("twice"), { "a.json": FLOW, "a.mjs": "" });
  put(at("nothing"), { "readme.txt": "" });
  const cases = [
    [[], 2, /^error: no command\nusage: /], [["draw"], 2, /^error: unknown command 'draw'\nusage: /], [["toString"], 2, /unknown command 'toString'/],
    [["render"], 2, /render takes one of --spec and --module\nusage/], [["render", "--spec", at("flow.json"), "--module", at("none.mjs")], 2, /render takes one of/],
    [["render", "--spce", "x"], 2, /Unknown option '--spce'/], [["check"], 2, /check needs --figures FOLDER\nusage/], [["build"], 2, /build needs --figures FOLDER/],
    [["render", "--spec", at("gone.json")], 2, /^error: ENOENT.*gone\.json/], [["render", "--spec", at("bad.json")], 2, /^error: .*bad\.json is not JSON: .*; fix: correct it there\n$/],
    [["render", "--spec", at("flow.json"), "--style", at("bad.json")], 2, /bad\.json is not JSON/],
    [["render", "--spec", at("flow.json"), "-o", at("flow.png")], 2, /flow\.png does not end in \.svg; fix: name an \.svg file/],
    [["render", "--spec", at("flow.json"), "-o", at("no/x.svg")], 2, /ENOENT/],
    [["render", "--module", at("none.mjs")], 2, /it exports no build\(\); fix: /], [["render", "--module", at("empty.mjs")], 2, /build\(\) gave no figure; fix: return s\.doc/],
    [["render", "--module", at("breaks.mjs")], 2, /^error: the sum is wrong\n$/],
    [["render", "--spec", at("wide.json")], 1, /^finding: allow: .* is not used; fix: remove it\n$/],
    [["check", "--figures", at("twice")], 2, /twice\/a\.json and .*twice\/a\.mjs would write the same \.svg; fix: rename one/],
    [["check", "--figures", at("nothing")], 2, /nothing holds no figure; fix: /],
  ];
  for (const [args, code, err] of cases) { const r = run(CLI, ...args); assert.equal(r.code, code, `${args}: ${r.err}`); assert.match(r.err, err); }
  assert.match(run(CLI, "render", "--spec", at("wide.json")).out, /^<svg /, "a figure with a finding is still drawn");
  for (const h of ["--help", "-h"]) { const r = run(CLI, h); assert.deepEqual([r.code, r.err], [0, ""]); assert.match(r.out, /^usage: /); }

  // one broken figure does not hide the others
  const r = run(CLI, "build", "--figures", at("mixed"));
  assert.equal(r.code, 1);
  assert.match(r.out, /^ok {3}.*a\.json\nFAIL .*b\.json\n {5}the spec: unknown key 'colour'.*\n {5}the spec: 'title' is "".*\nFAIL .*c\.mjs\n {5}it exports no build.*\nFAIL .*d\.json\n {5}allow: .* is not used; fix: remove it\nbuild: 4 figures, 4 errors\n$/);
  assert.deepEqual(fs.readdirSync(at("mixed")), ["a.json", "a.svg", "b.json", "c.mjs", "d.json", "d.svg"]);
});

// ---------- the checks: each with a planted fault, and a near miss that passes
const scene = (...body) => s.doc(400, 300, "T", "D", body);
const rulesOf = (sc, style = theme) => check(sc, style).map((f) => f.split(":")[0]);
const BOX = [100, 100, 100, 60];

test("title and description", () => {
  assert.deepEqual(check(s.doc(9, 9, "", "D", []), theme), ["title: the figure has no title; fix: give one; a screen reader announces it"]);
  assert.deepEqual(check(s.doc(9, 9, "T", " ", []), theme), ["desc: the figure has no description; fix: say what a sighted reader would conclude from it"]);
  assert.deepEqual(rulesOf(s.doc(9, 9, " ", "", [])), ["title", "desc"]);
  assert.deepEqual(rulesOf(s.doc(9, 9, undefined, undefined, [])), ["title", "desc"]);
  assert.deepEqual(rulesOf(scene()), []);
});
test("text, boxes and arrow tips outside the canvas", () => {
  // 'abcd' at 14 px is estimated 30.8 wide and 14 high, from 11.2 above its line to 2.8 below
  assert.match(check(scene(s.text([-1, 50], "abcd")), theme)[0], /^off-canvas: label 'abcd' at \[-1, 38\.8, 30\.8, 14\] runs off the 400 x 300 canvas; fix: /);
  for (const [x, y, n] of [[0, 11.3, 0], [369.1, 297.1, 0], [0, 11.1, 1], [369.3, 50, 1], [0, 297.3, 1]]) assert.deepEqual(rulesOf(scene(s.text([x, y], "abcd"))), Array(n).fill("off-canvas"), `${x}, ${y}`);
  assert.match(check(scene(s.box([-1, 0, 50, 40], [], { id: "x" })), theme)[0], /^off-canvas: box x runs off the canvas/);
  for (const r of [[0, -1, 50, 40], [351, 0, 50, 40], [0, 261, 50, 40]]) assert.deepEqual(rulesOf(scene(s.box(r))), ["off-canvas"]);
  assert.deepEqual(rulesOf(scene(s.box([0, 0, 400, 300]))), []);
  assert.match(check(scene(s.arrow([50, 50], [50, -1])), theme)[0], /^off-canvas: the arrow tip \[50, -1\] is off the canvas/);
  assert.deepEqual(rulesOf(scene(s.arrow([50, 50], [50, 0]))), []);
});
test("labels over each other", () => {
  assert.match(check(scene(s.text([50, 50], "one"), s.text([60, 55], "two")), theme)[0], /^label-overlap: 'one' and 'two' overlap; fix: /);
  for (const [x, y, n] of [[79.7, 50, 1], [79.9, 50, 0], [20.3, 50, 1], [20.1, 50, 0], [50, 62.9, 1], [50, 63.1, 0], [50, 37.1, 1], [50, 36.9, 0]])
    assert.deepEqual(rulesOf(scene(s.text([50, 50], "abcd"), s.text([x, y], "abcd"))), Array(n).fill("label-overlap"), `${x}, ${y}`);
});
test("boxes over each other", () => {
  assert.match(check(scene(s.box(BOX, [], { id: "one" }), s.box([150, 120, 100, 60], [], { id: "two" })), theme)[0], /^box-overlap: boxes one and two overlap; fix: move one/);
  assert.deepEqual(rulesOf(scene(s.box(BOX), s.box([199, 100, 100, 60]))), []);
  assert.match(check(scene(s.box(BOX), s.box(BOX)), theme)[0], /boxes \[100, 100, 100, 60\] and/, "a box without an id is named by its place");
});
test("a label across the edge of a box", () => {
  const at = (x, y, shape) => rulesOf(scene(s.box(BOX, [], { shape }), s.text([x, y], "abcd")));
  assert.match(check(scene(s.box(BOX, [], { id: "b" }), s.text([185, 130], "abcd")), theme)[0], /^label-over-box: label 'abcd' lies across the edge of box b; fix: /);
  assert.deepEqual([at(130, 135), at(201, 130), at(169, 130), at(171, 130)], [[], [], [], ["label-over-box"]]);
  assert.deepEqual([at(130, 110), at(130, 112), at(130, 157.5), at(130, 159)], [["label-over-box"], [], [], ["label-over-box"]]);
  assert.deepEqual([at(105, 115, "step"), at(105, 115, "decision"), at(101, 112, "terminal"), at(101, 112, "io")], [[], ["label-over-box"], ["label-over-box"], ["label-over-box"]], "the drawn shape counts");
  assert.deepEqual(rulesOf(scene(s.box([110, 110, 8, 4]), s.text([105, 118], "abcd"))), ["label-over-box"], "a box inside the label");
});
test("a loose arrow", () => {
  const to = (x, target = BOX) => rulesOf(scene(s.arrow([20, 130], [x, 130], { target })));
  assert.match(check(scene(s.arrow([20, 130], [90, 130], { target: BOX })), theme)[0], /^dangling-arrow: the arrow tip \[90, 130\] is 10 units from its target; fix: /);
  assert.deepEqual([to(96), to(95.9), to(100), to(104), to(104.1), to(50, null)], [[], ["dangling-arrow"], [], [], ["dangling-arrow"], []]);
  assert.match(check(scene(s.arrow([20, 20], [96.5, 96.5], { target: BOX })), theme).join("|"), /^dangling-arrow: the arrow tip \[96\.5, 96\.5\] is 4\.9 units from its target;[^|]*$/, "from the corner");
  assert.deepEqual([to(98, outline(BOX, "io")), to(103, outline(BOX, "io"))], [["dangling-arrow"], []], "the drawn side counts, 5 units inside at half height");
});
test("an arrow through a box", () => {
  const over = (a, b, shape) => rulesOf(scene(s.box(BOX, [], { shape }), s.arrow(a, b)));
  assert.match(check(scene(s.box(BOX, [], { id: "b" }), s.arrow([50, 130], [300, 130])), theme)[0], /^edge-through-box: the arrow to \[300, 130\] runs through box b; fix: /);
  assert.deepEqual([over([50, 102], [300, 102]), over([50, 103], [300, 103]), over([50, 130], [102, 130]), over([50, 130], [103, 130]), over([198, 130], [300, 130]), over([197, 130], [300, 130])], [[], ["edge-through-box"], [], ["edge-through-box"], [], ["edge-through-box"]]);
  assert.deepEqual([over([80, 140], [140, 70]), over([80, 140], [140, 70], "decision"), over([110, 180], [110, 80], "decision")], [["edge-through-box"], [], ["edge-through-box"]]);
  assert.deepEqual(over([120, 120], [160, 140]), ["edge-through-box"], "wholly inside");
  assert.match(check(scene(s.box(BOX), s.elbow([[50, 50], [150, 50], [150, 200], [180, 200]])), theme).join("|"), /^edge-through-box: the arrow to \[180, 200\][^|]*$/, "once for each box, on any run");
});
test("contrast in both themes", () => {
  assert.equal(ratio("#000000", "#ffffff"), 21);
  assert.equal(ratio("#777777", "#777777"), 1);
  assert.equal(ratio("#ffffff", "#767676").toFixed(2), "4.54");
  assert.equal(ratio("#0a0a0a", "#000000").toFixed(3), "1.061");   // 0a lies on the straight part of the curve
  const drawn = (own, ...body) => { const st = loadStyle(own), k = makeKit(st); return check(k.doc(400, 300, "T", "D", body.map((f) => f(k))), st); };
  const label = (k) => k.text([50, 50], "a"), arrow = (k) => k.arrow([50, 90], [150, 90]);
  const dim = (t, name, v) => ({ tokens: { [t]: { [name]: v } } });
  assert.deepEqual(drawn(dim("dark", "fg", "#444444"), label), [
    "contrast: dark theme: text in fig-label (fg) on bg is 1.94:1, under 4.5:1; fix: choose a stronger colour for that token in the style file",
    "contrast: dark theme: text in fig-label (fg) on panel is 1.79:1, under 4.5:1; fix: choose a stronger colour for that token in the style file"]);
  assert.deepEqual(drawn(dim("light", "fg", "#bbbbbb"), label).map((f) => f.split(" is ")[0]), ["contrast: light theme: text in fig-label (fg) on bg", "contrast: light theme: text in fig-label (fg) on panel"]);
  assert.deepEqual(drawn(dim("light", "muted", "#bbbbbb"), arrow).map((f) => f.split(", under")[0]), ["contrast: light theme: line in fig-arrow (muted) on bg is 1.92:1", "contrast: light theme: line in fig-arrow-head (muted) on bg is 1.92:1"]);
  assert.equal(drawn(dim("dark", "muted", "#30343c"), arrow).length, 2);
  // near misses: a line needs 3:1, text 4.5:1 and on the panel as well
  assert.deepEqual([drawn(dim("light", "muted", "#949494"), arrow).length, drawn(dim("light", "muted", "#959595"), arrow).length], [0, 2]);
  assert.deepEqual([drawn(dim("light", "fg", "#6e6e6e"), label).length, drawn(dim("light", "fg", "#757575"), label).length], [0, 1]);
  // every line a reader follows, and only those
  const weak = { tokens: { light: { weak: "#eeeeee" }, dark: { weak: "#222222" } }, classes: Object.fromEntries(Object.entries(theme.classes).map(([c, p]) => [c, { ...(p.stroke ? { stroke: "weak" } : { fill: "weak" }) }])) };
  const st = loadStyle(weak), k = makeKit(st), lines = Object.keys(theme.classes).filter((c) => check(k.doc(9, 9, "T", "D", [k.path("M0 0", c)]), st).length === 2);
  assert.deepEqual(lines, ["fig-outline", "fig-box", "fig-box-hi", "fig-arrow", "fig-arrow-head", "fig-arrow-hi", "fig-arrow-hi-head"]);
  assert.equal(drawn(dim("dark", "fg", "#444444"), label, (k) => k.text([50, 80], "b")).length, 2, "once for each class");
  assert.deepEqual(drawn({ classes: { "fig-plain": { fill: "fg", stroke: "bg" } } }, (k) => k.text([50, 50], "a", "fig-plain")), [], "a text is read by its fill");
  assert.match(drawn({ classes: { "fig-plain": { "font-size": "12px" } } }, (k) => k.text([50, 50], "a", "fig-plain"))[0], /text in fig-plain \(undefined\) on bg is 1\.00:1/, "text without a colour");
});
test("a finding is accepted at one place, with a reason, and an unused entry fails", () => {
  const sc = scene(s.text([50, 50], "one"), s.text([52, 52], "two"), s.text([50, 90], "three"), s.text([52, 92], "four"));
  const with_ = (...allow) => check(sc, theme, allow), first = { rule: "label-overlap", match: "'one' and 'two'", reason: "they are one word" };
  assert.equal(with_().length, 2);
  assert.deepEqual(with_(first), with_().slice(1));
  assert.deepEqual(with_(first, { ...first, match: "'three' and 'four'" }), []);
  const last = (...allow) => with_(...allow).at(-1);
  assert.match(last(first, first), /^allow: \{"rule":"label-overlap",.*\} is not used; fix: remove it$/);
  assert.match(last({ ...first, match: "nowhere" }), /is not used/);
  assert.match(last({ ...first, rule: "label" }), /is not used/);
  assert.match(last({ ...first, match: "overlap" }), /fits 2 findings; fix: make match name one of them$/);
  for (const bad of [{ ...first, reason: undefined }, { ...first, reason: " " }, { ...first, reason: 1 }, { rule: "label-overlap", reason: "r" }, { match: "'one'", reason: "r" }, { ...first, note: "" }, "label-overlap", null]) {
    assert.equal(with_(bad).length, 3, JSON.stringify(bad));
    assert.match(last(bad), /is not complete; fix: give exactly rule, match \(a part of the one finding\) and reason$/);
  }
});

// ---------- the format of a spec: every key with a value it takes and values it refuses
test("every key of a spec takes the right values only", () => {
  const D = (key, v) => [{ ...GRID, [key]: v }, `the spec: '${key}'`], F = (key, v) => [{ ...FLOW, [key]: v }, `the spec: '${key}'`];
  const part = (spec, list, i) => (key, v) => { const c = structuredClone(spec); c[list][i][key] = v; return [c, `: '${key}'`]; };
  const LANES = { ...FLOW, lanes: [{ id: "l", label: "L" }, { id: "m", label: "M" }], nodes: [{ id: "a", label: "A", lane: "l" }] , edges: [] };
  const BANDS = { ...GRID, layers: [{ label: "L", rows: [0] }], groups: [{ label: "G", nodes: ["a"] }] };
  const DN = part(GRID, "nodes", 0), FN = part(FLOW, "nodes", 0), DE = part(GRID, "edges", 0), FE = part(FLOW, "edges", 0), LANE = part(LANES, "lanes", 1), LAYER = part(BANDS, "layers", 0), GROUP = part(BANDS, "groups", 0);
  const notText = [1, "", " ", null, ["x"], {}];
  const table = [
    [D, "title", ["x"], notText], [F, "title", ["x"], notText], [D, "desc", ["x"], notText], [F, "desc", ["x"], notText], [D, "subtitle", ["x"], notText], [F, "subtitle", ["x"], notText],
    [D, "notes", [["x"], ["x", "y"]], ["x", [], [1], [""]]], [F, "notes", [["x"]], ["x", []]],
    [D, "nodes", [], [{}, "a"]], [F, "nodes", [], [{}, "a"]], [D, "edges", [[]], [{}, "a"]], [F, "edges", [[]], [{}, "a"]], [D, "allow", [[]], [{}, "a"]], [F, "allow", [[]], [{}, "a"]],
    [D, "layers", [[]], [{}]], [D, "groups", [[]], [{}]], [F, "lanes", [[]], [{}]],
    [D, "gap", [[40, 400]], [[39, 40], [40, 401], [40], [40, 40, 40], 40, [40.5, 40], ["40", "40"]]], [F, "gap", [[40, 40]], [[39, 40]]],
    [D, "minWidth", [40, 1000], [39, 1001, "50", 50.5]], [F, "minWidth", [40], [39]], [F, "minLane", [40, 1000], [39, 1001]],
    [F, "direction", ["TB", "LR"], ["RL", "tb", 1, null]],
    [DN, "id", ["a"], ["", "a b", "a.b", 1, null, "a>b", "a\n"]], [FN, "id", ["a"], ["a.b"]], [DN, "label", ["x"], notText], [FN, "label", ["x"], notText],
    [DN, "sub", ["x", ["x", "y"]], ["", 1, [], [""], [1]]], [FN, "sub", ["x"], [1]], [DN, "hi", [true, false], ["true", 1, null]], [FN, "hi", [true], [1]],
    [DN, "at", [[0, 0], [49, 49]], [[-1, 0], [0, 50], [0], [0, 0, 0], [0.5, 0], "00"]], [DN, "span", [[1, 1], [1, 50]], [[0, 1], [1, 51], [1], 1]],
    [FN, "shape", ["step", "terminal", "decision", "io"], ["blob", 1, null]], [FN, "rank", [0, 49], [-1, 50, "1", 1.5]], [part(LANES, "nodes", 0), "lane", ["l", "m"], ["", 1, "l m"]],
    ...[DE, FE].flatMap((E) => [[E, "from", ["a", "a.top", "a.right", "a.bottom", "a.left"], ["", "a.middle", "a.", ".top", "a.top.top", 1]], [E, "to", ["b", "b.top"], ["b.x", null]], [E, "label", ["x"], notText], [E, "hi", [true, false], ["yes"]]]),
    [LANE, "id", ["m"], ["m.m", 1]], [LANE, "label", ["x"], notText], [LAYER, "label", ["x"], notText], [LAYER, "rows", [[0], [0, 0]], [[], [-1], [50], 0, ["0"]]], [GROUP, "label", ["x"], notText], [GROUP, "nodes", [["a"], ["a", "b"]], [[], "a", [1], ["a b"]]],
  ];
  for (const [make, key, good, bad] of table) {
    for (const v of good) assert.deepEqual(validate(make(key, v)[0]), [], `${key} ${JSON.stringify(v)}`);
    for (const v of bad) {
      const [spec, where] = make(key, v), errs = validate(spec);
      assert.equal(errs.length, 1, `${key} ${JSON.stringify(v)}: ${errs}`);
      assert.ok(errs[0].includes(`${where} is ${JSON.stringify(v)}; fix: write `), errs[0]);
    }
  }
});
test("the message for a wrong value names the right one", () => {
  const says = (kind, over) => validate({ ...(kind === "diagram" ? GRID : FLOW), ...over })[0].split("fix: write ")[1], node = (n) => ({ nodes: [{ id: "a", label: "A", ...n }], edges: [] });
  assert.deepEqual([says("diagram", { title: 1 }), says("diagram", { notes: 1 }), says("diagram", { nodes: 1 }), says("diagram", { gap: 1 }), says("diagram", { minWidth: 1 }), says("flowchart", { direction: 1 }),
    says("flowchart", node({ id: 1 })), says("flowchart", node({ sub: 1 })), says("flowchart", node({ hi: 1 })), says("flowchart", node({ rank: -1 })), says("flowchart", node({ shape: 1 })), says("diagram", node({ at: 1 })), says("diagram", node({ at: [0, 0], span: 1 })),
    says("diagram", { edges: [{ from: 1, to: "b" }] }), says("diagram", { layers: [{ label: "L", rows: 1 }] }), says("diagram", { groups: [{ label: "G", nodes: 1 }] })],
  ["a text that is not empty", "a list of texts", "a list", "[across, along], whole numbers from 40 to 400", "a whole number from 40 to 1000", "one of TB, LR",
    "an id of letters, digits, _ and -", "a text or a list of texts", "true or false", "a whole number from 0 to 49", "one of step, terminal, decision, io", "[column, row], whole numbers from 0 to 49", "[columns, rows], whole numbers from 1 to 50",
    "a node id, or id.top, id.right, id.bottom or id.left", "a list of row numbers, from 0 to 49", "a list of node ids"]);
});
test("missing and unknown keys, and parts that are no objects", () => {
  const without = (spec, list, i, key) => { const c = structuredClone(spec); delete (list ? c[list][i] : c)[key]; return validate(c).join("|"); };
  const L = { ...FLOW, lanes: [{ id: "l", label: "L" }] }, B = { ...GRID, layers: [{ label: "L", rows: [0] }], groups: [{ label: "G", nodes: ["a"] }] };
  for (const [spec, list, key, say] of [[GRID, null, "title"], [GRID, null, "desc"], [GRID, null, "nodes"], [FLOW, null, "title"], [FLOW, null, "desc"], [FLOW, null, "nodes"], [GRID, "nodes", "id"], [GRID, "nodes", "label"], [GRID, "nodes", "at"], [FLOW, "nodes", "id"], [FLOW, "nodes", "label"],
    [GRID, "edges", "from"], [GRID, "edges", "to"], [L, "lanes", "id"], [L, "lanes", "label"], [B, "layers", "label"], [B, "layers", "rows"], [B, "groups", "label"], [B, "groups", "nodes"]])
    assert.match(without(spec, list, 0, key), new RegExp(`^${list ?? "the spec"}.*: '${key}' is missing; fix: add a|^${list}.*: 'at' is missing; fix: add \\[column, row\\]`), `${list} ${key}`);
  assert.deepEqual(validate({ ...FLOW, colour: "red" }), ["the spec: unknown key 'colour'; fix: remove it, or use one of kind, title, desc, subtitle, notes, nodes, edges, gap, minWidth, allow, lanes, direction, minLane"]);
  assert.match(validate({ ...GRID, nodes: [{ id: "a", label: "A", at: [0, 0], shape: "io" }], edges: [] })[0], /^nodes\[0\] 'a': unknown key 'shape'/);
  assert.match(validate(JSON.parse('{"kind":"diagram","title":"T","desc":"D","nodes":[{"id":"a","label":"A","at":[0,0],"__proto__":{},"toString":1}]}')).join("|"), /unknown key '__proto__'.*unknown key 'toString'/);
  assert.deepEqual(validate({ ...FLOW, nodes: ["x"] }), ['nodes[0] is "x"; fix: write an object, { ... }']);
  assert.match(validate({ ...FLOW, nodes: [null] })[0], /^nodes\[0\] is null/);
  for (const no of [null, [], "x", {}, { kind: "chart" }, { kind: "toString" }]) assert.match(validate(no)[0], /^the spec has no known kind; fix: write an object with "kind": "diagram" or/);
  assert.throws(() => compile({ ...FLOW, title: "", desc: "" }, s), /^Error: the spec: 'title' is "".*\nthe spec: 'desc' is ""/);
});
test("what the parts of a spec say about each other", () => {
  const D = (over) => validate({ ...GRID, ...over }), F = (over) => validate({ ...FLOW, ...over }), only = (errs, text) => assert.deepEqual(errs, [text]);
  only(F({ nodes: [], edges: [] }), "the spec: 'nodes' is empty; fix: add a node");
  only(F({ nodes: [...FLOW.nodes, { id: "a", label: "again" }] }), "two nodes have the id 'a'; fix: rename one");
  only(F({ lanes: [{ id: "l", label: "L" }, { id: "l", label: "L" }], nodes: [{ id: "a", label: "A", lane: "l" }], edges: [] }), "two lanes have the id 'l'; fix: rename one");
  only(F({ edges: [{ from: "x.top", to: "b" }] }), "edge x.top -> b: 'x.top' is not a node; fix: use the id of a node");
  only(D({ edges: [{ from: "a", to: "x" }] }), "edge a -> x: 'x' is not a node; fix: use the id of a node");
  only(F({ edges: [{ from: "a.top", to: "a" }] }), "edge a.top -> a ends at its own box; fix: add a box for what happens on the way");
  assert.equal(F({ nodes: [{ id: "n1", label: "A" }, { id: "n2", label: "B" }], edges: [{ from: "n1.left", to: "n1.top" }, { from: "n1", to: "n1.top" }, { from: "n1", to: "n2" }] }).length, 2);
  only(D({ groups: [{ label: "G", nodes: ["a", "x"] }] }), "group 'G': 'x' is not a node; fix: use the id of a node");
  only(F({ nodes: [{ id: "a", label: "A", lane: "x" }], edges: [] }), "node 'a': lane 'x' is not in lanes; fix: give the node the id of a lane");
  only(F({ lanes: [{ id: "l", label: "L" }], nodes: [{ id: "a", label: "A" }], edges: [] }), "node 'a': lane 'undefined' is not in lanes; fix: give the node the id of a lane");
  only(D({ nodes: [{ id: "a", label: "A", at: [0, 0], span: [2, 2] }, { id: "b", label: "B", at: [1, 1] }] }), "nodes 'a' and 'b' both cover the cell [1, 1]; fix: move one or shorten its span");
  assert.deepEqual(D({ nodes: [{ id: "a", label: "A", at: [0, 0], span: [2, 2] }, { id: "b", label: "B", at: [2, 1] }], layers: [{ label: "L", rows: [1] }] }), []);
  only(D({ layers: [{ label: "L", rows: [0, 1] }] }), "layer 'L': the last row with a node is 0; fix: name rows from 0 to 0");
});

// ---------- text from a spec or a style stays text
test("a text cannot put markup into the SVG", () => {
  const evil = `</text><script>x</script>" onload="x' & ]]> &lt;`;
  const mark = (v) => ({ kind: "flowchart", title: v, desc: v, subtitle: v, notes: [v], lanes: [{ id: "l", label: v }], nodes: [{ id: "a", label: v, sub: v, lane: "l" }, { id: "b", label: "b", lane: "l" }], edges: [{ from: "a", to: "b", label: v }] });
  const grid = (v) => ({ kind: "diagram", title: v, desc: v, layers: [{ label: v, rows: [0] }], groups: [{ label: v, nodes: ["a"] }], nodes: [{ id: "a", label: v, at: [0, 0] }] });
  const plain = "x".repeat([...evil].length), tags = (svg) => svg.match(/<[^>]*>/g);
  for (const make of [mark, grid]) {
    const svg = render(compile(make(evil), s), theme);
    assert.deepEqual(tags(svg), tags(render(compile(make(plain), s), theme)));
    assert.ok(svg.includes("&lt;/text&gt;&lt;script&gt;x&lt;/script&gt;&quot; onload=&quot;x' &amp; ]]&gt; &amp;lt;"));
  }
  for (const c of ["\u0000", "\u0008", "\u000b", "\u000c", "\u000e", "\u001f", "\ufffe", "\uffff", "\ud800"]) assert.throws(() => render(compile(mark(`a${c}`), s), theme), (x) => x.message === `${JSON.stringify(`a${c}`)} holds a character that SVG cannot carry; fix: remove the control character`, JSON.stringify(c));
  assert.ok(render(scene(s.path('M0 0"<')), theme).includes('d="M0 0&quot;&lt;"'), "an attribute as well");
  render(compile(mark("tab\t and emoji \u{1f600}"), s), theme);
});
test("a style file changes values, and nothing else", () => {
  assert.deepEqual(loadStyle({}), loadStyle());
  const own = loadStyle({ font: "Georgia, 'Times New Roman', serif", tokens: { dark: { leaf: "#00AA00" }, light: { leaf: "#007700" } }, classes: { "fig-label": { "font-size": "20.5px" }, "fig-leaf": { fill: "none", stroke: "leaf", "stroke-width": ".5", "stroke-dasharray": "3 1", "stroke-linejoin": "bevel", "stroke-linecap": "butt", "font-weight": "700" } } });
  assert.deepEqual(own.classes["fig-label"], { fill: "fg", "font-size": "20.5px" });
  assert.equal(loadStyle().classes["fig-label"]["font-size"], "14px", "the default stays");
  const k = makeKit(own), svg = render(k.doc(99, 99, "T", "D", [k.path("M0 0", "fig-leaf")]), own);
  assert.match(svg, /<style>svg\{font-family:Georgia, 'Times New Roman', serif\}/);
  assert.match(svg, /\.fig-leaf\{fill:none;stroke:#00AA00;stroke-width:\.5;stroke-dasharray:3 1;stroke-linejoin:bevel;stroke-linecap:butt;font-weight:700\}.*@media \(prefers-color-scheme: light\)\{.*\.fig-leaf\{stroke:#007700\}\}<\/style>/);
  const plain = loadStyle({ classes: { "fig-plain": { "stroke-width": "1" } } });
  assert.doesNotMatch(render(scene(), plain), /\{\}/, "no empty rule");
  assert.equal(k.textWidth("abcd"), 0.55 * 20.5 * 4, "labels are measured in the project's size");
  const cls = (p) => ({ classes: { "fig-x": p } }), both = (k, v) => ({ tokens: { dark: { [k]: v }, light: { [k]: v } } });
  const refused = [
    [null, /the file must be an object/], [[], /the file must be an object/], [{ colours: {} }, /unknown key 'colours' in the file; fix: use one of font, tokens, classes/], [{ tokens: [] }, /tokens must be an object/], [{ tokens: { night: {} } }, /unknown key 'night' in tokens/],
    [{ font: "x}</style><script>" }, /font 'x\}/], [{ font: "url(x)" }, /font/], [{ font: "" }, /font/],
    [both("bg", "red"), /token 'bg' in dark is 'red'; fix: write it as #rrggbb/], [{ tokens: { light: { bg: "#fff" } } }, /token 'bg' in light is '#fff'/], [both("bg", "#fffffff"), /token 'bg'/], [both("bg", "x#ffffff"), /token 'bg'/],
    [both("A", "#ffffff"), /token name 'A'/], [both("a}", "#ffffff"), /token name/], [both("1", "#ffffff"), /token name/], [both("none", "#ffffff"), /token name 'none'/],
    [{ tokens: { dark: { leaf: "#ffffff" } } }, /token 'leaf' is in dark and not in light; fix: give it a colour in both/], [{ tokens: { light: { leaf: "#ffffff" } } }, /token 'leaf' is in light and not in dark/],
    [{ classes: [] }, /classes must be an object/], [{ classes: { x: {} } }, /class 'x'; fix: start its name with fig-/], [{ classes: { "fig-x}y": {} } }, /class 'fig-x\}y'/], [{ classes: { "a fig-x": {} } }, /class 'a fig-x'/], [cls(1), /class 'fig-x' must be an object/],
    [cls({ filter: "x" }), /unknown key 'filter' in class 'fig-x'; fix: use one of fill, stroke, stroke-width, stroke-dasharray, stroke-linejoin, stroke-linecap, font-size, font-weight/],
    ...["fill", "stroke"].flatMap((p) => [[cls({ [p]: "red" }), new RegExp(`${p} of 'fig-x' is 'red', which is no token; fix: add it to tokens in dark and light, or write none`)], [cls({ [p]: "url(#x)" }), new RegExp(`${p} of 'fig-x'`)], [cls({ [p]: "toString" }), new RegExp(`${p} of 'fig-x'`)]]),
    ...["stroke-width", "stroke-dasharray", "stroke-linejoin", "stroke-linecap", "font-size", "font-weight"].flatMap((p) => ["1;}", "", "}2", "x"].map((v) => [cls({ [p]: v }), new RegExp(`${p} of 'fig-x' is`)])),
    [cls({ "font-size": "2em" }), /font-size/], [cls({ "font-weight": "750" }), /font-weight/], [cls({ "font-weight": "1700" }), /font-weight/], [cls({ "stroke-width": "2px" }), /stroke-width/], [cls({ "stroke-dasharray": "4  4" }), /stroke-dasharray/],
  ];
  for (const [value, message] of refused) assert.throws(() => loadStyle(value), (x) => x.message.startsWith("style: ") && message.test(x.message), JSON.stringify(value));
  for (const p of [{ "stroke-width": "2" }, { "stroke-width": "2.5" }, { "stroke-dasharray": "none" }, { "stroke-linejoin": "miter" }, { "stroke-linejoin": "round" }, { "stroke-linecap": "round" }, { "stroke-linecap": "square" }, { "font-size": "9px" }]) loadStyle(cls(p));
});
test("the kit takes only what it drew, classes of the style, and numbers", () => {
  for (const no of ["<g/>", { tag: "script", attrs: {} }, null]) assert.throws(() => scene([no]), (x) => x.message.startsWith(`the body holds ${JSON.stringify(no)}, which the kit did not draw; fix: draw with s.path`));
  assert.throws(() => scene(makeKit(theme).mark([1, 1])), /did not draw/, "another kit may have another style");
  assert.throws(() => s.path("M0 0", "fig-nope"), /^Error: class 'fig-nope' is not in the style; fix: /);
  assert.throws(() => s.text([0, 0], "x", "toString"), /class 'toString' is not in the style/);
  assert.throws(() => render(scene(s.mark([NaN, 1])), theme), /^Error: cx of a circle is NaN; fix: find the calculation that gave no number/);
  assert.throws(() => render(scene(s.line([0, 0], [1 / 0, 0])), theme), /d of a path is M0 0 LInfinity 0/);
  assert.throws(() => render(s.doc(NaN, 9, "T", "D", []), theme), /the width is NaN/);
  assert.throws(() => render(s.doc(9, NaN, "T", "D", []), theme), /the height is NaN/);
  assert.match(render(scene(s.text([1, 2], 7)), theme), /text-anchor="start">7<\/text>/);
  render(s.doc(9, 9, undefined, undefined, []), theme);
  assert.throws(() => s.arrow([0, 0], [9, 0]), /^Error: the last run of an arrow is 9 units and its head needs 9; fix: move its ends apart/);
  assert.throws(() => s.arrow([0, 0], [6, 6]), /is 8\.49 units/);
  assert.equal(s.box([0, 1.23456, 9, 9])[0].meta.node.id, "[0, 1.23, 9, 9]");
  assert.deepEqual(s.connect([0, 0, 40, 40], [100, 0, 40, 40])[1].meta.arrow, { tip: [97, 20], target: outline([100, 0, 40, 40]) });
  // the label of a straight arrow: right of an upright one, above the others, 4 units clear of the line
  const at = (b, label = "abcd") => { const { x, y } = s.arrow([0, 0], b, { label })[2].attrs; return [x, y].map((v) => +v.toFixed(1)); };
  assert.deepEqual([at([0, 100]), at([0, -100]), at([100, 0]), at([-100, 0])], [[17.2, 54], [17.2, -46], [50, -6], [-50, -6]]);
  assert.deepEqual([at([60, 80]), at([-60, 80]), at([60, -80]), at([-60, -80])], [[44.5, 33.1], [-44.5, 33.1], [15.5, -46.9], [-15.5, -46.9]]);
  s.arrow([0, 0], [9.1, 0]);
  assert.equal(s.arrow([0, 0], [100, 0])[1].attrs.d, "M100 0 L91 4.5 L91 -4.5 Z", "the tip is exactly at the end");
});
test("the outline of each shape", () => {
  const near = (poly, want) => poly.forEach((p, i) => assert.ok(g.length(g.sub(p, want[i])) < 1e-9, `${p}`));
  near(outline([0, 0, 40, 20]), [[0, 0], [40, 0], [40, 20], [0, 20]]);
  near(outline([0, 0, 40, 20], "decision"), [[20, 0], [40, 10], [20, 20], [0, 10]]);
  near(outline([0, 0, 40, 20], "io"), [[10, 0], [40, 0], [30, 20], [0, 20]]);
  for (const [r, n] of [[[0, 0, 40, 20], 50], [[0, 0, 20, 40], 50], [[0, 0, 20, 20], 48]]) {
    const poly = outline(r, "terminal"), [cx, cy, k] = [r[2] / 2, r[3] / 2, 10];
    assert.equal(poly.length, n);
    for (const [x, y] of poly) assert.ok(Math.abs(Math.hypot(Math.max(0, Math.abs(x - cx) - (cx - k)), Math.max(0, Math.abs(y - cy) - (cy - k))) - k) < 1e-9, `${x}, ${y}`);
  }
});

// ---------- the layout, where a picture of one figure is not enough
const arrowsOf = (spec) => { const sc = compile(spec, s); return { sc, tips: sc.body.filter((e) => e.meta?.arrow).map((e) => e.meta.arrow), routes: sc.body.filter((e) => e.meta?.route).map((e) => e.meta.route), boxes: Object.fromEntries(sc.body.filter((e) => e.meta?.node).map((e) => [e.meta.node.id, e.meta.node.r])) }; };
test("arrows run at right angles and end 2 units off the drawn shape, for any gap and width", () => {
  const shapes = ["step", "terminal", "decision", "io"];
  for (const direction of ["TB", "LR"]) for (const gap of [[40, 40], [47, 63], [90, 55]]) for (const minWidth of [40, 115, 150]) for (const from of shapes) for (const to of shapes) {
    const { sc, tips, routes } = arrowsOf({ ...FLOW, direction, gap, minWidth, nodes: [{ id: "a", label: "A", shape: from }, { id: "b", label: "B", shape: to }, { id: "c", label: "C" }], edges: [{ from: "a", to: "b" }, { from: "c", to: "b" }, { from: "b", to: "a" }] });
    for (const r of routes) r.slice(1).forEach((q, i) => assert.ok(q[0] === r[i][0] || q[1] === r[i][1], JSON.stringify(r)));
    for (const { tip, target } of tips) {
      const d = Math.min(...target.map((a, i) => { const b = target[(i + 1) % target.length], v = g.sub(b, a), t = Math.max(0, Math.min(1, g.dot(g.sub(tip, a), v) / g.dot(v, v))); return g.length(g.sub(tip, g.lerp(a, b, t))); }));
      assert.ok(d > 0.9 && d < 2.01, `${from} ${to}: ${d}`);
    }
    assert.deepEqual(check(sc, theme).filter((f) => !f.startsWith("label-overlap")), []);
  }
});
test("a diagram leads arrows to the side that faces the other box, or to the one that is named", () => {
  const cross = [["mid", 1, 1], ["up", 1, 0], ["down", 1, 2], ["west", 0, 1], ["east", 2, 1]].map(([id, x, y]) => ({ id, label: id, at: [x, y] }));
  const ends = (edges) => arrowsOf({ ...GRID, nodes: cross, edges }).routes.map((r) => [r[0], r.at(-1)].join(" to "));
  assert.deepEqual(ends(["up", "down", "west", "east"].map((to) => ({ from: "mid", to }))), ["320,180 to 320,132", "320,240 to 320,288", "250,210 to 172,210", "390,210 to 468,210"]);
  assert.deepEqual(ends([{ from: "mid.top", to: "east" }, { from: "mid", to: "east.top" }, { from: "east.right", to: "up.right" }]), ["320,180 to 468,210", "390,210 to 540,178", "610,210 to 392,100"]);
});
test("arrows that share a side keep apart, up to the room there is", () => {
  const ids = (n) => Array.from({ length: n }, (_, i) => `n${i}`), star = (n, direction) => ({ ...FLOW, direction, nodes: [...ids(n).map((id) => ({ id, label: id })), { id: "z", label: "Z" }], edges: ids(n).map((id) => ({ from: id, to: "z" })).toReversed() });
  for (const [n, direction] of [[2, "TB"], [11, "TB"], [2, "LR"], [3, "LR"], [5, "LR"]]) {
    const { tips, boxes: { z } } = arrowsOf(star(n, direction)), on = tips.map(({ tip }) => tip[direction === "LR" ? 1 : 0]);
    assert.deepEqual([...new Set(on)].length, n, `${n} ${direction}: ${on}`);
    assert.deepEqual(on, on.toSorted((a, b) => b - a), "in the order of the boxes they come from");
    const [lo, size] = direction === "LR" ? [z[1], z[3]] : [z[0], z[2]];
    assert.ok(on.every((v) => v >= lo + 10 && v <= lo + size - 10));
  }
  // two boxes above z, of different width and with the same left edge: the arrows stand in the order of the middles
  const uneven = { ...GRID, nodes: [{ id: "w", label: "W", at: [0, 0], span: [3, 1] }, { id: "n", label: "N", at: [0, 1] }, { id: "z", label: "Z", at: [1, 2] }] }, down = (id) => ({ from: `${id}.bottom`, to: "z.top" });
  for (const list of [["w", "n"], ["n", "w"]]) { const { tips } = arrowsOf({ ...uneven, edges: list.map(down) }), x = (id) => tips[list.indexOf(id)].tip[0]; assert.ok(x("n") < x("w"), `${list}`); }
  // ports that line up with the other boxes would stand 20 apart here, too near for two arrow heads
  const near = arrowsOf({ ...GRID, minWidth: 40, nodes: [{ id: "a", label: "A", at: [0, 0] }, { id: "b", label: "bbbbbbbb", at: [0, 1], span: [1, 1] }, { id: "z", label: "Z", at: [0, 2], span: [3, 1] }, { id: "c", label: "C", at: [1, 0] }, { id: "e", label: "E", at: [2, 0] }], edges: [{ from: "a.bottom", to: "z.top" }, { from: "b.bottom", to: "z.top" }] });
  assert.equal(near.boxes.b[2] - near.boxes.a[2], 40);
  assert.ok(Math.abs(near.tips[0].tip[0] - near.tips[1].tip[0]) >= 30, JSON.stringify(near.tips.map((t) => t.tip)));
  assert.throws(() => compile(star(12, "TB"), s), /^Error: 12 arrows meet the top side of 'z', which has room for 11; fix: raise minWidth, or name other sides/);
  assert.throws(() => compile(star(6, "LR"), s), /^Error: 6 arrows meet the left side of 'z', which has room for 5; fix: give the box more lines \(sub\), or name other sides/);
  assert.equal(new Set(arrowsOf({ ...FLOW, direction: "LR", nodes: [...ids(10).map((id) => ({ id, label: id })), { id: "z", label: "Z", shape: "decision" }], edges: ids(10).map((id) => ({ from: id, to: "z" })) }).tips.map((t) => String(t.tip))).size, 1, "a decision takes them all at its corner");
});
test("ranks follow the arrows, an arrow back does not count, and a rank can be set", () => {
  const ys = (over) => { const { boxes } = arrowsOf({ ...FLOW, ...over }); return Object.keys(boxes).sort((a, b) => boxes[a][1] - boxes[b][1]).join(" "); };
  const nodes = ["c", "a", "b"].map((id) => ({ id, label: id }));
  assert.equal(ys({ nodes: nodes.toReversed(), edges: [{ from: "a", to: "b" }, { from: "b", to: "c" }, { from: "a", to: "c" }] }), "a b c");
  assert.equal(ys({ nodes: [nodes[1], nodes[2], nodes[0]], edges: [{ from: "a", to: "b" }, { from: "b", to: "c" }, { from: "c", to: "a" }] }), "a b c");
  assert.equal(ys({ nodes: [{ ...nodes[1], rank: 2 }, nodes[2], { ...nodes[0], rank: 1 }], edges: [] }), "b c a");
});
test("the order in a rank follows the neighbours above and below, and the lanes come first", () => {
  const order = (names, edges, over = {}, extra = {}) => { const { boxes } = arrowsOf({ ...FLOW, ...over, nodes: names.map((id) => ({ id, label: id, ...extra[id] })), edges: edges.map((e) => ({ from: e.split(" ")[0], to: e.split(" ")[1] })) }); return (...ids) => ids.toSorted((a, b) => boxes[a][0] - boxes[b][0]).join(" "); };
  assert.equal(order(["p", "q", "x", "y"], ["p y", "q x"])("x", "y"), "y x", "by the ranks above");
  assert.equal(order(["p", "q", "r", "x", "y"], ["p x", "q y", "r x"])("p", "q", "r"), "p r q", "by the ranks below");
  assert.equal(order(["p", "q", "r", "x", "y"], ["q x", "r x", "p y"])("x", "y"), "y x", "by the middle of two");
  assert.equal(order(["p", "q", "r", "z", "i", "w"], ["r z", "p w"], {}, { i: { rank: 1 } })("z", "i", "w"), "w i z", "a box without arrows keeps its place");
  const chain = (c) => Array.from({ length: 8 }, (_, i) => `${c}${i}`), steps = (c) => chain(c).slice(1).map((id, i) => `${chain(c)[i]} ${id}`), all = ["p", "q", "r"].flatMap(chain), runs = ["p", "q", "r"].flatMap(steps);
  const down = order(["x", "y", ...all], ["x p0", "y q0", "x r0", ...runs]), up = order([...all, "x", "y"], ["p7 x", "q7 y", "r7 x", ...runs]);
  for (const i of [0, 7]) { assert.equal(down(`p${i}`, `q${i}`, `r${i}`), `p${i} r${i} q${i}`); assert.equal(up(`p${i}`, `q${i}`, `r${i}`), `p${i} r${i} q${i}`, "all the way in one turn"); }
  const lanes = [{ id: "l", label: "L" }, { id: "m", label: "M" }], at = (lane) => ({ lane });
  assert.equal(order(["p", "q", "x", "y"], ["p y", "q x"], { lanes }, { p: at("l"), q: at("m"), x: at("l"), y: at("m") })("x", "y"), "x y", "the lane wins");
  assert.equal(order(["p", "q", "x", "y"], ["p x", "q y"], { lanes }, { p: at("m"), q: at("l"), x: at("l"), y: at("l") })("x", "y"), "y x", "a box in the first lane counts as further left");
});
test("a wide box stays 20 units inside its lane when its neighbour stands at the side", () => {
  const spec = (one, other) => ({ ...FLOW, lanes: [{ id: "l", label: "L" }], nodes: [{ id: "a", label: "A", lane: "l" }, { id: "b", label: "B", lane: "l" }, { id: "c", label: "w".repeat(33), lane: "l" }], edges: [{ from: one, to: "c" }] });
  for (const [from, left] of [["a", true], ["b", false]]) {
    const { sc, boxes: { c } } = arrowsOf(spec(from)), band = sc.body.find((e) => e.attrs.class === "fig-lane").attrs;
    const room = left ? c[0] - band.x : band.x + band.width - c[0] - c[2];
    assert.equal(room, 20, from);
  }
});
const side = (r, [x, y]) => (y <= r[1] ? "top" : y >= r[1] + r[3] ? "bottom" : x <= r[0] + r[2] / 2 ? "left" : "right");
test("a decision spreads its branches, and an arrow back takes the nearer side that is free", () => {
  // an id with d is a decision; `in` names a lane for a box
  const sides = (ids, edges, lanes, where = {}) => {
    const { routes, boxes } = arrowsOf({ ...FLOW, ...(lanes ? { lanes: lanes.map((id) => ({ id, label: id })) } : {}), nodes: ids.map((id) => ({ id, label: id, shape: id[0] === "d" ? "decision" : "step", ...(lanes ? { lane: where[id] ?? "m" } : {}) })), edges: edges.map((e) => ({ from: e.split(" ")[0], to: e.split(" ")[1] })) });
    return edges.map((e, i) => { const [a, b] = e.split(" "); return `${e}: ${side(boxes[a], routes[i][0])} ${side(boxes[b], routes[i].at(-1))}`; }).join(", ");
  };
  assert.equal(sides(["d", "b", "c"], ["d b", "d c"]), "d b: left top, d c: right top", "two that lie aside");
  assert.equal(sides(["d", "b", "c"], ["d c", "d b"]), "d c: right top, d b: left top");
  assert.equal(sides(["a", "b", "c"], ["a b", "a c"]), "a b: bottom top, a c: bottom top", "only a decision");
  assert.equal(sides(["d", "b", "c", "e"], ["d b", "d c", "d e"]), "d b: left top, d c: bottom top, d e: right top");
  assert.equal(sides(["a", "b", "c"], ["a b", "b c", "c a"]), "a b: bottom top, b c: bottom top, c a: right right");
  assert.equal(sides(["a", "d", "b"], ["a d", "d b", "d a"]), "a d: bottom top, d b: bottom top, d a: right right", "a branch ahead leaves both sides free");
  assert.equal(sides(["a", "d", "b", "c"], ["a d", "d b", "d c", "d a"]), "a d: bottom top, d b: left top, d c: right top, d a: right top", "no side free where it leaves");
  assert.equal(sides(["d", "b", "c"], ["d b", "d c", "b d"]), "d b: left top, d c: right top, b d: left top", "none free where it arrives");
  assert.equal(sides(["a", "d", "x"], ["a d", "a x", "d a"]), "a d: bottom top, a x: bottom top, d a: left left", "the left side is nearer");
  // the nearer side is taken
  assert.equal(sides(["a", "d", "y", "z"], ["a d", "d y", "d z", "d a"], ["l", "m", "r"], { z: "r" }), "a d: bottom top, d y: bottom top, d z: right top, d a: left left");
  assert.equal(sides(["a", "d", "y", "z"], ["a d", "d y", "d z", "d a"], ["l", "m", "r", "s"], { z: "l" }), "a d: bottom top, d y: bottom top, d z: left top, d a: right right");
  assert.equal(sides(["d0", "d1", "x", "y", "z"], ["d0 d1", "d0 x", "d1 y", "d1 z", "d1 d0"], ["l", "m", "r"], { x: "l", z: "r" }), "d0 d1: bottom top, d0 x: left top, d1 y: bottom top, d1 z: right top, d1 d0: left top", "free at one end only");
});
test("the name of a branch stands on the first run that can hold it", () => {
  const at = (label, gap, from = "d") => { const { sc } = arrowsOf({ ...FLOW, gap, nodes: [{ id: "d", label: "d", shape: "decision" }, ...["b", "c", "e"].map((id) => ({ id, label: id }))], edges: [{ from, to: "b", label }, { from: "d", to: "c" }, { from: "d", to: "e" }] }); const { x, y, "text-anchor": anchor } = sc.body.find((e) => e.text === label).attrs; return `${+x.toFixed(1)} ${y} ${anchor}`; };
  // from the left corner the runs are 90 across and 108 down; from the lower one a short way down, 170 across and down again
  assert.equal(at("no", [50, 60]), "209.4 132 middle");
  assert.equal(at("eleven char", [50, 60]), "148 164 start", "90 units do not hold 72.6 and its room");
  assert.equal(at("a long name of it", [50, 160], "d.bottom"), "318 214 start", "down, 40 units do for any name");
  assert.equal(at("a long name of it", [50, 40], "d.bottom"), "239.9 202 middle", "20 units do not");
  assert.match(at("a very long name that fits on no part of it", [50, 40], "d.bottom"), / 202 middle$/, "else the longest");
});
test("the distances without gap in the spec, and a spec without arrows", () => {
  const nodes = [{ id: "a", label: "A", rank: 0 }, { id: "b", label: "B", rank: 0 }, { id: "c", label: "C", rank: 1 }], { edges, ...bare } = FLOW;
  const gaps = (direction) => { const { boxes: { a, b, c } } = arrowsOf({ ...bare, direction, nodes }); return direction === "LR" ? [b[1] - a[1] - a[3], c[0] - a[0] - a[2]] : [b[0] - a[0] - a[2], c[1] - a[1] - a[3]]; };
  assert.deepEqual([gaps("TB"), gaps("LR")], [[50, 60], [40, 90]]);
  const { boxes: { a, b, c } } = arrowsOf({ kind: "diagram", title: "T", desc: "D", nodes: [...GRID.nodes, { id: "c", label: "C", at: [0, 1] }] });
  assert.deepEqual([b[0] - a[0] - a[2], c[1] - a[1] - a[3]], [80, 50]);
});
test("a flow chart takes the sides that are named, and faces a box of the same rank", () => {
  const sides = (edge, nodes) => { const { routes: [r], boxes } = arrowsOf({ ...FLOW, nodes, edges: [edge] }); return `${side(boxes.a, r[0])} ${side(boxes.b, r.at(-1))}`; };
  const two = [{ id: "a", label: "A" }, { id: "b", label: "B" }], level = [{ id: "a", label: "A", rank: 0 }, { id: "b", label: "B", rank: 0 }];
  assert.deepEqual([sides({ from: "a", to: "b" }, two), sides({ from: "a.left", to: "b" }, two), sides({ from: "a", to: "b.right" }, two), sides({ from: "a.right", to: "b.right" }, two), sides({ from: "a", to: "b" }, level), sides({ from: "a", to: "b" }, level.toReversed())],
    ["bottom top", "left top", "bottom right", "right right", "right left", "left right"]);
});
test("the same spec gives the same figure, and the spec stays as it is", () => {
  const spec = JSON.parse(read(path.join(FIXTURES, "branches.json"))), copy = structuredClone(spec);
  assert.equal(render(compile(spec, s), theme), render(compile(spec, s), theme));
  assert.deepEqual(spec, copy);
});
test("the canvas is as wide as its longest line of text", () => {
  for (const over of [{ title: "t".repeat(60) }, { subtitle: "s".repeat(90) }, { notes: ["n", "n".repeat(90)] }]) for (const spec of [FLOW, GRID]) assert.deepEqual(check(compile({ ...spec, ...over }, s), theme), []);
});
test("the router goes around a box, shares no cells it can avoid, and gives up when there is no way", () => {
  const route = makeRouter(300, 300, [[100, 30, 40, 170]]), right = [1, 0];
  const first = route([60, 100], [200, 100], right, right), second = route([60, 100], [200, 100], right, right);
  assert.deepEqual(first.at(0), [60, 100]);
  assert.deepEqual(first.at(-1), [200, 100]);
  for (const r of [first, second]) r.slice(1).forEach((q, i) => { assert.ok(q[0] === r[i][0] || q[1] === r[i][1]); assert.ok(Math.max(q[0], r[i][0]) <= 80 || Math.min(q[0], r[i][0]) >= 160 || q[1] <= 10 || q[1] >= 220, `${r[i]} to ${q}`); });
  assert.notDeepEqual(first, second);
  assert.deepEqual(makeRouter(200, 200, [[80, 110, 20, 20]])([100, 60], [130, 120]).filter((p, i, all) => !i || i === all.length - 1 || (all[i - 1][0] !== all[i + 1][0] && all[i - 1][1] !== all[i + 1][1])), [[100, 60], [130, 60], [130, 120]], "one bend, though two bends reach a cell on the way sooner");
  const ys = (box, y) => makeRouter(300, 300, [box])([60, y], [200, y]).map((p) => p[1]);
  assert.equal(Math.min(...ys([100, 60, 40, 170], 100)), 40, "the shorter way of two with as many bends");
  assert.equal(Math.max(...ys([100, 70, 40, 170], 200)), 260);
  const twice = makeRouter(200, 200, [[40, 90, 10, 10]]), top = () => Math.min(...twice([30, 100], [70, 20]).map((p) => p[1]));
  assert.deepEqual([top(), top()], [20, 10], "a longer way rather than used cells");
  // the last way is one cell inside the canvas, on each side
  const around = (box, a = [60, 100], b = [200, 100], d = right) => makeRouter(300, 300, [box])(a, b, d, d), down = [0, 1];
  assert.ok(around([100, 0, 40, 270]).some((p) => p[1] === 290));
  assert.ok(around([100, 30, 40, 270]).some((p) => p[1] === 10));
  assert.ok(around([0, 100, 270, 40], [100, 60], [100, 200], down).some((p) => p[0] === 290));
  assert.ok(around([30, 100, 270, 40], [100, 60], [100, 200], down).some((p) => p[0] === 10));
  for (const args of [[[100, 0, 40, 280]], [[100, 20, 40, 280]], [[10, 100, 270, 40], [100, 60], [100, 200], down], [[20, 100, 280, 40], [100, 60], [100, 200], down]]) assert.throws(() => around(...args), /no way/);
  assert.throws(() => makeRouter(300, 300, [[100, 0, 40, 300]])([60, 100], [200, 100], right, right), /^Error: no way for an arrow from \[60,100\] to \[200,100\]; fix: raise gap, or name other sides/);
});

test("the guide renders, builds and checks a five-step flow in a new project", (t) => {
  const cwd = temp(t), steps = ["Order", "Pack", "Arrive", "Scan", "Leave"];
  const desc = steps.join(", then ") + ".";
  const nodes = steps.map((label) => ({ id: label.toLowerCase(), label }));
  const edges = nodes.slice(1).map(({ id }, i) => ({ from: nodes[i].id, to: id }));
  const dir = put(path.join(cwd, "figures"), { "loan.json": { ...FLOW, desc, nodes, edges } });
  const guide = read(path.join(SKILL, "SKILL.md"));
  const commands = [...guide.matchAll(/^ *node "\$skill\/scripts\/figure.mjs" (.+)$/gm)].map((m) => m[1].split(" "));
  assert.deepEqual(commands.map(([verb]) => verb), ["render", "build", "check"]);
  for (const args of commands) {
    const result = spawnSync(process.execPath, [CLI, ...args], { cwd, encoding: "utf8" });
    assert.equal(result.status, 0, result.stderr + result.stdout);
    const svg = read(path.join(dir, "loan.svg"));
    assert.ok(svg.includes(`<desc>${desc}</desc>`));
    for (const step of steps) assert.ok(svg.includes(`>${step}</text>`));
  }
});
