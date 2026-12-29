// The format of a spec, the JSON source of a diagram or a flow chart. validate() returns every problem with its
// fix and guesses nothing: an unknown key or a value of the wrong kind stops the figure.
import { isObject } from "./style.mjs";

const whole = (from, to) => (v) => Number.isInteger(v) && v >= from && v <= to;
const listOf = (ok, n) => (v) => Array.isArray(v) && (n ? v.length === n : v.length > 0) && v.every(ok);
const isText = (v) => typeof v === "string" && v.trim() !== "";
const matches = (re) => (v) => typeof v === "string" && re.test(v);
const oneOf = (...names) => [(v) => names.includes(v), `one of ${names.join(", ")}`];

const TEXT = [isText, "a text that is not empty"];
const TEXTS = [listOf(isText), "a list of texts"];
const SUB = [(v) => isText(v) || listOf(isText)(v), "a text or a list of texts"];
const LIST = [Array.isArray, "a list"];
const FLAG = [(v) => typeof v === "boolean", "true or false"];
const ID = [matches(/^[\w-]+$/), "an id of letters, digits, _ and -"];
const IDS = [listOf(ID[0]), "a list of node ids"];
const END = [matches(/^[\w-]+(\.(top|right|bottom|left))?$/), "a node id, or id.top, id.right, id.bottom or id.left"];
const CELL = [listOf(whole(0, 49), 2), "[column, row], whole numbers from 0 to 49"];
const SPAN = [listOf(whole(1, 50), 2), "[columns, rows], whole numbers from 1 to 50"];
const ROWS = [listOf(whole(0, 49)), "a list of row numbers, from 0 to 49"];
const RANK = [whole(0, 49), "a whole number from 0 to 49"];
const GAP = [listOf(whole(40, 400), 2), "[across, along], whole numbers from 40 to 400"];
const WIDTH = [whole(40, 1000), "a whole number from 40 to 1000"];

// Each object of a spec: its keys, what each may hold, and which must be there.
const EDGE = { must: ["from", "to"], from: END, to: END, label: TEXT, hi: FLAG };
const COMMON = { kind: TEXT, title: TEXT, desc: TEXT, subtitle: TEXT, notes: TEXTS, nodes: LIST, edges: LIST, gap: GAP, minWidth: WIDTH, allow: LIST };
const KINDS = {
  diagram: {
    top: { must: ["title", "desc", "nodes"], ...COMMON, layers: LIST, groups: LIST },
    nodes: { must: ["id", "label", "at"], id: ID, label: TEXT, sub: SUB, hi: FLAG, at: CELL, span: SPAN },
    edges: EDGE,
    layers: { must: ["label", "rows"], label: TEXT, rows: ROWS },
    groups: { must: ["label", "nodes"], label: TEXT, nodes: IDS },
  },
  flowchart: {
    top: { must: ["title", "desc", "nodes"], ...COMMON, lanes: LIST, direction: oneOf("TB", "LR"), minLane: WIDTH },
    nodes: { must: ["id", "label"], id: ID, label: TEXT, sub: SUB, hi: FLAG, shape: oneOf("step", "terminal", "decision", "io"), lane: ID, rank: RANK },
    edges: EDGE,
    lanes: { must: ["id", "label"], id: ID, label: TEXT },
  },
};

function shape(v, { must, ...known }, where) {
  if (!isObject(v)) return [`${where} is ${JSON.stringify(v)}; fix: write an object, { ... }`];
  return [
    ...Object.keys(v).filter((k) => !Object.hasOwn(known, k)).map((k) => `${where}: unknown key '${k}'; fix: remove it, or use one of ${Object.keys(known).join(", ")}`),
    ...must.filter((k) => !Object.hasOwn(v, k)).map((k) => `${where}: '${k}' is missing; fix: add ${known[k][1]}`),
    ...Object.entries(known).filter(([k, [ok]]) => Object.hasOwn(v, k) && !ok(v[k])).map(([k, [, say]]) => `${where}: '${k}' is ${JSON.stringify(v[k])}; fix: write ${say}`),
  ];
}

/** The problems of a spec, each with its fix; an empty list when it is sound. */
export function validate(spec) {
  if (!Object.hasOwn(KINDS, spec?.kind)) return [`the spec has no known kind; fix: write an object with "kind": "diagram" or "kind": "flowchart"`];
  const { top, ...parts } = KINDS[spec.kind];
  const wrong = shape(spec, top, "the spec");
  for (const [part, table] of Object.entries(parts))
    if (Array.isArray(spec[part])) spec[part].forEach((v, i) => wrong.push(...shape(v, table, `${part}[${i}]${v?.id ? ` '${v.id}'` : ""}`)));
  if (Array.isArray(spec.allow)) spec.allow.forEach((entry, i) => {
    if (!isObject(entry)) return;
    for (const key of Object.keys(entry)) if (!["rule", "match", "reason"].includes(key))
      wrong.push(`allow[${i}]: unknown key '${key}'; fix: remove it, or use one of rule, match, reason`);
  });
  if (wrong.length) return wrong;

  // every value has its form from here on; now what they say about each other
  const { nodes, edges = [], lanes = [], layers = [], groups = [] } = spec, errs = [];
  if (!nodes.length) errs.push("the spec: 'nodes' is empty; fix: add a node");
  const twice = (list, what) => list.forEach(({ id }, i) => { if (list.findIndex((x) => x.id === id) < i) errs.push(`two ${what} have the id '${id}'; fix: rename one`); });
  twice(nodes, "nodes");
  twice(lanes, "lanes");
  const isNode = (id) => nodes.some((n) => n.id === id);
  for (const e of edges) for (const end of [e.from, e.to]) if (!isNode(end.split(".")[0])) errs.push(`edge ${e.from} -> ${e.to}: '${end}' is not a node; fix: use the id of a node`);
  for (const e of edges) if (e.from.split(".")[0] === e.to.split(".")[0]) errs.push(`edge ${e.from} -> ${e.to} ends at its own box; fix: add a box for what happens on the way`);
  for (const g of groups) for (const id of g.nodes) if (!isNode(id)) errs.push(`group '${g.label}': '${id}' is not a node; fix: use the id of a node`);
  if (spec.kind === "flowchart") {
    for (const n of nodes) if ((lanes.length || n.lane) && !lanes.some((l) => l.id === n.lane)) errs.push(`node '${n.id}': lane '${n.lane}' is not in lanes; fix: give the node the id of a lane`);
  } else {
    const cells = new Map();
    for (const { id, at: [c, r], span: [across, down] = [1, 1] } of nodes) for (let i = c; i < c + across; i++) for (let j = r; j < r + down; j++) {
      if (cells.has(`${i}, ${j}`)) errs.push(`nodes '${cells.get(`${i}, ${j}`)}' and '${id}' both cover the cell [${i}, ${j}]; fix: move one or shorten its span`);
      cells.set(`${i}, ${j}`, id);
    }
    const last = Math.max(...nodes.map(({ at, span = [1, 1] }) => at[1] + span[1])) - 1;
    for (const l of layers) if (l.rows.some((r) => r > last)) errs.push(`layer '${l.label}': the last row with a node is ${last}; fix: name rows from 0 to ${last}`);
  }
  return errs;
}
