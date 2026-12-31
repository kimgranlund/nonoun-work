// A dimensioned drawing of a live component: the real thing, enlarged, with every length read back from it. It assumes no kit.
// spec: { root, parts: [{ name, select, inner }], axis: 'x' | 'y' | 'both' }. A selector may cross into a shadow root with ">>>", and "text(selector)" is the text inside it.
const deep = (from, path) => { let at = from; for (const step of path.split('>>>')) { const scope = at.shadowRoot && step !== path.split('>>>')[0] ? at.shadowRoot : at; at = scope.querySelector(step.trim()); if (!at) return null; } return at; };
const find = (host, select) => { const t = /^text\((.*)\)$/.exec(select), e = deep(host, t ? t[1] : select); if (!e) return null; if (!t) return e.getBoundingClientRect(); const r = document.createRange(), nodes = [...e.childNodes].filter((n) => n.nodeType === 3 && n.data.trim()); if (nodes.length) { r.setStartBefore(nodes[0]); r.setEndAfter(nodes.at(-1)); } else r.selectNodeContents(e); return r.getBoundingClientRect(); };
const tidy = (x) => Math.round(x * 100) / 100, print = (x) => String(tidy(x));
const ready = async (host) => { for (const e of host.querySelectorAll('*')) if (e.localName.includes('-')) { await Promise.race([customElements.whenDefined(e.localName), new Promise((r) => setTimeout(r, 3000))]); await e.updateComplete; } };

async function drawing(box, spec, context, scale) {
  const W = box.clientWidth; if (!W) return null;
  const turn = (box.turn = (box.turn ?? 0) + 1), host = document.createElement('div');
  host.inert = true; host.style.cssText = `transform-origin:0 0;transition:none;left:0;top:0;width:max-content;${scale === undefined ? '' : `font-size:${scale}px;`}${context.style ?? ''}`; // a kit may animate transform, and a rect read mid-way is wrong
  host.innerHTML = context.html; box.replaceChildren(host); await ready(host); if (turn !== box.turn) return null;
  const root = deep(host, spec.root ?? '*'); if (!root) throw new Error(`the drawing found nothing at ${spec.root}`);
  const flat = root.getBoundingClientRect(), lead = host.getBoundingClientRect(), small = W < 560, both = spec.axis === 'both', y = spec.axis === 'y' || both;
  const L = small ? 34 : 104, R = small ? 58 : 170, T = 58, z = Math.min(small ? 4 : 6, (W - L - R) / flat.width, 420 / flat.height), x0 = L + (W - L - R - flat.width * z) / 2;
  host.style.transform = `translate(${x0 - (flat.left - lead.left) * z}px,${T - (flat.top - lead.top) * z}px) scale(${z})`;
  const o = box.getBoundingClientRect(), local = (r) => ({ l: r.left - o.left - box.clientLeft, r: r.right - o.left - box.clientLeft, t: r.top - o.top - box.clientTop, b: r.bottom - o.top - box.clientTop });
  const B = local(root.getBoundingClientRect()), cs = getComputedStyle(root), edge = (s) => parseFloat(cs[`border${s}Width`]) * z || 0, report = { width: (B.r - B.l) / z, height: (B.b - B.t) / z, border: parseFloat(cs.borderTopWidth) || 0, text: parseFloat(cs.fontSize) };
  const px = parseFloat(cs.borderTopLeftRadius) || 0; report.corner = Math.min(cs.borderTopLeftRadius.includes('%') ? (px / 100) * report.height : px, report.height / 2, report.width / 2);
  const parts = spec.parts.map((p) => { const r = find(host, p.select); return r && r.width > 0 && { name: p.name, ...local(r), inner: p.inner && find(host, p.inner) }; }).filter(Boolean);
  for (const p of parts) { report[`${p.name} width`] = (p.r - p.l) / z; report[`${p.name} height`] = (p.b - p.t) / z; if (p.inner) { p.inner = local(p.inner); report[`${p.name} inner`] = (p.inner.r - p.inner.l) / z; } }
  const size = small ? 10.5 : 12, ch = size * 0.61, marks = [], faint = [], bands = [], words = [], strong = [];
  const line = (a, b, c, d) => `<path d="M${a} ${b}L${c} ${d}"/>`, word = (x, yy, t, to = 'middle', big) => (big ? strong : words).push(`<text x="${x}" y="${yy}" text-anchor="${to}">${esc(t)}</text>`), esc = (s) => s.replace(/[&<]/g, (c) => (c === '&' ? '&amp;' : '&lt;'));
  // The box as runs: border, space, part, space, border. A space is drawn as a band, since it is what padding and gaps make.
  const runs = (a, b, from, to, ba, bb) => { const list = [['', ba, a]]; let at = a + ba, prev = 'start'; for (const p of [...parts].sort((m, n) => m[from] - n[from])) { if (p[from] < at - 0.5 * z) continue; const gap = p[from] - at; if (gap > 0.05 * z) list.push(['space', gap, at, prev === 'start' ? 'start space' : `space after ${prev}`]); list.push([p.name, p[to] - p[from], p[from]]); at = p[to]; prev = p.name; } const end = b - bb - at; if (end > 0.05 * z) list.push(['space', end, at, 'end space']); list.push(['', bb, b - bb]); return list; };
  const across = (yy, list, big) => { for (const [t, len, x] of list) { if (len < 0.01) continue; marks.push(line(x, yy, x + len, yy), line(x, yy - 5, x, yy + 5), line(x + len, yy - 5, x + len, yy + 5)); const v = print(len / z), fit = [t ? `${t} ${v}` : v, v].find((s) => s.length * ch < len + 2); if (fit) word(x + len / 2, yy + 18, fit, 'middle', big); } };
  const down = (xx, list, side, big) => { for (const [t, len, yy] of list) { if (len < 0.01) continue; marks.push(line(xx, yy, xx, yy + len), line(xx - 5, yy, xx + 5, yy), line(xx - 5, yy + len, xx + 5, yy + len)); if (len > size || big) word(xx + side * 9, yy + len / 2 + size * 0.35, small ? print(len / z) : `${t} ${print(len / z)}`.trim(), side < 0 ? 'end' : 'start', big); } };
  if (spec.axis !== 'y') { const list = runs(B.l, B.r, 'l', 'r', edge('Left'), edge('Right')); for (const [t, len, x, key] of list) if (t === 'space') { report[key] = len / z; bands.push([x, B.t + edge('Top'), len, B.b - B.t - edge('Top') - edge('Bottom')]); } across(B.b + 20, list); }
  if (y) { const list = runs(B.t, B.b, 't', 'b', edge('Top'), edge('Bottom')); for (const [t, len, yy, key] of list) if (t === 'space') { report[key.replace('start', 'top').replace('end', 'bottom').replace('space after', 'space under')] = len / z; if (!both) bands.push([B.l + edge('Left'), yy, B.r - B.l - edge('Left') - edge('Right'), len]); } down(B.l - (small ? 10 : 20), list, -1); }
  across(B.b + 58, [['width', B.r - B.l, B.l]], true); down(B.r + (small ? 10 : 22), [['height', B.b - B.t, B.t]], 1, true);
  for (const p of parts) if (p.inner) { marks.push(line(p.inner.l, 40, p.inner.r, 40), line(p.inner.l, 35, p.inner.l, 45), line(p.inner.r, 35, p.inner.r, 45)); word((p.inner.l + p.inner.r) / 2, 28, print((p.inner.r - p.inner.l) / z)); }
  for (const x of [B.l, B.r]) faint.push(line(x, B.b + 4, x, B.b + 54));
  const rect = (l, t, w, h) => `<rect x="${l}" y="${t}" width="${w}" height="${h}"/>`, dash = parts.flatMap((p) => [p, p.inner].filter(Boolean)).map((p) => rect(p.l, p.t, p.r - p.l, p.b - p.t));
  box.style.height = `${B.b + 90}px`;
  box.insertAdjacentHTML('beforeend', `<svg aria-hidden="true" font-size="${size}"><g fill="var(--docs-accent)" fill-opacity=".22">${bands.map((b) => rect(...b)).join('')}</g><g stroke="var(--docs-line)">${faint.join('')}</g><g stroke="var(--docs-accent)" fill="none">${marks.join('')}<g stroke-dasharray="3 3">${dash.join('')}</g></g><g fill="var(--docs-quiet)">${words.join('')}</g><g fill="var(--docs-fg)" font-weight="600">${strong.join('')}</g></svg>`);
  for (const k in report) report[k] = tidy(report[k]);
  box.setAttribute('aria-label', `Dimensioned drawing, ${context.label}: ${Object.entries(report).map(([k, v]) => `${k} ${v}`).join(', ')} px`); box.dataset.measured = JSON.stringify(report);
  return report;
}
