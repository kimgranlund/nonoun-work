// Worksheet page. Vanilla, no dependencies.
// Reads the spec from script#fw-spec (scripts/build.mjs puts it there) and renders into [data-worksheet] one section
// per record and one fieldset per field. A fact field offers its candidates, "Write my own", "Don't know yet" and
// "Drop this field", never a seed; a copy field adds up to three seeds, each marked as a draft, or says why it has none.
// Edit on a candidate or seed copies it into the field's own text and keeps it as the origin. A field that names
// dictionaries completes what is typed from them and keeps each picked entity by id. The spec's rules and the field's
// constraints are checked live on the reader's text and on every candidate and seed. Answers go into the draft that
// feedback.js keeps; entries() turns them into the JSON's entries. Spec text is only ever set as textContent.
// The leading semicolon ends a page script's last statement, so the module is never read as a call on it.
;(function () {
  const root = document.querySelector('[data-worksheet]');
  const src = document.getElementById('fw-spec');
  if (!root || !src || !window.fwFeedback) return;
  const spec = JSON.parse(src.textContent);
  const DICTS = spec.dictionaries || {};
  const ENTITY = new Map(); // "dictionary/id" -> entity with its dictionary's name
  for (const [name, d] of Object.entries(DICTS)) for (const e of d.entries) ENTITY.set(name + '/' + e.id, Object.assign({ dictionary: name }, e));

  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const radio = (name, value, label, cls) => {
    const l = el('label', cls || 'fw-choice'), i = el('input'); i.type = 'radio'; i.name = name; i.value = value;
    l.append(i, el('span', null, label)); return l;
  };
  const reEsc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

  // Rules, compiled once. No g or y flag anywhere: a reused RegExp would carry lastIndex from one test to the next.
  const TESTS = new Map();
  for (const r of spec.rules || []) {
    if (r.kind === 'banned-words') {
      const res = r.words.map((w) => [w, new RegExp('(^|[^\\p{L}\\p{N}])' + reEsc(w) + '(?=$|[^\\p{L}\\p{N}])', 'iu')]);
      TESTS.set(r.id, (v) => { const hit = res.filter(([, re]) => re.test(v)).map(([w]) => w); return hit.length ? `${r.message} (${hit.join(', ')})` : null; });
    } else if (r.kind === 'banned-pattern') {
      const re = new RegExp(r.pattern, (r.flags || '').replace(/[gy]/g, ''));
      TESTS.set(r.id, (v) => (re.test(v) ? r.message : null));
    } else if (r.kind === 'length') {
      TESTS.set(r.id, (v) => { const n = [...v].length; return (r.min != null && n < r.min) || (r.max != null && n > r.max) ? `${r.message} (${n} characters)` : null; });
    }
  }
  const PATTERN = new Map(); // field -> its constraint pattern, matched against the whole value
  const checked = (f) => (f.rules && f.rules.length) || (f.constraints && Object.keys(f.constraints).length);
  function breaks(value, f) {
    const out = [];
    if (!value) return out;
    for (const id of f.rules || []) { const t = TESTS.get(id), m = t && t(value); if (m) out.push({ id, message: m }); }
    const c = f.constraints || {}, n = [...value].length;
    if (c.minLength != null && n < c.minLength) out.push({ id: 'constraint:minLength', message: `At least ${c.minLength} characters (${n} now)` });
    if (c.maxLength != null && n > c.maxLength) out.push({ id: 'constraint:maxLength', message: `At most ${c.maxLength} characters (${n} now)` });
    if (c.enum && !c.enum.includes(value)) out.push({ id: 'constraint:enum', message: `One of: ${c.enum.join(', ')}` });
    if (c.pattern) {
      if (!PATTERN.has(f)) PATTERN.set(f, new RegExp('^(?:' + c.pattern + ')$', 'u'));
      if (!PATTERN.get(f).test(value)) out.push({ id: 'constraint:pattern', message: `Not in the expected form (${c.pattern})` });
    }
    return out;
  }
  const showCheck = (node, list, empty) => {
    node.dataset.state = empty ? '' : list.length ? 'fail' : 'pass';
    node.dataset.breaks = list.map((b) => b.id).join(' ');
    node.textContent = empty ? '' : list.length ? 'Breaks: ' + list.map((b) => b.message).join('; ') : 'Passes the checks';
  };

  // A fact field never shows a seed, even if a spec built by other means carries one: the agent never drafts a fact.
  const optsOf = (f) => [
    ...(f.candidates || []).map((o) => Object.assign({ type: 'candidate' }, o)),
    ...(f.kind === 'copy' ? f.seeds || [] : []).map((o) => Object.assign({ type: 'seed' }, o)),
  ];
  const refsOf = (o) => (o.refs || []).map((r) => ({ dictionary: r.dictionary, id: r.id, text: (ENTITY.get(r.dictionary + '/' + r.id) || {}).text || '' }));
  const keyOf = (rec, f) => rec.id + '/' + f.id;
  const isOpen = (f) => !f.status || f.status === 'open';

  let fb = null;
  const FIELDS = []; // { rec, f, ... } in page order, rebuilt by render()
  const stateOf = (k) => fb.draft.fields[k] || (fb.draft.fields[k] = { choice: null, from: null, text: '', refs: [], note: '' });

  function entryOf(rec, f) {
    const s = fb.draft.fields[keyOf(rec, f)];
    if (!s) return null;
    const note = s.note || '';
    let decision = null, value = null, from = null, refs = [];
    if (s.choice && s.choice.startsWith('opt:')) {
      const o = optsOf(f).find((x) => x.id === s.choice.slice(4));
      if (o) { decision = 'approve'; value = o.value; from = o.id; refs = refsOf(o); }
    } else if (s.choice === 'own') {
      value = s.text || ''; from = s.from || null; decision = from ? 'edit' : 'own';
      refs = (s.refs || []).filter((r) => r.text && value.includes(r.text)); // a ref whose text was deleted goes with it
    } else if (s.choice === 'unknown' || s.choice === 'drop') decision = s.choice;
    if (!decision && !note) return null;
    return { record: rec.id, field: f.id, decision, value, from, refs, breaks: value ? breaks(value, f).map((b) => b.id) : [], note };
  }
  function entries() {
    const out = [];
    for (const rec of spec.records) {
      const r = fb.draft.records[rec.id];
      if (r && (r.flag || r.note)) out.push({ record: rec.id, field: '*', decision: r.flag || null, note: r.note || '' });
      for (const f of rec.fields) { const e = entryOf(rec, f); if (e) out.push(e); }
    }
    return out;
  }
  function summary(p) {
    const fe = p.entries.filter((e) => e.field !== '*' && e.decision);
    const open = spec.records.reduce((n, r) => n + r.fields.filter(isOpen).length, 0);
    if (!fe.length && !p.entries.length) return 'Answer the fields above, then copy the JSON and paste it in the chat.';
    const count = (d) => fe.filter((e) => e.decision === d).length;
    const parts = [['approve', 'approved'], ['edit', 'edited'], ['own', 'written'], ['unknown', 'not known yet'], ['drop', 'dropped']]
      .filter(([d]) => count(d)).map(([d, l]) => `${count(d)} ${l}`);
    const broken = fe.filter((e) => e.breaks.length).length;
    const flagged = p.entries.filter((e) => e.field === '*' && e.decision).length;
    return `${fe.length} of ${open} open fields answered` + (parts.length ? ': ' + parts.join(', ') : '') + '.' +
      (broken ? ` ${broken} break a check.` : '') + (flagged ? ` ${flagged} record${flagged > 1 ? 's' : ''} flagged.` : '');
  }

  // First mention: the first field, in page order, whose value refers to an entity with a firstMention text is
  // prompted to carry that text, until it does.
  function firstMentions() {
    const seen = new Set();
    for (const x of FIELDS) {
      const e = entryOf(x.rec, x.f), due = [];
      if (e && e.value) for (const r of e.refs) {
        const k = r.dictionary + '/' + r.id;
        if (seen.has(k)) continue;
        seen.add(k);
        const ent = ENTITY.get(k);
        if (ent && ent.firstMention && !e.value.includes(ent.firstMention)) due.push(ent);
      }
      x.first.textContent = '';
      x.first.hidden = !due.length;
      for (const ent of due) {
        const p = el('p', 'fw-first-line', `First mention of ${ent.text}: add “${ent.firstMention}”.`), b = el('button', 'fw-first-add', 'Add it');
        b.type = 'button'; b.addEventListener('click', () => x.addFirst(ent));
        p.append(' ', b); x.first.append(p);
      }
    }
  }

  function changed(x) { x.sync(); firstMentions(); fb.save(); }

  function combobox(input, f, x) {
    const names = f.dictionaries || [];
    if (!names.length) return null;
    const pool = names.flatMap((n) => DICTS[n].entries.map((e) => ({ dictionary: n, from: DICTS[n].label, id: e.id, text: e.text, keys: [e.text, ...(e.aliases || [])] })));
    const list = el('ul', 'fw-list'); list.id = input.id + '-list'; list.hidden = true;
    list.setAttribute('role', 'listbox'); list.setAttribute('aria-label', 'Matches from ' + names.map((n) => DICTS[n].label).join(', '));
    input.setAttribute('role', 'combobox'); input.setAttribute('aria-autocomplete', 'list');
    input.setAttribute('aria-expanded', 'false'); input.setAttribute('aria-controls', list.id);
    let items = [], active = -1, frag = '';
    const close = () => { list.hidden = true; list.textContent = ''; items = []; active = -1; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); };
    const mark = (i) => {
      active = i;
      [...list.children].forEach((li, j) => li.setAttribute('aria-selected', String(j === i)));
      if (i >= 0) { input.setAttribute('aria-activedescendant', list.children[i].id); list.children[i].scrollIntoView({ block: 'nearest' }); } else input.removeAttribute('aria-activedescendant');
    };
    // The longest of the last three words before the caret that starts an entry's text or alias, or (one word)
    // starts any word of it.
    function find() {
      const caret = input.selectionStart == null ? input.value.length : input.selectionStart;
      const before = input.value.slice(0, caret);
      if (!before || /\s$/.test(before)) return close();
      const starts = [...before.matchAll(/\S+/g)].map((m) => m.index).slice(-3);
      for (const at of starts) {
        const fr = before.slice(at), lo = fr.toLowerCase(), one = !/\s/.test(fr);
        if (fr.length < 2) continue;
        const hit = pool.filter((p) => p.keys.some((k) => k !== fr && (k.toLowerCase().startsWith(lo) || (one && k.toLowerCase().split(/\s+/).some((w) => w.startsWith(lo))))));
        if (hit.length) { frag = fr; items = hit.slice(0, 8); return draw(); }
      }
      close();
    }
    function draw() {
      list.textContent = '';
      items.forEach((it, i) => {
        const li = el('li', 'fw-item'); li.id = list.id + '-' + i; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', 'false');
        li.append(el('span', null, it.text), el('span', 'fw-item-from', it.from));
        li.addEventListener('mousedown', (e) => e.preventDefault()); // keep focus in the field
        li.addEventListener('click', () => pick(i));
        list.append(li);
      });
      list.hidden = false; input.setAttribute('aria-expanded', 'true'); active = -1;
    }
    function pick(i) {
      const it = items[i], caret = input.selectionStart == null ? input.value.length : input.selectionStart, start = caret - frag.length;
      input.value = input.value.slice(0, start) + it.text + input.value.slice(caret);
      const at = start + it.text.length; input.setSelectionRange(at, at);
      const s = stateOf(x.key);
      s.text = input.value;
      if (!s.refs.some((r) => r.dictionary === it.dictionary && r.id === it.id)) s.refs.push({ dictionary: it.dictionary, id: it.id, text: it.text });
      close(); changed(x);
    }
    input.addEventListener('input', find);
    input.addEventListener('keydown', (e) => {
      if (list.hidden) { if (e.key === 'ArrowDown') { find(); if (!list.hidden) { e.preventDefault(); mark(0); } } return; }
      if (e.key === 'ArrowDown') { e.preventDefault(); mark((active + 1) % items.length); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); mark(active <= 0 ? items.length - 1 : active - 1); }
      else if (e.key === 'Enter' && active >= 0) { e.preventDefault(); pick(active); }
      else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); }
    });
    input.addEventListener('blur', close);
    return list;
  }

  function renderField(rec, f) {
    const key = keyOf(rec, f), name = 'fw-' + rec.id + '--' + f.id;
    const x = { rec, f, key };
    const fs = el('fieldset', 'fw-field');
    fs.dataset.record = rec.id; fs.dataset.field = f.id; fs.dataset.kind = f.kind;
    if (!isOpen(f)) fs.dataset.fwDecided = f.status;
    const lg = el('legend', 'fw-legend');
    lg.append(el('span', 'fw-label', f.label), el('span', 'fw-kind', f.kind === 'fact' ? 'Fact' : 'Copy'));
    fs.append(lg);
    if (!isOpen(f)) fs.append(el('p', 'fw-decided', (f.status === 'dropped' ? 'Dropped' : 'Decided') + (f.value ? ': ' + f.value : '')));
    if (f.help) fs.append(el('p', 'fw-help', f.help));

    const opts = el('div', 'fw-opts'), list = optsOf(f);
    for (const o of list) {
      const row = el('div', 'fw-opt ' + (o.type === 'seed' ? 'fw-seed' : 'fw-cand')); row.dataset.opt = o.id;
      const pickL = radio(name, 'opt:' + o.id, o.value, 'fw-choice fw-pick');
      pickL.querySelector('span').className = 'fw-text';
      const meta = el('div', 'fw-meta');
      if (o.type === 'seed') meta.append(el('span', 'fw-badge fw-draft', 'Draft'), el('span', 'fw-angle', o.angle), el('span', 'fw-basis', 'Built from: ' + o.basis.join('; ')));
      else meta.append(el('span', 'fw-badge fw-state', o.state === 'approved' ? 'Approved' : 'Found'), el('span', 'fw-src', 'Source: ' + o.source));
      row.append(pickL, meta);
      if (checked(f)) { const c = el('p', 'fw-check'); showCheck(c, breaks(o.value, f), false); row.append(c); }
      const edit = el('button', 'fw-edit', 'Edit'); edit.type = 'button'; edit.setAttribute('aria-label', 'Edit “' + o.value + '”');
      edit.addEventListener('click', () => x.startFrom(o));
      row.append(edit);
      opts.append(row);
    }
    if (f.kind === 'copy' && !list.some((o) => o.type === 'seed')) opts.append(el('p', 'fw-none', 'No drafts: ' + (f.noSeeds || 'none were made.')));
    if (!list.some((o) => o.type === 'candidate') && f.kind === 'fact') opts.append(el('p', 'fw-none', 'No value found in the sources.'));

    const own = radio(name, 'own', 'Write my own'), ownInput = own.querySelector('input');
    const editor = el('div', 'fw-editor');
    const origin = el('p', 'fw-origin');
    const input = f.kind === 'copy' ? el('textarea') : el('input');
    if (f.kind === 'copy') input.rows = 2; else input.type = 'text';
    input.id = name + '-text'; input.className = 'fw-input'; input.setAttribute('aria-label', f.label + ': your text'); input.spellcheck = f.kind === 'copy';
    const box = el('div', 'fw-combo'); box.append(input);
    const lb = combobox(input, f, x); if (lb) box.append(lb);
    const live = el('p', 'fw-check fw-live'); live.setAttribute('aria-live', 'polite');
    const first = el('div', 'fw-first'); first.hidden = true;
    editor.append(origin, box, live, first);
    const unknown = radio(name, 'unknown', 'Don’t know yet'), drop = radio(name, 'drop', 'Drop this field');
    const noteL = el('label', 'fw-note'), note = el('input'); note.type = 'text'; note.placeholder = 'A note on this field';
    noteL.append(el('span', 'fw-note-l', 'Note'), note);
    fs.append(opts, own, editor, unknown, drop, noteL);

    x.first = first;
    x.sync = () => {
      const s = stateOf(key);
      editor.hidden = s.choice !== 'own';
      const o = s.from && list.find((y) => y.id === s.from);
      origin.hidden = !o;
      origin.textContent = o ? `Edited from the ${o.type === 'seed' ? 'draft' : 'candidate'} “${o.value}”` : '';
      if (checked(f)) showCheck(live, breaks(s.text, f), s.choice !== 'own' || !s.text);
      fs.dataset.answered = entryOf(rec, f) ? 'true' : 'false';
    };
    x.startFrom = (o) => {
      const s = stateOf(key);
      s.choice = 'own'; s.from = o.id; s.text = o.value; s.refs = refsOf(o);
      ownInput.checked = true; input.value = s.text; changed(x);
      input.focus(); input.setSelectionRange(s.text.length, s.text.length);
    };
    x.addFirst = (ent) => {
      const s = stateOf(key);
      if (s.choice && s.choice.startsWith('opt:')) { const o = list.find((y) => 'opt:' + y.id === s.choice); if (o) x.startFrom(o); }
      const i = s.text.indexOf(ent.text);
      s.text = i < 0 ? s.text + ' (' + ent.firstMention + ')' : s.text.slice(0, i + ent.text.length) + ', ' + ent.firstMention + s.text.slice(i + ent.text.length);
      input.value = s.text; changed(x);
    };

    // restore the draft
    const s = stateOf(key);
    for (const i of fs.querySelectorAll(`input[name="${CSS.escape(name)}"]`)) i.checked = i.value === s.choice;
    input.value = s.text || ''; note.value = s.note || '';

    fs.addEventListener('change', (e) => {
      if (e.target.name !== name) return;
      stateOf(key).choice = e.target.value; changed(x);
    });
    input.addEventListener('input', () => { const t = stateOf(key); t.text = input.value; if (!t.text) { t.from = null; t.refs = []; } changed(x); });
    note.addEventListener('input', () => { stateOf(key).note = note.value; fb.save(); });
    FIELDS.push(x);
    return fs;
  }

  function renderRecord(rec) {
    const sec = el('section', 'fw-record'); sec.dataset.record = rec.id;
    const head = el('header', 'fw-record-head'), h = el('h2', null, rec.label);
    h.id = 'fw-rec-' + rec.id; sec.setAttribute('aria-labelledby', h.id);
    head.append(h);
    if (rec.about) head.append(el('p', 'fw-about', rec.about));
    const r = fb.draft.records[rec.id] || { flag: null, note: '' };
    const flagRow = el('div', 'fw-flag'), set = el('div', 'fb-set'), name = 'fw-' + rec.id + '--*'; // "*" is never a field id, so no field's group shares this name
    set.setAttribute('role', 'radiogroup'); set.setAttribute('aria-label', 'Whole record: ' + rec.label);
    for (const [v, l] of [['', 'Keep'], ['merge', 'Merge into another'], ['drop', 'Drop the record']]) {
      const p = radio(name, v, l, 'fb-pill'); p.querySelector('input').checked = (r.flag || '') === v; set.append(p);
    }
    const note = el('input'); note.type = 'text'; note.className = 'fw-flag-note'; note.value = r.note || '';
    note.placeholder = 'Merge into which record, or why'; note.setAttribute('aria-label', 'Note on the whole record: ' + rec.label);
    flagRow.append(el('span', 'fw-flag-l', 'Whole record'), set, note);
    head.append(flagRow);
    const keep = () => (fb.draft.records[rec.id] = fb.draft.records[rec.id] || { flag: null, note: '' });
    set.addEventListener('change', (e) => { keep().flag = e.target.value || null; fb.save(); });
    note.addEventListener('input', () => { keep().note = note.value; fb.save(); });
    sec.append(head);
    for (const f of rec.fields) sec.append(renderField(rec, f));
    if (!rec.fields.some(isOpen)) sec.dataset.fwDecided = 'all';
    return sec;
  }

  // The page
  root.textContent = '';
  const top = el('header', 'fw-top');
  top.append(el('span', 'fw-kicker', `Worksheet · round ${spec.round}`), el('h1', null, spec.title));
  if (spec.intro) top.append(el('p', 'fw-lede', spec.intro));
  root.append(top);
  const decided = spec.records.reduce((n, r) => n + r.fields.filter((f) => !isOpen(f)).length, 0);
  if (decided) {
    // decided fields stay on the page, hidden until asked for
    const l = el('label', 'fw-show'), c = el('input'); c.type = 'checkbox';
    l.append(c, el('span', null, `Show decided fields (${decided})`));
    c.addEventListener('change', () => root.classList.toggle('fw-open-only', !c.checked));
    root.classList.add('fw-open-only');
    root.append(l);
  }
  const records = el('div', 'fw-records');
  root.append(records);
  function render() {
    FIELDS.length = 0; records.textContent = '';
    for (const rec of spec.records) records.append(renderRecord(rec));
    FIELDS.forEach((x) => x.sync()); firstMentions(); fb.refresh();
  }
  fb = window.fwFeedback({
    root, key: 'fill-worksheet:' + spec.worksheet + ':' + spec.round,
    worksheet: spec.worksheet, round: spec.round, entries, summary, onClear: render,
  });
  render();
})();
