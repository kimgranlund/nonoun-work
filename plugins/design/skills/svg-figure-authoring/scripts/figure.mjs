#!/usr/bin/env node
import './node-version.mjs';
// The one command of the skill: figures from a JSON spec or a small module, each one checked. Node 22 or later,
// nothing to install, no network. It writes where it is told to, and never into the folder of the skill.
import fs from "node:fs";
import path from "node:path";
import { parseArgs } from "node:util";
import { pathToFileURL } from "node:url";
import * as g from "./geom.mjs";
import { loadStyle, makeKit, render } from "./style.mjs";
import { compile } from "./layout.mjs";
import { check } from "./rules.mjs";

const USAGE = `usage: node figure.mjs render (--spec FILE.json | --module FILE.mjs) [-o FILE.svg] [--style FILE.json]
       node figure.mjs build --figures FOLDER [--style FILE.json]
       node figure.mjs check --figures FOLDER [--style FILE.json]

render  one figure: to FILE.svg, or to the output without -o; its findings follow on the error output
build   every .json and .mjs in FOLDER to an .svg beside it, with the findings
check   the same without writing: a finding, or an .svg that differs from its source, is an error
--style a style file laid over the default one; inside FOLDER it does not count as a figure
exit    0 clean, 1 with findings, 2 when the command, a file or a figure cannot be read`;
const SKILL = fs.realpathSync.native(new URL("..", import.meta.url));
const STRING = { type: "string" };
const OPTIONS = {
  render: { spec: STRING, module: STRING, out: { type: "string", short: "o" }, style: STRING },
  build: { figures: STRING, style: STRING },
  check: { figures: STRING, style: STRING },
};

function readJSON(file) {
  const text = fs.readFileSync(file, "utf8");
  try { return JSON.parse(text); } catch (x) { throw new Error(`${file} is not JSON: ${x.message}; fix: correct it there`); }
}

/** One figure from its source: a spec is only read as data; a module is code, and its build() gets { g, s }. */
async function figure(file, asModule, theme) {
  const s = makeKit(theme);
  let scene, allow;
  if (asModule) {
    const source = await import(pathToFileURL(file).href);
    if (typeof source.build !== "function") throw new Error("it exports no build(); fix: export function build({ g, s }), or move a helper into a folder below");
    scene = await source.build({ g, s });
    if (!scene?.body) throw new Error("build() gave no figure; fix: return s.doc(width, height, title, desc, body)");
    allow = source.allow;
  } else {
    const spec = readJSON(file);
    scene = compile(spec, s);
    allow = spec.allow;
  }
  return { findings: check(scene, theme, allow), svg: render(scene, theme) };
}

const stem = (file) => file.slice(0, -path.extname(file).length);
function write(file, svg) {
  const exists = fs.existsSync(file);
  const place = fs.realpathSync.native(exists ? file : path.dirname(file));
  if ((place + path.sep).startsWith(SKILL + path.sep)) throw new Error(`${file} lies in the folder of the skill, which stays as it is; fix: write into your project`);
  if (!file.endsWith(".svg")) throw new Error(`${file} does not end in .svg; fix: name an .svg file`);
  // A dangling link looks absent to existsSync. Exclusive creation never follows it.
  fs.writeFileSync(file, svg, { flag: exists ? "w" : "wx" });
}

/** The sources in a folder, without the style file. Everything else that ends in .json or .mjs must be a figure. */
function sources(folder, style) {
  const files = fs.readdirSync(folder).filter((f) => /\.(json|mjs)$/.test(f)).map((f) => path.join(folder, f)).filter((f) => !style || path.resolve(f) !== path.resolve(style));
  if (!files.length) throw new Error(`${folder} holds no figure; fix: put .json specs or .mjs modules directly into it`);
  const names = files.map(stem), twice = names.find((n, i) => names.indexOf(n) < i);
  if (twice) throw new Error(`${twice}.json and ${twice}.mjs would write the same .svg; fix: rename one`);
  return files;
}

async function main([command, ...rest]) {
  if (command === "--help" || command === "-h") { console.log(USAGE); return 0; }
  if (!Object.hasOwn(OPTIONS, command)) throw new Error(`${command ? `unknown command '${command}'` : "no command"}\n${USAGE}`);
  const { values: { spec, module, out, style, figures } } = parseArgs({ args: rest, options: OPTIONS[command] });
  const theme = loadStyle(style === undefined ? {} : readJSON(style));

  if (command === "render") {
    if (!spec === !module) throw new Error(`render takes one of --spec and --module\n${USAGE}`);
    const { svg, findings } = await figure(spec || module, !spec, theme);
    if (out) write(out, svg); else process.stdout.write(svg);
    for (const f of findings) console.error(`finding: ${f}`);
    return findings.length ? 1 : 0;
  }
  if (!figures) throw new Error(`${command} needs --figures FOLDER\n${USAGE}`);
  const files = sources(figures, style);
  let count = 0;
  for (const file of files) {
    const target = `${stem(file)}.svg`, errors = [];
    try {
      const { svg, findings } = await figure(file, file.endsWith(".mjs"), theme);
      errors.push(...findings);
      if (command === "build") write(target, svg);
      else if (!fs.existsSync(target) || fs.readFileSync(target, "utf8") !== svg) errors.push(`${path.basename(target)} is missing or differs from its source; fix: run build, and look at the figure again`);
    } catch (x) { errors.push(...x.message.split("\n")); }
    console.log(`${errors.length ? "FAIL" : "ok  "} ${file}`);
    for (const e of errors) console.log(`     ${e}`);
    count += errors.length;
  }
  console.log(`${command}: ${files.length} figures, ${count} errors`);
  return count ? 1 : 0;
}

try {
  process.exitCode = await main(process.argv.slice(2));
} catch (x) {
  console.error(`error: ${x.message}`);
  process.exitCode = 2;
}
