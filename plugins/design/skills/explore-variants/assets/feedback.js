// Feedback capture for an exploration page. Vanilla, no dependencies.
// Finds every `section[data-variant]`, adds a verdict, "works" and "does not work" choices to each and a Notes field
// directly after its `.stage` (inside the form when it has none), adds an overall block after the last section of
// `[data-explore]`, and copies one JSON object the reader pastes back in chat.
// Reads from `[data-explore]`: data-question, data-round, data-aspects (comma list; a section or a wrapper around a
// moment's sections may carry its own, and the nearest wins). Controls marked `data-fb-control`
// (a width slider, a time scrubber) are recorded with their current values, so the feedback says what was on screen.
// Compare: each section may carry data-moment (the one decision it answers) and, when kept from an earlier
// round, its own data-round. A corner button, the key C and a "Compare all" button in each variant open a modal dialog
// that holds every variant of one moment side by side, live: the variant's `.stage` is moved into its card and put back
// on close, with a placeholder of the same height left in the page. While a copied control drives the page's own, every
// stage goes back into its section, so a handler that redraws through the section finds it. In its card a stage stands
// in a wrapper that carries the variant's data-variant and the tokens and type its section inherits, so CSS scoped to
// `[data-variant="x"]` still applies (issue #410). Each card has a Notes field written through the page's. Compare is a
// view; the JSON gains nothing.
// Rounds: when the page holds anything marked with a data-round lower than the container's (a variant kept from an
// earlier round, or that round's table or reading), a control above the first variant shows the current round only,
// or all rounds. The page opens on the current round. Hidden variants stay in the JSON with the verdicts they hold.
// Drafts (issue #307): one per exploration and round. The exploration is the container's data-exploration, else the
// page's path, title and question together, so two pages with one title on one origin never share a draft. Each
// variant's revision is its data-revision, else its part of the stamp inline.mjs writes, else a hash of the live DOM; a saved answer whose
// revision differs, or one from a draft saved before this rule (keyed by title and round only), is held, never applied:
// the variant shows it with "Apply it here" and "Discard it", and applying gives its verdict by the same rule as a click
// (issue #418). The JSON carries explorationId and each variant's revision.
// The copy and two-press Clear helpers come from the shared page kit (plugins/design/shared/page-kit/feedback.js),
// generated into the block at the top of the function by its sync script.
// The leading semicolon ends a page script's last statement, so the module is never read as a call on it.
;(function () {
  // page-kit:begin feedback.js: generated from plugins/design/shared/page-kit/feedback.js by plugins/design/shared/page-kit/sync.mjs. Do not edit here: edit the home and run the script.
  // Shared feedback helpers, declared inside the page module's function so they stay private to it.
  // kitCopy(out, details, status): copies the preview textarea's JSON; where the clipboard is refused, it opens the
  // preview, selects the JSON for copying by hand and says so in the status line.
  function kitCopy(out, details, status) {
    const done = () => { status.textContent = 'Copied. Paste it in the chat.'; };
    const fallback = () => { details.open = true; out.focus(); out.select(); status.textContent = 'Copy was refused here. The JSON is selected: copy it by hand.'; };
    try { navigator.clipboard.writeText(out.value).then(done, fallback); } catch (e) { fallback(); }
  }
  // kitClear(button, wipe): Clear in two presses. The first asks "Clear everything?" for 3 s; the second runs wipe().
  function kitClear(button, wipe) {
    let armed = false;
    button.addEventListener('click', () => {
      if (!armed) { armed = true; button.textContent = 'Clear everything?'; setTimeout(() => { armed = false; button.textContent = 'Clear'; }, 3000); return; }
      armed = false; button.textContent = 'Clear'; wipe();
    });
  }
  // page-kit:end feedback.js
  const root = document.querySelector('[data-explore]');
  if (!root) return;
  const sections = [...root.querySelectorAll('section[data-variant]')];
  if (!sections.length) return;
  const hash = (t) => { let h = 0x811c9dc5; for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 0x01000193); } return (h >>> 0).toString(36); };
  const ROUND = root.dataset.round || '1';
  const ID = root.dataset.exploration || 'page-' + hash([location.pathname, document.title, root.dataset.question || ''].join('\n'));
  const OLD_KEY = 'explore-variants:' + document.title + ':' + ROUND; // before #307: shared by every page with this title
  const KEY = 'explore-variants:' + ID + ':' + ROUND;
  const DEFAULT_VERDICTS = [['pursue', 'Pursue'], ['parts', 'Keep parts'], ['drop', 'Drop']];
  const NEXT = [['refine', 'Refine the picks'], ['combine', 'Combine the picks'], ['more', 'Explore further'], ['build', 'Build it']];
  const DEFAULT_ASPECTS = 'Clear,Fits the need,Worth its cost'; // a fallback only: a page names its own
  // the nearest data-aspects wins: the variant's own, a wrapper around one moment's variants, then the container's
  const aspectsOf = (s) => {
    const host = s.closest('[data-aspects]');
    return ((host && root.contains(host) ? host : root).dataset.aspects || DEFAULT_ASPECTS).split(',').map((a) => a.trim()).filter(Boolean);
  };
  const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  // data-verdicts on the container names the page's own verdicts: a comma list of labels, or key:Label pairs
  // ("keep:Keep,revert:Go back"). The first is the positive one. Fewer than two leaves the default three.
  const OWN_VERDICTS = (root.dataset.verdicts || '').split(',').map((x) => x.trim()).filter(Boolean)
    .map((x) => { const i = x.indexOf(':'); return i < 0 ? [slug(x), x] : [slug(x.slice(0, i)), x.slice(i + 1).trim()]; });
  const VERDICTS = OWN_VERDICTS.length >= 2 ? OWN_VERDICTS : DEFAULT_VERDICTS;
  const nameOf = (s) => s.dataset.name || (s.querySelector('h2') || {}).textContent || s.dataset.variant;
  const stamp = document.currentScript?.textContent.match(/\/\*@board-source:([\w.: -]+)\*\//)?.[1];
  // the shared fingerprint, then one per variant; a variant the inliner did not find changes with any of them
  const [shared, ...marks] = (stamp || '').split(' '), own = new Map(marks.map((m) => m.split(':')));
  const stamped = (id) => shared && shared + '-' + (own.has(id) ? own.get(id) + '-' : marks.length ? marks.join('+') + '-' : '') + id;
  const destinations = (root.dataset.destinations || '').split(',').map(x => x.trim()).filter(Boolean);
  // Explicit revisions are author-owned. Direct asset users retain the original fallback.
  const revOf = Object.fromEntries(sections.map((s) => [s.dataset.variant, s.dataset.revision || stamped(s.dataset.variant) || hash(nameOf(s).trim() + '\n' + s.outerHTML.replace(/\s+/g, ' '))]));
  let state = { variants: {}, overall: {} };
  let roundsNote = ''; // set by the rounds control: how many variants are hidden
  let legacy = null;
  // the pre-#307 draft is read only while this exploration has none of its own (Clear leaves an empty one)
  try { const raw = localStorage.getItem(KEY); state = JSON.parse(raw) || state; if (raw === null) legacy = KEY !== OLD_KEY && JSON.parse(localStorage.getItem(OLD_KEY)); } catch (e) { /* no storage: start empty */ }
  state.held = state.held || {}; state.variants = state.variants || {}; state.exploration = ID; state.round = Number(ROUND);
  const filled = (e) => !!e && !!(e.verdict || (e.works || []).length || (e.doesnt || []).length || e.note || e.placements?.length);
  // a saved answer for another revision of the variant, with a place, an aspect or a verdict the page no longer offers, or from a draft keyed by
  // title alone, is held, not applied
  const offers = Object.fromEntries(sections.map((s) => [s.dataset.variant, aspectsOf(s)]));
  const unoffered = (id, list) => (list || []).filter((a) => !offers[id].includes(a));
  const judged = (e) => (VERDICTS.some(([k]) => k === e.verdict) ? e.verdict : null);
  const gone = (e, id) => [...(e.verdict && !judged(e) ? ['verdict ' + e.verdict] : []), ...(e.placements || []).filter((x) => !destinations.includes(x.destination)).map((x) => `${x.destination} ${x.order ?? ''}: ${x.part}`),
    ...unoffered(id, e.works).map((a) => 'works: ' + a), ...unoffered(id, e.doesnt).map((a) => 'does not: ' + a)];
  const said = (e) => [e.verdict && 'verdict ' + ((VERDICTS.find(([k]) => k === e.verdict) || [])[1] || e.verdict),
    (e.works || []).length && 'works: ' + e.works.join(', '), (e.doesnt || []).length && 'does not: ' + e.doesnt.join(', '),
    e.placements?.map((x) => `${x.destination} ${x.order}: ${x.part}`).join(', '), e.note && 'note:\n' + e.note].filter(Boolean).join('; ');
  // Keep the note separate from the sentence. Its punctuation and line breaks belong to the reader.
  function showAnswer(line, intro, answer) {
    line.textContent = intro + said({ ...answer, note: '' });
    if (answer.note) {
      const note = document.createElement('span');
      note.className = 'fb-held-note';
      note.textContent = answer.note;
      line.appendChild(note);
    }
  }
  // Draft labels survive a removal but are never part of the copied payload.
  state.names = { ...state.names, ...Object.fromEntries(sections.map(s => [s.dataset.variant, nameOf(s).trim()])) };
  // an answer already held is not lost to a newer one: it goes with it, as a note
  const keep = (id, e) => { state.held[id] = state.held[id] ? Object.assign({}, e, { note: [e.note, 'Earlier answer: ' + said(state.held[id])].filter(Boolean).join('\n') }) : e; };
  let changed = false;
  // an answered variant that left the page: its answer waits in held, in case the variant comes back
  for (const id of Object.keys(state.variants)) if (!(id in revOf)) {
    if (filled(state.variants[id])) { changed = true; keep(id, state.variants[id]); }
    delete state.variants[id];
  }
  for (const id of Object.keys(revOf)) {
    const e = state.variants[id];
    if (e && (e.revision !== revOf[id] || gone(e, id).length)) {
      changed = true;
      if (filled(e)) keep(id, e);
      delete state.variants[id];
    }
    const old = legacy && legacy.variants && legacy.variants[id];
    if (filled(old) && !state.held[id]) state.held[id] = Object.assign({}, old, { revision: null });
  }
  // What to do next was chosen for the page as it was, so a changed or removed variant clears it; the overall note stays.
  if (changed && state.overall?.next) { state.heldNext = state.overall.next; state.overall.next = null; }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* draft not kept */ } refresh(); };
  const paint = {}; // variant id -> redraw its form from the draft
  const noteOut = {}; // variant id -> its Compare card's Notes field, once Compare has built it
  const cardVerdict = {}; // variant id -> shows a verdict on its Compare card, once Compare has built it

  const pill = (type, name, value, label, checked) =>
    `<label class="fb-pill"><input type="${type}" name="${name}" value="${value}" id="${name}-${slug(value)}"${checked ? ' checked' : ''}><span>${label}</span></label>`;

  // data-pick="one" on the container, a wrapper or a variant (the nearest wins): in that moment the first verdict
  // goes to one variant only. Giving it to one moves every other variant of the moment that is not judged, or that
  // held it, to the last verdict; a middle verdict is left alone.
  const pickOne = (s) => { const h = s.closest('[data-pick]'); return !!h && root.contains(h) && h.dataset.pick === 'one'; };
  const FIRST = VERDICTS[0][0], LAST = VERDICTS[VERDICTS.length - 1][0];
  // Every route that gives a verdict (the page's form, a Compare card through it, Apply on a held answer) ends here.
  const judge = (s, to) => {
    const id = s.dataset.variant, won = to === FIRST && pickOne(s);
    state.variants[id].verdict = to;
    for (const other of sections) {
      const oid = other.dataset.variant, ov = state.variants[oid];
      if (won && other !== s && ov && (other.dataset.moment || '') === (s.dataset.moment || '') && pickOne(other) && (!ov.verdict || ov.verdict === FIRST)) { ov.verdict = LAST; paint[oid](); }
    }
    paint[id]();
  };

  for (const s of sections) {
    const id = s.dataset.variant, v = (state.variants[id] = state.variants[id] || { verdict: null, works: [], doesnt: [], note: '' });
    v.revision = revOf[id];
    const ASPECTS = aspectsOf(s);
    const f = document.createElement('form');
    f.className = 'fb'; f.setAttribute('aria-label', 'Feedback on ' + nameOf(s));
    f.innerHTML =
      `<div class="fb-row"><span class="fb-l">Verdict</span><div class="fb-set">${VERDICTS.map(([k, l]) => pill('radio', `fb-${id}-verdict`, k, l, v.verdict === k)).join('')}</div></div>` +
      `<div class="fb-row"><span class="fb-l">Works</span><div class="fb-set">${ASPECTS.map((a) => pill('checkbox', `fb-${id}-works`, a, a, v.works.includes(a))).join('')}</div></div>` +
      `<div class="fb-row"><span class="fb-l">Does not</span><div class="fb-set">${ASPECTS.map((a) => pill('checkbox', `fb-${id}-doesnt`, a, a, v.doesnt.includes(a))).join('')}</div></div>`;
    f.addEventListener('submit', (e) => e.preventDefault());
    f.addEventListener('input', (e) => {
      if (e.target.name === `fb-${id}-verdict`) judge(s, (f.querySelector(`[name="fb-${id}-verdict"]:checked`) || {}).value || null);
      v.works = [...f.querySelectorAll(`[name="fb-${id}-works"]:checked`)].map((i) => i.value);
      v.doesnt = [...f.querySelectorAll(`[name="fb-${id}-doesnt"]:checked`)].map((i) => i.value);
      save();
    });
    const routes = destinations.map(destination => {
      const row = document.createElement('div');
      row.className = 'fb-placement';
      const title = document.createElement('span');
      title.textContent = destination;
      const order = document.createElement('input'), part = document.createElement('input');
      order.type = 'number'; order.min = '1'; order.placeholder = 'Order';
      part.placeholder = 'Part to keep and required behavior';
      order.setAttribute('aria-label', destination + ' order');
      part.setAttribute('aria-label', destination + ' part and behavior');
      row.append(title, order, part);
      f.appendChild(row);
      const render = () => {
        const pick = v.placements?.find(x => x.destination === destination);
        order.value = pick?.order ?? '';
        part.value = pick?.part ?? '';
      };
      render();
      row.addEventListener('input', () => {
        v.placements = (v.placements || []).filter(x => x.destination !== destination);
        if (order.value || part.value) v.placements.push({ destination, order: Number.isFinite(order.valueAsNumber) ? order.valueAsNumber : null, part: part.value });
        if (!v.placements.length) delete v.placements;
      });
      return render;
    });
    s.appendChild(f);
    // Notes: under the specimen, so the reader writes while looking at it. One draft: the variant's `note`.
    const nb = document.createElement('div');
    nb.className = 'fb-notes';
    nb.innerHTML = `<label class="fb-l" for="fb-${id}-note">Notes</label><textarea id="fb-${id}-note" rows="2" placeholder="What to change, keep or try">${(v.note || '').replace(/</g, '&lt;')}</textarea>`;
    const ta = nb.querySelector('textarea'), stage = s.querySelector('.stage');
    if (stage) stage.after(nb); else f.appendChild(nb);
    ta.addEventListener('input', () => {
      v.note = ta.value;
      const k = noteOut[id]; if (k && k.value !== ta.value) k.value = ta.value;
      save();
    });
    paint[id] = () => {
      routes.forEach(render => render());
      f.querySelectorAll('input[name]').forEach((i) => { i.checked = i.name.endsWith('-verdict') ? i.value === v.verdict : (i.name.endsWith('-works') ? v.works : v.doesnt).includes(i.value); });
      ta.value = v.note || '';
      if (cardVerdict[id]) cardVerdict[id](v.verdict);
    };
    if (state.held[id]) hold(id, f, s);
  }

  // A held answer: shown in its variant's form with what it said, applied only when the reader asks.
  function hold(id, f, s) {
    const e = state.held[id], n = document.createElement('div');
    n.className = 'fb-held'; n.setAttribute('role', 'status');
    n.innerHTML = `<p></p><div class="fb-held-actions"><button type="button" class="fb-held-apply">Apply it here</button><button type="button" class="fb-held-discard">Discard it</button></div>`;
    showAnswer(n.querySelector('p'), e.revision === null
      ? 'A draft saved before drafts were kept per exploration holds an answer for this variant id; it may be another page’s, so it was not applied: '
      : gone(e, id).length ? 'This page no longer offers something you chose, so your answer was not applied: '
      : e.revision === revOf[id] ? 'This variant changed or left the page, and is now back as it was when you answered. Your answer was not applied: '
      : 'This variant changed since your answer was saved, so it was not applied: ', e);
    const done = () => { delete state.held[id]; n.remove(); save(); };
    n.querySelector('.fb-held-apply').addEventListener('click', () => {
      const v = state.variants[id];
      v.works = (e.works || []).filter((a) => offers[id].includes(a)); v.doesnt = (e.doesnt || []).filter((a) => offers[id].includes(a)); v.note = e.note || '';
      // An old destination, aspect or verdict may have disappeared. Never remap it by position; what was said goes to the note.
      v.note = [v.note, ...gone(e, id)].filter(Boolean).join('\n');
      if (e.placements) {
        const valid = e.placements.filter(x => destinations.includes(x.destination));
        if (valid.length) v.placements = valid;
      }
      judge(s, judged(e)); // Apply
      done();
    });
    n.querySelector('.fb-held-discard').addEventListener('click', done);
    f.prepend(n);
  }

  // As built: an element marked data-fb-built inside a variant (a specimen drawn by the system's own classes) is
  // measured after load with and without every stylesheet except the system's bundle (a <style> or <link> marked
  // data-fb-system), in one task, then the sheets are restored. A child whose size changes means the page's own CSS
  // reaches into the specimen: the element gets data-fb-built-check="changed" and its variant a note naming the first
  // such child. With no marked bundle it is "unchecked" with a note, never a pass; otherwise "ok". The marked element
  // keeps its own box, layout and font while measured, so only rules that reach inside it count. Limit: a child sized
  // by an inherited value the page sets above the marked element still reads as changed. A hidden one is not checked.
  const built = sections.flatMap((s) => [...s.querySelectorAll('[data-fb-built]')].map((el) => [s, el]));
  if (built.length) {
    const PIN = ['display', 'box-sizing', 'width', 'padding-top', 'padding-right', 'padding-bottom', 'padding-left',
      'border-top-width', 'border-right-width', 'border-bottom-width', 'border-left-width', 'border-top-style', 'border-right-style',
      'border-bottom-style', 'border-left-style', 'font-family', 'font-size', 'font-weight', 'font-style', 'line-height',
      'letter-spacing', 'flex-direction', 'flex-wrap', 'align-items', 'justify-content', 'row-gap', 'column-gap', 'grid-template-columns'];
    const size = (e) => { const r = e.getBoundingClientRect(); return [Math.round(r.width * 10) / 10, Math.round(r.height * 10) / 10]; };
    const label = (e) => e.tagName.toLowerCase() + [...e.classList].map((c) => '.' + c).join('');
    const tell = (s, text) => {
      const n = document.createElement('p');
      n.className = 'fb-built-check'; n.setAttribute('role', 'status'); n.textContent = text;
      s.insertBefore(n, s.querySelector(':scope > form.fb'));
    };
    const checkBuilt = () => {
      const sheets = [...document.styleSheets];
      const sys = sheets.filter((sh) => sh.ownerNode && sh.ownerNode.hasAttribute && sh.ownerNode.hasAttribute('data-fb-system'));
      const off = sheets.filter((sh) => !sys.includes(sh) && !sh.disabled);
      for (const [s, el] of built) {
        if (!el.getClientRects().length) continue;
        if (!sys.length) {
          el.dataset.fbBuiltCheck = 'unchecked';
          tell(s, 'Check: no stylesheet is marked data-fb-system, so this as-built specimen was not checked against the page’s own CSS.');
          continue;
        }
        const kids = [...el.querySelectorAll('*')], keep = el.getAttribute('style'), cs = getComputedStyle(el);
        const pinned = PIN.map((p) => `${p}:${cs.getPropertyValue(p)}`).join(';');
        const quiet = document.createElement('style'); quiet.textContent = '* { transition: none !important; }';
        document.head.appendChild(quiet);
        el.setAttribute('style', (keep ? keep + ';' : '') + pinned);
        let before = [], after = [];
        try {
          before = kids.map(size);
          off.forEach((sh) => { sh.disabled = true; });
          after = kids.map(size);
        } finally {
          off.forEach((sh) => { sh.disabled = false; });
          if (keep === null) el.removeAttribute('style'); else el.setAttribute('style', keep);
          quiet.remove();
        }
        const moved = kids.map((k, i) => [k, before[i], after[i]]).filter(([, b, a]) => Math.abs(b[0] - a[0]) > 0.5 || Math.abs(b[1] - a[1]) > 0.5);
        el.dataset.fbBuiltCheck = moved.length ? 'changed' : 'ok';
        el.dataset.fbBuiltMeasured = String(kids.length);
        if (moved.length) {
          const [k, b, a] = moved[0];
          tell(s, `Check: the page’s own CSS changes the size of ${moved.length} of ${kids.length} elements in this as-built specimen (first: ${label(k)} is ${b[0]}×${b[1]}, ${a[0]}×${a[1]} from the system alone). Scope that helper to its variant or remove it.`);
        }
      }
    };
    const runBuilt = () => (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(() => requestAnimationFrame(checkBuilt));
    if (document.readyState === 'complete') runBuilt(); else window.addEventListener('load', runBuilt, { once: true });
  }

  const o = state.overall = Object.assign({ next: null, note: '' }, state.overall);
  const box = document.createElement('section');
  box.className = 'fb-overall'; box.id = 'feedback';
  box.innerHTML =
    `<h2>Send feedback</h2>` +
    `<p class="fb-sum" aria-live="polite"></p>` +
    `<form class="fb" aria-label="Overall feedback">` +
    `<div class="fb-row"><span class="fb-l">Next</span><div class="fb-set">${NEXT.map(([k, l]) => pill('radio', 'fb-next', k, l, o.next === k)).join('')}</div></div>` +
    `<div class="fb-row"><label class="fb-l" for="fb-overall-note">Overall</label><textarea id="fb-overall-note" rows="3" placeholder="How the picks should combine, what is missing, questions">${(o.note || '').replace(/</g, '&lt;')}</textarea></div>` +
    `</form>` +
    `<div class="fb-actions"><button type="button" class="fb-copy">Copy feedback JSON</button><button type="button" class="fb-clear">Clear</button><span class="fb-status" role="status"></span></div>` +
    `<details class="fb-json"><summary>Preview the JSON</summary><textarea readonly rows="10" aria-label="Feedback JSON"></textarea></details>`;
  // At the container's end, never inside the last variant's wrapper: from round 2 that wrapper can be an earlier
  // round's moment, hidden while the page shows the current round, and the form would hide with it.
  root.appendChild(box);
  const of = box.querySelector('form'), out = box.querySelector('.fb-json textarea'), status = box.querySelector('.fb-status'), sum = box.querySelector('.fb-sum');
  of.addEventListener('submit', (e) => e.preventDefault());
  for (const [id, answer] of Object.entries(state.held)) {
    if (id in revOf) continue;
    const line = document.createElement('p');
    line.className = 'fb-held fb-removed';
    const label = state.names[id] || id;
    showAnswer(line, `${label} left this page. Earlier answer: `, answer);
    of.prepend(line);
  }
  if (state.heldNext) {
    const n = document.createElement('p');
    n.className = 'fb-held fb-held-next'; n.setAttribute('role', 'status');
    n.textContent = `A variant changed or left the page since you chose what to do next (${(NEXT.find(([k]) => k === state.heldNext) || [])[1] || state.heldNext}), so choose again.`;
    of.prepend(n);
  }
  of.addEventListener('input', () => { if (of.querySelector('[name="fb-next"]:checked')) { delete state.heldNext; of.querySelector('.fb-held-next')?.remove(); } o.next = (of.querySelector('[name="fb-next"]:checked') || {}).value || null; o.note = of.querySelector('textarea').value; save(); });

  function payload() {
    const controls = {};
    document.querySelectorAll('[data-fb-control]').forEach((c) => { controls[c.dataset.fbControl || c.id] = c.type === 'checkbox' ? c.checked : c.value; });
    document.querySelectorAll('[data-fb-control-group] [aria-pressed="true"]').forEach((b) => { controls[b.closest('[data-fb-control-group]').dataset.fbControlGroup] = b.textContent.trim(); });
    return {
      skill: 'explore-variants', schema: 1,
      exploration: document.title, explorationId: ID, question: root.dataset.question || null, round: Number(root.dataset.round || 1),
      controls,
      ...(VERDICTS === OWN_VERDICTS ? { verdicts: VERDICTS.map(([k]) => k) } : {}), // only when the page named its own
      // offered: the aspects this variant showed, so a reader can tell one not ticked from one never asked
      variants: sections.map((s) => Object.assign({ id: s.dataset.variant, name: nameOf(s).trim(), offered: aspectsOf(s) }, state.variants[s.dataset.variant])),
      overall: { next: o.next, note: o.note },
      capturedAt: new Date().toISOString(),
    };
  }
  const handoff = document.createElement('div');
  handoff.className = 'fb-handoff';
  if (destinations.length) sum.after(handoff);
  function summarize(variants) {
    handoff.replaceChildren();
    for (const name of destinations) {
      const picks = variants.flatMap(v => (v.placements || [])
        .filter(x => x.destination === name)
        .map(x => ({ ...x, id: v.id, tentative: !v.verdict })));
      if (!picks.length) continue;
      const row = document.createElement('p');
      row.textContent = name + ' — ' + picks.sort((a,b) => a.order-b.order)
        .map(x => `${x.id}${x.tentative ? ' (tentative)' : ''} · ${x.part}`).join(' → ');
      handoff.appendChild(row);
    }
    if (handoff.childElementCount && o.note) {
      const questions = document.createElement('p');
      questions.textContent = o.note;
      handoff.appendChild(questions);
    }
  }
  function placementError(variants) {
    const orders = new Map(destinations.map(name => [name, []]));
    if (orders.size !== destinations.length) return 'Use distinct destination names.';
    for (const v of variants) {
      const used = new Set();
      for (const pick of v.placements || []) {
        const { destination, order, part } = pick;
        if (!orders.has(destination) || used.has(destination)) return `Check the destination for ${v.name}.`;
        used.add(destination);
        if (v.verdict === VERDICTS[VERDICTS.length - 1][0]) return `Remove the placement for ${v.name} or change its verdict.`;
        if (!Number.isInteger(order) || order < 1 || !part?.trim()) return `Give ${v.name} an order and a part to keep for ${destination}.`;
        orders.get(destination).push(order);
      }
    }
    for (const [name, list] of orders) {
      const gap = list.sort((a,b) => a-b).findIndex((n,i) => n !== i+1);
      if (gap === -1) continue;
      const held = sections.find(s => state.held[s.dataset.variant]?.placements?.some(
        x => x.destination === name && x.order === gap + 1 && !list.includes(x.order)));
      if (!held) return `Number ${name} from 1 without gaps or ties.`;
      const jump = document.createElement('button');
      jump.type = 'button';
      jump.textContent = `Review ${nameOf(held).trim()} for ${name} place ${gap + 1}`;
      jump.addEventListener('click', () => {
        if (held.closest('[data-fb-older]')) root.querySelector('#fb-rounds-all')?.click();
        held.querySelector('.fb-held-apply').focus();
      });
      const message = document.createDocumentFragment();
      message.append('Copy waits for a held answer. ', jump);
      return message;
    }
    return '';
  }
  function refresh() {
    const p = payload(), error = placementError(p.variants);
    box.querySelector('.fb-copy').disabled = !!error;
    out.value = error ? '' : JSON.stringify(p, null, 2);
    if (destinations.length) summarize(error ? [] : p.variants);
    if (error) { sum.replaceChildren(error); return; }
    const by = (k) => p.variants.filter((v) => v.verdict === k).map((v) => v.name);
    const judged = p.variants.filter((v) => v.verdict).length;
    sum.textContent = judged
      ? `${judged} of ${p.variants.length} judged. ${VERDICTS.map(([k, l]) => `${l}: ${by(k).join(', ') || 'none'}`).join('. ')}.`
      : `Give each variant a verdict above, then copy the JSON and paste it in the chat.`;
    sum.textContent += roundsNote;
  }
  box.querySelector('.fb-copy').addEventListener('click', () => { refresh(); if (out.value) kitCopy(out, box.querySelector('.fb-json'), status); });
  kitClear(box.querySelector('.fb-clear'), () => {
    try { localStorage.setItem(KEY, '{}'); } catch (err) { /* nothing stored */ }
    root.querySelectorAll('.fb input').forEach((i) => { i.checked = false; }); document.querySelectorAll('.fb textarea, .fb-notes textarea').forEach((t) => { t.value = ''; });
    // in place: each form's handlers hold their variant's object. Held answers go too; a pre-#307 draft is left alone.
    for (const k of Object.keys(state.variants)) Object.assign(state.variants[k], { verdict: null, works: [], doesnt: [], note: '' });
    for (const [id, entry] of Object.entries(state.variants)) {
      delete entry.placements;
      paint[id]?.();
    }
    state.held = {}; delete state.heldNext; root.querySelectorAll('.fb-held').forEach((x) => x.remove());
    o.next = null; o.note = ''; status.textContent = 'Cleared.'; refresh();
  });
  document.addEventListener('input', (e) => { if (e.target.matches && e.target.matches('[data-fb-control]')) refresh(); });
  document.addEventListener('click', (e) => { if (e.target.closest && e.target.closest('[data-fb-control-group]')) setTimeout(refresh, 0); });
  refresh();

  // ---- Rounds ----
  const curRound = Number(root.dataset.round || 1);
  const older = [...root.querySelectorAll('[data-round]')].filter((el) => Number(el.dataset.round) < curRound);
  if (older.length) {
    const RKEY = KEY + ':rounds';
    let all = false;
    try { all = localStorage.getItem(RKEY) === 'all'; } catch (e) { /* no storage: open on the current round */ }
    for (const el of older) el.setAttribute('data-fb-older', '');
    const hiddenVariants = older.filter((el) => el.matches('section[data-variant]')).length;
    const bar = document.createElement('div');
    bar.className = 'fb-rounds'; bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', 'Rounds shown');
    bar.innerHTML = `<span class="fb-l">Showing</span><div class="fb-set">${pill('radio', 'fb-rounds', 'current', `Round ${curRound}`, !all)}${pill('radio', 'fb-rounds', 'all', 'All rounds', all)}</div><span class="fb-rounds-n" aria-live="polite"></span>`;
    let top = sections.find((s) => !older.includes(s)) || sections[0];
    while (top.parentNode !== root && root.contains(top.parentNode)) top = top.parentNode;
    top.parentNode.insertBefore(bar, top);
    const show = () => {
      root.classList.toggle('fb-this-round', !all);
      const n = hiddenVariants === 1 ? '1 variant' : `${hiddenVariants} variants`;
      bar.querySelector('.fb-rounds-n').textContent = all ? '' : `${n} from earlier rounds hidden.`;
      roundsNote = all || !hiddenVariants ? '' : ` ${n} from earlier rounds ${hiddenVariants === 1 ? 'is' : 'are'} hidden and ${hiddenVariants === 1 ? 'keeps its verdict' : 'keep their verdicts'}.`;
      refresh();
    };
    bar.addEventListener('change', (e) => {
      all = e.target.value === 'all';
      try { localStorage.setItem(RKEY, all ? 'all' : 'current'); } catch (err) { /* choice not kept */ }
      show();
    });
    show();
  }

  // ---- Compare ----
  if (sections.length < 2 || !window.HTMLDialogElement) return;
  const esc = (t) => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
  const momentOf = (s) => s.dataset.moment || '';
  const roundOf = (s) => s.dataset.round || root.dataset.round || '1';
  const momentName = (m) => (m ? m.replace(/[-_]+/g, ' ') : 'All variants');
  const moments = [...new Set(sections.map(momentOf))];
  const rounds = [...new Set(sections.map(roundOf))].sort((a, b) => a - b);
  const VIRTUAL = 24; // beyond this many cards, only those near the view hold their stage
  const KEYPREF = 'explore-variants:compare-key';
  const opt = (v, l) => `<option value="${esc(v)}">${esc(l)}</option>`;

  const dlg = document.createElement('dialog');
  dlg.className = 'fb-cmp'; dlg.setAttribute('aria-labelledby', 'fb-cmp-title');
  // The header is a grid: the tools wrap in the first column, Close holds the first row's trailing end. Close stays
  // last in the DOM, so showModal() does not focus it first.
  dlg.innerHTML =
    `<header class="fb-cmp-head"><div class="fb-cmp-tools"><h2 id="fb-cmp-title">Compare</h2>` +
    `<label${moments.length > 1 ? '' : ' hidden'}>Moment <select class="fb-cmp-moment">${moments.map((m) => opt(m, momentName(m))).join('')}</select></label>` +
    `<label${rounds.length > 1 ? '' : ' hidden'}>Round <select class="fb-cmp-round">${opt('', 'All')}${rounds.map((r) => opt(r, r)).join('')}</select></label>` +
    `<label>Verdict <select class="fb-cmp-verdict">${opt('', 'All')}${VERDICTS.map(([k, l]) => opt(k, l)).join('')}${opt('none', 'Not judged')}</select></label>` +
    `<button type="button" class="fb-cmp-fit" aria-pressed="false">Fit to width</button>` +
    `<span class="fb-cmp-controls"></span>` +
    `<label class="fb-cmp-key"><input type="checkbox"> Key C opens Compare</label></div>` +
    `<button type="button" class="fb-cmp-close" aria-label="Close"><svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false"><path d="M3.5 3.5l9 9M12.5 3.5l-9 9" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" fill="none"/></svg></button></header>` +
    `<p class="fb-cmp-count" role="status"></p>` +
    `<div class="fb-cmp-track" tabindex="0" role="group" aria-label="Variants side by side"></div>`;
  document.body.appendChild(dlg);
  const q = (c) => dlg.querySelector(c);
  const mSel = q('.fb-cmp-moment'), rSel = q('.fb-cmp-round'), vSel = q('.fb-cmp-verdict'), fitBtn = q('.fb-cmp-fit');
  const track = q('.fb-cmp-track'), count = q('.fb-cmp-count'), keyBox = q('.fb-cmp-key input'), mirror = q('.fb-cmp-controls');

  // One card per variant, built once. A verdict or a note written on a card is written through the variant's own field.
  const cards = sections.map((s) => {
    const id = s.dataset.variant, el = document.createElement('article');
    el.className = 'fb-cmp-card'; el.setAttribute('aria-label', nameOf(s).trim());
    el.innerHTML = `<header><b>${esc(nameOf(s).trim())}</b><span class="fb-cmp-meta"></span>` +
      `<div class="fb-set" role="group" aria-label="Verdict">${VERDICTS.map(([k, l]) => pill('radio', `cmp-${id}-verdict`, k, l, false)).join('')}</div></header><div class="fb-cmp-body"></div>` +
      `<div class="fb-notes"><label class="fb-l" for="cmp-${id}-note">Notes</label><textarea id="cmp-${id}-note" rows="2" placeholder="What to change, keep or try"></textarea></div>`;
    const k = noteOut[id] = el.querySelector('.fb-notes textarea'), page = document.getElementById(`fb-${id}-note`);
    k.addEventListener('input', () => { if (page) { page.value = k.value; page.dispatchEvent(new Event('input', { bubbles: true })); } });
    el.addEventListener('input', (e) => {
      if (!e.target.matches('[type=radio]')) return;
      const i = [...s.querySelectorAll('.fb [type=radio]')].find((r) => r.name === `fb-${id}-verdict` && r.value === e.target.value);
      if (i) { i.checked = true; i.dispatchEvent(new Event('input', { bubbles: true })); }
    });
    cardVerdict[id] = (to) => el.querySelectorAll('header [type=radio]').forEach((i) => { i.checked = i.value === to; });
    track.appendChild(el);
    return { s, id, el, body: el.querySelector('.fb-cmp-body'), meta: el.querySelector('.fb-cmp-meta'), stage: s.querySelector('.stage'), hold: null, scope: null };
  });
  // What a stage inherits in its section and would lose in the dialog. A section's tokens or type can change between two
  // mounts (a control's handler), so the wrapper is made anew at each and removed with the stage's return. It draws no
  // box of its own (display: contents): the variant's rules for its section's padding or ground stay with the section.
  const INHERIT = ['color', 'color-scheme', 'font-family', 'font-size', 'font-weight', 'font-style', 'font-stretch', 'font-variant',
    'font-feature-settings', 'font-variation-settings', 'font-kerning', 'letter-spacing', 'word-spacing', 'text-align', 'text-indent',
    'text-transform', 'text-wrap', 'white-space', 'overflow-wrap', 'word-break', 'hyphens', 'direction', 'tab-size'];
  // a computed line-height is in px even when it was set as a ratio, which a child of another size must inherit as one
  const leading = (el) => {
    const old = el.style.fontSize, a = getComputedStyle(el).lineHeight; el.style.fontSize = '1000px';
    const b = getComputedStyle(el).lineHeight; el.style.fontSize = old;
    return a === b ? a : String(parseFloat(b) / 1000);
  };
  const scopeFor = (c) => {
    const from = getComputedStyle(c.hold.parentNode), w = c.scope = document.createElement('div');
    c.scope.dataset.variant = c.id;
    w.style.display = 'contents'; c.body.appendChild(w);
    const now = getComputedStyle(w), names = [...new Set([...from, ...now].filter((p) => p.startsWith('--')))].concat(INHERIT);
    const diff = names.map((p) => [p, from.getPropertyValue(p), now.getPropertyValue(p)]).filter(([, a, b]) => a !== b);
    for (const [p, a] of diff) w.style.setProperty(p, a || 'initial');
    w.style.lineHeight = leading(c.hold);
    // text in the section's colour needs the ground it was read on
    if (diff.some(([p]) => p === 'color')) for (let e = c.hold.parentNode; e; e = e.parentElement) {
      const bg = getComputedStyle(e).backgroundColor;
      if (bg !== 'rgba(0, 0, 0, 0)') { c.body.style.backgroundColor = bg; break; }
    }
  };
  const mount = (c) => {
    if (c.hold) return;
    c.stage = c.s.querySelector('.stage') || c.stage; // follow a page that replaced its stage
    if (!c.stage) return;
    c.hold = document.createElement('div'); c.hold.className = 'fb-cmp-hold'; c.hold.setAttribute('aria-hidden', 'true');
    c.hold.style.height = c.stage.getBoundingClientRect().height + 'px';
    c.stage.replaceWith(c.hold); c.body.style.minWidth = c.body.style.minHeight = '';
    scopeFor(c); c.scope.appendChild(c.stage);
  };
  const unmount = (c) => {
    if (!c.hold) return;
    const r = c.body.getBoundingClientRect(); c.body.style.minWidth = r.width + 'px'; c.body.style.minHeight = r.height + 'px';
    c.body.style.zoom = ''; c.body.style.backgroundColor = ''; c.hold.replaceWith(c.stage); c.hold = null; c.scope.remove(); c.scope = null;
  };
  const fitOn = () => fitBtn.getAttribute('aria-pressed') === 'true';
  function fit() {
    const live = cards.filter((c) => !c.el.hidden && c.hold);
    for (const c of live) c.body.style.zoom = '';
    const w = live.length ? Math.max(200, (track.clientWidth - 32 - 16 * (live.length - 1)) / live.length) : 0;
    for (const c of live) {
      const z = fitOn() ? Math.min(1, w / c.el.offsetWidth) : 1;
      c.body.style.zoom = z < 1 ? z : '';
      c.meta.textContent = `Round ${roundOf(c.s)}` + (z < 1 ? ` · scaled to ${Math.round(z * 100)}%` : '');
    }
  }
  let io = null;
  function show() {
    const m = mSel.value, r = rSel.value, v = vSel.value;
    if (io) { io.disconnect(); io = null; }
    for (const c of cards) {
      const verdict = (state.variants[c.id] || {}).verdict || null;
      c.el.hidden = !(momentOf(c.s) === m && (!r || roundOf(c.s) === r) && (!v || (v === 'none' ? !verdict : verdict === v)));
      cardVerdict[c.id](verdict);
      noteOut[c.id].value = (state.variants[c.id] || {}).note || '';
      c.meta.textContent = `Round ${roundOf(c.s)}`;
      if (c.el.hidden) { unmount(c); c.body.style.minWidth = c.body.style.minHeight = ''; }
    }
    const live = cards.filter((c) => !c.el.hidden);
    if (live.length > VIRTUAL && window.IntersectionObserver) {
      io = new IntersectionObserver((es) => { for (const e of es) { const c = cards.find((x) => x.el === e.target); if (e.isIntersecting) mount(c); else unmount(c); } fit(); }, { root: track, rootMargin: '50%' });
      live.slice(0, VIRTUAL).forEach(mount); live.slice(VIRTUAL).forEach((c) => io.observe(c.el));
    } else live.forEach(mount);
    const all = cards.filter((c) => momentOf(c.s) === m).length;
    count.textContent = live.length ? `${live.length} of ${all} variants${moments.length > 1 ? ' of ' + momentName(m) : ''}, at ${fitOn() ? 'fitted' : 'natural'} size.` : 'No variant matches these filters.';
    fit();
  }

  // A copy of each shared control, bound to the page's own, so the stress applies in the dialog too. A page's handler
  // often redraws through the section (`sec.querySelector(...)`), so while a copy drives the page's control every
  // card-held stage goes back into its section; then the stages return to their cards and the copies re-read the page. A copied button re-reads once more after the page's click settles (setTimeout 0), for a page that sets aria-pressed late.
  const pulls = [];
  const syncs = []; // each copy shows or hides with its page control
  // One rule for every copy (issue #653): hidden when the page draws no box for the control, or hides it by visibility.
  // The walk is the control's place in the page: from a stage Compare holds in a card it goes on from the placeholder,
  // so the card, the dialog and the move itself never count against the control.
  const up = (e) => { const c = cards.find((x) => x.scope === e); return c ? c.hold.parentElement : e.parentElement; };
  const off = (el) => {
    if (getComputedStyle(el).visibility !== 'visible') return true;
    for (let e = el; e; e = up(e)) if (getComputedStyle(e).display === 'none') return true;
    return false;
  };
  const veil = (el, on) => { if (el.hidden !== on) el.hidden = on; }; // written on change only: the observer below sees writes
  const drive = (act) => {
    const held = cards.filter((c) => c.hold);
    for (const c of held) unmount(c);
    try { act(); } finally { for (const c of held) mount(c); pulls.forEach((p) => p()); fit(); }
  };
  document.querySelectorAll('[data-fb-control]').forEach((c) => {
    if (!/^(INPUT|SELECT)$/.test(c.tagName) || c.type === 'radio') return;
    const k = c.cloneNode(true), lab = c.id && document.querySelector(`label[for="${c.id}"]`), wrap = document.createElement('label');
    k.removeAttribute('id'); k.removeAttribute('data-fb-control');
    wrap.append((lab ? lab.textContent.trim() : c.dataset.fbControl || c.id) + ' ', k); mirror.appendChild(wrap);
    // The copy follows the attributes the page hides and shows with, so it never keeps the state it was cloned in.
    const sync = () => {
      for (const a of ['hidden', 'style', 'class']) {
        const v = c.getAttribute(a);
        if (v === null) k.removeAttribute(a); else if (k.getAttribute(a) !== v) k.setAttribute(a, v);
      }
      veil(wrap, off(c)); // the whole label, a dropdown's caret included
    };
    const pull = () => { if (c.type === 'checkbox') k.checked = c.checked; else k.value = c.value; sync(); };
    k.addEventListener('input', () => drive(() => {
      if (c.type === 'checkbox') c.checked = k.checked; else c.value = k.value;
      c.dispatchEvent(new Event('input', { bubbles: true })); c.dispatchEvent(new Event('change', { bubbles: true }));
    }));
    c.addEventListener('input', pull); pulls.push(pull); syncs.push(sync);
  });
  document.querySelectorAll('[data-fb-control-group]').forEach((g) => {
    const wrap = document.createElement('span'); wrap.className = 'fb-cmp-group'; wrap.setAttribute('role', 'group'); wrap.setAttribute('aria-label', g.dataset.fbControlGroup);
    const copies = [];
    g.querySelectorAll('button').forEach((b) => {
      const k = document.createElement('button'); k.type = 'button'; k.textContent = b.textContent.trim();
      k.addEventListener('click', () => { drive(() => b.click()); setTimeout(() => { pulls.forEach((p) => p()); fit(); }, 0); });
      pulls.push(() => k.setAttribute('aria-pressed', b.getAttribute('aria-pressed') || 'false')); wrap.appendChild(k); copies.push([b, k]);
    });
    mirror.appendChild(wrap);
    // a hidden button hides its copy; with no button left, the group's copy goes too, so it leaves no gap
    const sync = () => { for (const [b, k] of copies) veil(k, off(b)); veil(wrap, copies.every(([b]) => off(b))); };
    pulls.push(sync); syncs.push(sync);
  });
  // One observer for every copy, while Compare is open: a page may hide a control by any attribute on it or around it
  // (hidden, style, class, data-*). Opening Compare and every use of a copy read the page again.
  const watch = new MutationObserver(() => { if (dlg.open) syncs.forEach((f) => f()); });
  watch.observe(document.documentElement, { subtree: true, attributes: true });

  // Every dropdown in the header, the copied ones too, stays the native select with its label and listeners; a wrapper
  // gives it a decorative caret in a slot of its own, inside the label, so the two hide together. A list box has no caret.
  dlg.querySelectorAll('.fb-cmp-tools select').forEach((sel) => {
    if (sel.multiple || sel.size > 1) return;
    const box = document.createElement('span');
    box.className = 'fb-cmp-select'; if (sel.dir) box.dir = sel.dir;
    box.innerHTML = '<svg viewBox="0 0 18 18" aria-hidden="true" focusable="false"><path d="M5 7l4 4 4-4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>';
    sel.replaceWith(box); box.prepend(sel);
  });

  let opener = null;
  function openCompare(moment, id) {
    if (dlg.open) return;
    opener = document.activeElement;
    if (moment != null) mSel.value = moment;
    pulls.forEach((p) => p()); dlg.showModal(); show();
    const c = id && cards.find((x) => x.id === id);
    if (c && !c.el.hidden) c.el.scrollIntoView({ inline: 'start', block: 'nearest' });
  }
  // Escape is the dialog's own (a layer open inside a variant that takes Escape first must cancel the keydown).
  dlg.addEventListener('close', () => {
    if (io) { io.disconnect(); io = null; }
    for (const c of cards) { unmount(c); c.body.style.minWidth = c.body.style.minHeight = ''; }
    if (opener && opener.focus) opener.focus();
    refresh();
  });
  q('.fb-cmp-close').addEventListener('click', () => dlg.close());
  fitBtn.addEventListener('click', () => { fitBtn.setAttribute('aria-pressed', String(!fitOn())); show(); });
  for (const sel of [mSel, rSel, vSel]) sel.addEventListener('change', show);

  const fab = document.createElement('button');
  fab.type = 'button'; fab.className = 'fb-cmp-open'; fab.textContent = 'Compare';
  fab.addEventListener('click', () => openCompare());
  document.body.appendChild(fab);
  for (const s of sections) {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'fb-cmp-all'; b.textContent = 'Compare all';
    b.setAttribute('aria-label', `Compare all variants${momentOf(s) ? ' of ' + momentName(momentOf(s)) : ''}, from ${nameOf(s).trim()}`);
    b.addEventListener('click', () => openCompare(momentOf(s), s.dataset.variant));
    (s.querySelector('.opt-head') || s).appendChild(b);
  }
  // A one-key shortcut can be turned off (WCAG 2.1.4); the choice is kept in the reader's browser.
  let keyOn = true;
  try { keyOn = localStorage.getItem(KEYPREF) !== 'off'; } catch (e) { /* no storage: on */ }
  const tellKey = () => { keyBox.checked = keyOn; if (keyOn) fab.setAttribute('aria-keyshortcuts', 'C'); else fab.removeAttribute('aria-keyshortcuts'); fab.title = keyOn ? 'Compare variants side by side (C)' : 'Compare variants side by side'; };
  keyBox.addEventListener('change', () => { keyOn = keyBox.checked; try { localStorage.setItem(KEYPREF, keyOn ? 'on' : 'off'); } catch (e) { /* not kept */ } tellKey(); });
  tellKey();
  document.addEventListener('keydown', (e) => {
    if (!keyOn || dlg.open || e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || (e.key || '').toLowerCase() !== 'c') return;
    if (e.target.closest && e.target.closest('input, textarea, select, [contenteditable], [role="textbox"]')) return;
    e.preventDefault(); openCompare();
  });
})();
