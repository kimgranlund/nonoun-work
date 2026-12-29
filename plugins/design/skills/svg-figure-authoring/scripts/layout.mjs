// The layout of the two kinds that come from a spec: a diagram (boxes on a grid, groups, layers) and a flow chart
// (steps, decisions and ends in ranks, with lanes). Both become the same scene a figure module draws, through the
// same kit. Arrows are led around the boxes by one router on a 10-unit grid. The same spec always gives the
// same SVG. Label widths are estimates, so boxes get slack.
import { outline } from "./style.mjs";
import { validate } from "./spec.mjs";

const GRID = 10, MARGIN = 30, TOP = 70, NOTE_LINE = 20;
// a box is a multiple of two cells wide and high, so the middle of each side lies on the grid
const snapUp = (v, q = 2 * GRID) => Math.ceil(v / q) * q;
const snapDown = (v) => Math.floor(v / (2 * GRID)) * 2 * GRID;
const snap = (v) => Math.round(v / GRID) * GRID;
const SIDES = { top: [0, -1], bottom: [0, 1], left: [-1, 0], right: [1, 0] };
const across = (side) => side === "top" || side === "bottom";
const centre = ([x, y, w, h]) => [x + w / 2, y + h / 2];
const lines = (n) => [n.label, ...[n.sub ?? []].flat()];

function nodeSize(s, n, least) {
  const widest = Math.max(...lines(n).map((t, i) => s.textWidth(t, i === 0 ? "fig-label" : "fig-label-sm")));
  const w = snapUp(Math.max(least, widest + 36)), h = snapUp(26 + 18 * lines(n).length);
  if (n.shape === "decision") return [snapUp(w * 1.25), snapUp(h * 1.6)];
  return n.shape === "io" ? [w + 2 * GRID, h] : [w, h];
}
const drawNode = (s, n, r) => s.box(r, lines(n), { hi: n.hi, shape: n.shape, id: n.id });

// ---------- ports: where an arrow leaves or enters a box
/** Port k of `of` on one side of the bounding box; a decision has only its four corners. */
function port(n, [x, y, w, h], side, k, of) {
  let off = 0;
  if (n.shape !== "decision") {
    const len = across(side) ? w : h, even = Array.from({ length: of }, (_, i) => snap((len - 4 * GRID) * ((i + 1) / (of + 1) - 0.5)));
    off = even[k];
    // on a short side two even ports can fall together: then take grid points, at least one cell from the corners
    if (new Set(even).size < of) off = (Math.floor(((k + 0.5) * (len / GRID - 1)) / of) + 1) * GRID - len / 2;
  }
  return { top: [x + w / 2 + off, y], bottom: [x + w / 2 + off, y + h], left: [x, y + h / 2 + off], right: [x + w, y + h / 2 + off] }[side];
}
/** The same port on the drawn outline: a slanted or round side lies inside the bounding box. */
function onOutline(p, side, poly) {
  const [m, c] = across(side) ? [1, 0] : [0, 1], hits = [];
  poly.forEach((a, i) => {
    const b = poly[(i + 1) % poly.length];
    if ((a[c] - p[c]) * (b[c] - p[c]) <= 0) hits.push(a[m] + ((p[c] - a[c]) / (b[c] - a[c])) * (b[m] - a[m]));
  });
  const q = [...p];
  q[m] = SIDES[side][m] > 0 ? Math.max(...hits) : Math.min(...hits);
  return q;
}

// ---------- the router: the cheapest way over grid points; boxes are blocked with one cell around them, bends and used cells cost extra
export function makeRouter(w, h, boxes) {
  const nx = w / GRID + 1, ny = h / GRID + 1, BEND = 6, REUSE = 4, DIRS = Object.values(SIDES);
  const blocked = new Uint8Array(nx * ny), used = new Uint16Array(nx * ny);
  for (const [x, y, bw, bh] of boxes)
    for (let i = x / GRID - 1; i <= (x + bw) / GRID + 1; i++)
      for (let j = y / GRID - 1; j <= (y + bh) / GRID + 1; j++) blocked[j * nx + i] = 1;
  /** The cells from a to b. Both stand one cell off a box, on blocked ground, so a path can only leave and arrive straight. */
  return function route(a, b) {
    const [ai, aj, bi, bj] = [...a, ...b].map((v) => v / GRID), cost = new Map(), from = new Map(), open = [];
    const reach = (c, i, j, d, before) => {
      const k = (j * nx + i) * 4 + d;                                         // the best way to a cell differs by direction
      if (c >= cost.get(k)) return;
      cost.set(k, c);
      from.set(k, before);
      open.push([c, i, j, d, k]);
    };
    reach(0, ai, aj, 0);
    while (open.length) {
      let best = 0;
      open.forEach((o, k) => { if (o[0] < open[best][0]) best = k; });
      const [c, i, j, d, key] = open.splice(best, 1)[0];
      if (i === bi && j === bj) {
        const pts = [];
        for (let k = key; k !== undefined; k = from.get(k)) { const cell = Math.floor(k / 4); used[cell]++; pts.unshift([(cell % nx) * GRID, Math.floor(cell / nx) * GRID]); }
        return pts;
      }
      DIRS.forEach(([dx, dy], nd) => {
        const ni = i + dx, nj = j + dy, cell = nj * nx + ni;
        if (ni < 1 || nj < 1 || ni >= nx - 1 || nj >= ny - 1) return;         // never along the edge of the canvas
        if (blocked[cell] && !(ni === bi && nj === bj)) return;
        reach(c + 1 + (nd !== d ? BEND : 0) + used[cell] * REUSE, ni, nj, nd, key);
      });
    }
    throw new Error(`no way for an arrow from [${a}] to [${b}]; fix: raise gap, or name other sides`);
  };
}
/** Only the points where a path turns, and its two ends. */
const corners = (pts) => pts.filter((p, i) => {
  const a = pts[i - 1], b = pts[i + 1];
  return !a || !b || !((a[0] === p[0] && p[0] === b[0]) || (a[1] === p[1] && p[1] === b[1]));
});

// ---------- arrows and their labels, for both kinds
function sideToward(r1, r2) {
  const [a, b] = [centre(r1), centre(r2)], dx = (b[0] - a[0]) / (r1[2] + r2[2]), dy = (b[1] - a[1]) / (r1[3] + r2[3]);
  return Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "right" : "left") : dy > 0 ? "bottom" : "top";
}
function drawEdges(s, spec, rects, W, H, chooseSides) {
  const byId = new Map(spec.nodes.map((n) => [n.id, n]));
  const edges = (spec.edges ?? []).map((e) => {
    const [a, as] = e.from.split("."), [b, bs] = e.to.split("."), [sa, sb] = chooseSides(a, b, as, bs);
    return { ...e, ends: [{ id: a, side: sa, other: b }, { id: b, side: sb, other: a }] };
  });
  // the arrows that share a side of a box stand in the order of their other ends, so fewer cross
  const shared = new Map();
  for (const e of edges) for (const end of e.ends) {
    const k = `${end.id}.${end.side}`;
    shared.set(k, [...(shared.get(k) ?? []), end]);
  }
  for (const list of shared.values()) {
    const { id, side } = list[0], n = byId.get(id), r = rects.get(id), [m, size] = across(side) ? [0, 2] : [1, 3];
    list.sort((x, y) => centre(rects.get(x.other))[m] - centre(rects.get(y.other))[m]);
    const room = r[size] / GRID - 1;
    if (n.shape !== "decision" && list.length > room)
      throw new Error(`${list.length} arrows meet the ${side} side of '${id}', which has room for ${room}; fix: ${across(side) ? "raise minWidth" : "give the box more lines (sub)"}, or name other sides`);
    // where it can, a port lines up with the box at the other end, which gives a straight arrow
    const want = list.map(({ other }) => {
      const o = rects.get(other), from = Math.max(r[m], o[m]) + 2 * GRID, to = Math.min(r[m] + r[size], o[m] + o[size]) - 2 * GRID;
      return n.shape !== "decision" && byId.get(other).shape !== "decision" && to >= from ? snap((from + to) / 2) : NaN;
    });
    const straight = want.every((v, i) => v - (want[i - 1] ?? -Infinity) >= 3 * GRID);
    list.forEach((end, i) => {
      end.p = port(n, r, side, i, list.length);
      if (straight) end.p[m] = want[i];
    });
  }
  const route = makeRouter(W, H, [...rects.values()]), out = [], labels = [];
  // the marked arrows come last, so they lie on top
  for (const e of [...edges].sort((x, y) => !!x.hi - !!y.hi)) {
    const [a, b] = e.ends.map(({ id, side, p }) => {
      const poly = outline(rects.get(id), byId.get(id).shape), [nx, ny] = SIDES[side];
      return { poly, dir: [nx, ny], p: onOutline(p, side, poly), stub: [p[0] + nx * GRID, p[1] + ny * GRID] };
    });
    const pts = corners([a.p, ...route(a.stub, b.stub), [b.p[0] + b.dir[0] * 2, b.p[1] + b.dir[1] * 2]]);   // the tip stops 2 units off the line of the box
    out.push(s.elbow(pts, { hi: e.hi, target: b.poly }));
    if (e.label) labels.push([e, pts]);
  }
  // a label stands beside the longest run, on a ground that keeps a crossing line out of the text
  for (const [e, pts] of labels) {
    const runs = pts.slice(1).map((q, i) => ({ p: pts[i], q, len: Math.abs(q[0] - pts[i][0]) + Math.abs(q[1] - pts[i][1]), up: q[0] === pts[i][0] }));
    const tw = s.textWidth(e.label, "fig-label-sm"), longest = runs.reduce((x, y) => (y.len > x.len ? y : x));
    let { p, q, up } = longest, at = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
    if (byId.get(e.ends[0].id).shape === "decision") {
      // the name of a branch stands where the branch leaves, on its first run that can hold it
      ({ p, q, up } = runs.find((r) => r.len >= (r.up ? 40 : tw + 30)) ?? longest);
      const d = up ? 20 : tw / 2 + 14;
      at = [p[0] + Math.sign(q[0] - p[0]) * d, p[1] + Math.sign(q[1] - p[1]) * d];
    }
    const [x, y] = up ? [at[0] + 8, at[1] + 4] : [at[0], at[1] - 8];
    out.push(s.rect([up ? x - 3 : x - tw / 2 - 3, y - 12, tw + 6, 16], "fig-label-bg", 3), s.text([x, y], e.label, "fig-label-sm", up ? "start" : "middle"));
  }
  return out;
}

// ---------- the frame: title, subtitle and notes; the canvas is at least as wide as they are
const top = ({ subtitle }) => (subtitle ? TOP + 20 : TOP);
const notesHeight = ({ notes = [] }) => (notes.length ? notes.length * NOTE_LINE + 10 : 0);
function frame(s, spec, width, height, draw) {
  const { title, subtitle, notes = [] } = spec, small = [subtitle ?? "", ...notes].map((t) => s.textWidth(t, "fig-label-sm"));
  const W = snapUp(Math.max(width, 2 * MARGIN + Math.max(s.textWidth(title, "fig-title"), ...small)), GRID), H = snapUp(height + notesHeight(spec), GRID);
  return s.doc(W, H, title, spec.desc, [
    s.text([MARGIN, 40], title, "fig-title"),
    subtitle ? s.text([MARGIN, 62], subtitle, "fig-label-sm") : [],
    draw(W, H),
    notes.map((t, i) => s.text([MARGIN, H - MARGIN + 8 - (notes.length - 1 - i) * NOTE_LINE], t, "fig-label-sm")),
  ]);
}

// ---------- diagram: boxes on a grid of columns and rows
function diagram(spec, s) {
  const { nodes, layers = [], groups = [], gap: [gx, gy] = [80, 50], minWidth = 140 } = spec;
  const span = (n) => n.span ?? [1, 1], sizes = new Map(nodes.map((n) => [n.id, nodeSize(s, n, minWidth)]));
  const track = (k, least) => {
    const size = Array(Math.max(...nodes.map((n) => n.at[k] + span(n)[k]))).fill(least);
    for (const n of nodes) if (!n.span) size[n.at[k]] = Math.max(size[n.at[k]], sizes.get(n.id)[k]);
    return size;
  };
  const inset = groups.length || layers.length ? 20 : 0;   // room for a frame or a band around the boxes
  const starts = (first, size, between) => size.reduce((at, v) => [...at, snap(at.at(-1) + v + between)], [first]);
  const colX = starts(MARGIN + (layers.length ? 120 : 0) + inset, track(0, minWidth), gx);
  const rowY = starts(top(spec) + (groups.length ? 30 : inset), track(1, 60), gy);
  const rects = new Map(nodes.map((n) => {
    const [c, r] = n.at, [sc, sr] = span(n), [w0, h0] = sizes.get(n.id);
    const cellW = colX[c + sc] - gx - colX[c], cellH = rowY[r + sr] - gy - rowY[r];
    const w = Math.max(w0, snapDown(cellW)), h = n.span ? Math.max(h0, snapDown(cellH)) : h0;
    return [n.id, [colX[c], snap(rowY[r] + (cellH - h) / 2), w, h]];
  }));
  return frame(s, spec, colX.at(-1) - gx + MARGIN + inset, rowY.at(-1) - gy + 30 + MARGIN, (W, H) => [
    layers.map(({ label, rows }) => {
      const y = rowY[Math.min(...rows)] - gy / 2 + 5, end = rowY[Math.max(...rows) + 1] - gy / 2 - 5;
      return [s.rect([MARGIN, y, W - 2 * MARGIN, end - y], "fig-lane-head", 8), s.text([MARGIN + 12, (y + end) / 2 + 4], label, "fig-label-sm")];
    }),
    groups.map(({ label, nodes: ids }) => {
      const rs = ids.map((id) => rects.get(id)), x = Math.min(...rs.map((r) => r[0])) - 20, y = Math.min(...rs.map((r) => r[1])) - 34;
      return s.region([x, y, Math.max(...rs.map((r) => r[0] + r[2])) + 20 - x, Math.max(...rs.map((r) => r[1] + r[3])) + 16 - y], label);
    }),
    nodes.map((n) => drawNode(s, n, rects.get(n.id))),
    drawEdges(s, spec, rects, W, H, (a, b, as, bs) => [as ?? sideToward(rects.get(a), rects.get(b)), bs ?? sideToward(rects.get(b), rects.get(a))]),
  ]);
}

// ---------- flow chart: ranks from the arrows, order by the middle of the neighbours, lanes
/** The rank of each node: the longest way to it, without the arrows that go back; a node's own `rank` wins. */
export function ranks(nodes, edges) {
  const state = new Map(), back = new Set(), rank = new Map(nodes.map((n) => [n.id, 0]));
  const visit = (v) => {
    if (state.has(v)) return;
    state.set(v, "open");
    for (const e of edges) if (e[0] === v) {
      if (state.get(e[1]) === "open") back.add(e);
      else visit(e[1]);
    }
    state.set(v, "done");
  };
  for (const n of nodes) visit(n.id);
  const forward = edges.filter((e) => !back.has(e));
  for (let pass = 0; pass < nodes.length; pass++) for (const [a, b] of forward) rank.set(b, Math.max(rank.get(b), rank.get(a) + 1));
  for (const n of nodes) if (n.rank !== undefined) rank.set(n.id, n.rank);
  return { rank, forward };
}
function flowchart(spec, s) {
  const { nodes, lanes = [], minWidth = 120, minLane = 200 } = spec, lr = spec.direction === "LR";
  const [gapCross, gapMain] = spec.gap ?? (lr ? [40, 90] : [50, 60]);
  const links = (spec.edges ?? []).map((e) => [e.from.split(".")[0], e.to.split(".")[0]]);
  const { rank, forward } = ranks(nodes, links), ids = nodes.map((n) => n.id);
  const lane = new Map(nodes.map((n) => [n.id, Math.max(0, lanes.findIndex((l) => l.id === n.lane))]));
  const before = (id) => forward.filter((e) => e[1] === id).map((e) => e[0]), after = (id) => forward.filter((e) => e[0] === id).map((e) => e[1]);
  const mean = (list) => list.reduce((t, v) => t + v, 0) / list.length;

  // the order in each rank: by lane, then by the middle of the neighbours, down and up in turn
  const rows = Array.from({ length: Math.max(...rank.values()) + 1 }, (_, r) => ids.filter((id) => rank.get(id) === r));
  const pos = new Map(rows.flatMap((row) => row.map((id, i) => [id, i])));
  for (let turn = 0; turn < 6; turn++) for (const row of turn % 2 ? rows.toReversed() : rows) {
    const near = turn % 2 ? after : before;
    const middle = new Map(row.map((id) => [id, near(id).length ? mean(near(id).map((x) => pos.get(x))) : pos.get(id)]));
    row.sort((x, y) => lane.get(x) - lane.get(y) || middle.get(x) - middle.get(y));
    row.forEach((id, i) => pos.set(id, i));
  }

  // bands across, one for each lane, as wide as its widest rank
  const sizes = new Map(nodes.map((n) => [n.id, nodeSize(s, n, minWidth)]));
  const [mainOf, crossOf] = lr ? [(id) => sizes.get(id)[0], (id) => sizes.get(id)[1]] : [(id) => sizes.get(id)[1], (id) => sizes.get(id)[0]];
  const inLane = (row, l) => row.filter((id) => lane.get(id) === l), bands = lanes.length || 1, head = lanes.length ? 36 : 0;
  const width = (list) => list.reduce((t, id) => t + crossOf(id) + gapCross, 0);
  const bandX = [lr ? top(spec) : MARGIN], mainStart = lr ? MARGIN : top(spec);
  for (let l = 0; l < bands; l++) bandX.push(bandX[l] + snapUp(Math.max(minLane, ...rows.map((row) => width(inLane(row, l)) + gapCross))));
  const deep = rows.map((row) => Math.max(0, ...row.map(mainOf))), rankY = [mainStart + head + 20];
  deep.forEach((v, r) => rankY.push(snap(rankY[r] + v + gapMain)));

  // the middle of each node across: spread in its band, then pulled toward the nodes before it
  const c = new Map();
  for (const row of rows) for (let l = 0; l < bands; l++) {
    const list = inLane(row, l);
    let at = (bandX[l] + bandX[l + 1] - width(list) + gapCross) / 2;
    for (const id of list) { c.set(id, at + crossOf(id) / 2); at += crossOf(id) + gapCross; }
  }
  for (let turn = 0; turn < 4; turn++) for (const row of rows) for (let l = 0; l < bands; l++) {
    const list = inLane(row, l), apart = (x, y) => (crossOf(x) + crossOf(y)) / 2 + gapCross;
    list.forEach((id, k) => {
      const pull = before(id).filter((p) => lane.get(p) === l);
      if (!pull.length) return;
      const low = k ? c.get(list[k - 1]) + apart(list[k - 1], id) : bandX[l] + crossOf(id) / 2 + 2 * GRID;
      const high = k + 1 < list.length ? c.get(list[k + 1]) - apart(list[k + 1], id) : bandX[l + 1] - crossOf(id) / 2 - 2 * GRID;
      c.set(id, Math.max(low, Math.min(high, mean(pull.map((p) => c.get(p))))));
    });
  }
  const rects = new Map(ids.map((id) => {
    const r = rank.get(id), main = snap(rankY[r] + (deep[r] - mainOf(id)) / 2), cross = snap(c.get(id) - crossOf(id) / 2);
    return [id, [...(lr ? [main, cross] : [cross, main]), ...sizes.get(id)]];
  }));

  // sides: forward along the ranks; a decision spreads its branches, and two that both lie aside take the two sides;
  // an arrow back goes around the outside, the nearer one when both ends have it free
  const [low, high] = lr ? ["top", "bottom"] : ["left", "right"], [behind, ahead] = lr ? ["left", "right"] : ["top", "bottom"];
  const middle = (id) => centre(rects.get(id))[lr ? 1 : 0], branches = new Map();
  for (const n of nodes) if (n.shape === "decision") {
    const to = after(n.id).sort((x, y) => middle(x) - middle(y));
    const off = to.map((id) => Math.abs(middle(id) - middle(n.id))), nearest = off.indexOf(Math.min(...off));
    to.forEach((id, i) => branches.set(`${n.id} ${id}`, to.length === 2 && Math.min(...off) > 0 ? [low, high][i] : i < nearest ? low : i > nearest ? high : ahead));
  }
  const taken = (id, side) => [...branches].some(([k, v]) => k.startsWith(`${id} `) && v === side);
  const chooseSides = (a, b, as, bs) => {
    const [ra, rb] = [rects.get(a), rects.get(b)], step = rank.get(b) - rank.get(a);
    if (as || bs || step === 0) return [as ?? sideToward(ra, rb), bs ?? sideToward(rb, ra)];
    if (step > 0) return [branches.get(`${a} ${b}`) ?? ahead, behind];
    const outer = middle(a) + middle(b) < bandX[0] + bandX.at(-1) ? [low, high] : [high, low];
    const free = outer.filter((x) => !taken(a, x)), both = free.find((x) => !taken(b, x));
    return both ? [both, both] : [free[0] ?? outer[0], behind];
  };
  const mainEnd = rankY.at(-1) - gapMain + 30, crossEnd = bandX.at(-1);
  return frame(s, spec, (lr ? mainEnd : crossEnd) + MARGIN, (lr ? crossEnd : mainEnd) + MARGIN, (W, H) => [
    lanes.map(({ label }, l) => {
      const [x, w] = [bandX[l], bandX[l + 1] - bandX[l]];
      return lr
        ? [s.rect([MARGIN, x, W - 2 * MARGIN, w], "fig-lane"), s.rect([MARGIN, x, s.textWidth(label, "fig-label-sm") + 20, 26], "fig-lane-head", 4), s.text([MARGIN + 10, x + 18], label, "fig-label-sm")]
        : [s.rect([x, mainStart, w, mainEnd - mainStart], "fig-lane"), s.rect([x + 4, mainStart + 4, w - 8, head - 8], "fig-lane-head", 4), s.text([x + w / 2, mainStart + head / 2 + 5], label, "fig-label-sm", "middle")];
    }),
    nodes.map((n) => drawNode(s, n, rects.get(n.id))),
    drawEdges(s, spec, rects, W, H, chooseSides),
  ]);
}

/** A spec as a scene, drawn with the kit `s`; stops with every problem of the spec when it has any. */
export function compile(spec, s) {
  const wrong = validate(spec);
  if (wrong.length) throw new Error(wrong.join("\n"));
  return (spec.kind === "diagram" ? diagram : flowchart)(spec, s);
}
