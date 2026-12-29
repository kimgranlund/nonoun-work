// Worksheet page. Vanilla, no dependencies.
// Reads the spec from script#fw-spec (scripts/build.mjs puts it there) and renders into [data-worksheet] one section
// per record and one fieldset per field. A fact field offers its candidates, "Write my own", "Don't know yet" and
// "Drop this field", never a seed; a copy field adds up to three seeds, each marked as a draft, or says why it has none.
// Edit on a candidate or seed copies it into the field's own text and keeps it as the origin. A field that names
// dictionaries completes what is typed from them and keeps each picked entity by id. The spec's rules and the field's
// constraints are checked live on the reader's text and on every candidate and seed. Answers go into the draft that
// feedback.js keeps; entries() turns them into the JSON's entries. Spec text is only ever set as textContent.
// An assumption field shows one sentence with how sure the agent is: Keep, Change (which opens the alternatives and the
// reader's own text) or Wrong question with a reason. window.fwMarks.guessOf says what each choice is as an answer. The
// summary and the bar say how many were kept.
// A field's `input` (short or long) sets the size of its editor, apart from its kind; a long answer grows with its text.
// The legend shows the smallest length limit that applies, and the kind only when the spec sets `showKind`.
// A record with `flags: false` has no whole-record controls, and feedback saved on it earlier stays in the draft, is
// named on the record and is never copied. The spec's `view: "by-item"` shows one record at a time beside an index of
// buttons, listed under each record's `group`, with the open fields answered per record and per group. The default is
// the flat page. The index counts what the summary line counts.
// Field revisions (issue #323): a field's revision is its `revision`, else a hash of its kind, label and option ids
// and values (scripts/marks.mjs, which the build puts in the page as window.fwMarks). Each answer is saved and copied with it, and an option choice with the option's text. Before the first render a
// saved answer for another revision, from a draft saved before revisions, or whose chosen option's text changed, is
// moved to draft.held: never restored, counted or copied. The field shows it with "Recover it" and "Discard it". An
// Edit whose origin option was reworded keeps the reader's text and loses the origin.
// A field's allowed values (constraints.enum) are choices too, but for those an option already offers; one that is chosen
// is copied as the reader's own value. A field with `places` shows its value there (assets/places.js).
// "Next unanswered" moves to the next open field with no answer, after the field the reader was last in, and round.
// The reader's own text always has LF line breaks, as a textarea gives them back (issue #584): lf() converts what the
// page puts there from an option, a dictionary or a draft, and the names and aliases it is matched with. Option values, origins and refs keep the source's own.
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

  const lf = (t) => t.replace(/\r\n?/g, '\n');
  const holds = (value, text) => lf(value).includes(lf(text)); // an approved value keeps the source's line breaks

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
  const RULE = new Map((spec.rules || []).map((r) => [r.id, r]));
  // the smallest maximum breaks() holds the field to, its own or a length rule's; null when there is none
  function limitOf(f) {
    const max = [(f.constraints || {}).maxLength];
    for (const id of f.rules || []) { const r = RULE.get(id); if (r && r.kind === 'length') max.push(r.max); }
    const set = max.filter((n) => n != null);
    return set.length ? Math.min(...set) : null;
  }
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

  const { optionsOf: optsOf, revisionOf, guessOf, KEPT, CHANGED, WRONG } = window.fwMarks; // shared with scripts/reconcile.mjs
  // the allowed values no option offers, each once; a blank one is no choice
  const allowedOf = (f) => [...new Set((f.constraints || {}).enum)].filter((v) => v.trim() && !optsOf(f).some((o) => o.value === v));
  const ALLOWED = 'value:'; // the choice of an allowed value, as a radio and in the draft
  const picked = (s) => (s.choice && s.choice.startsWith(ALLOWED) ? s.choice.slice(ALLOWED.length) : null);
  const refsOf = (o) => (o.refs || []).map((r) => ({ dictionary: r.dictionary, id: r.id, text: (ENTITY.get(r.dictionary + '/' + r.id) || {}).text || '' }));
  const keyOf = (rec, f) => rec.id + '/' + f.id;
  const isOpen = (f) => !f.status || f.status === 'open';
  const OPEN = new Set(spec.records.flatMap((rec) => rec.fields.filter(isOpen).map((f) => keyOf(rec, f)))); // open fields' keys
  const isGuess = (f) => f.kind === 'assumption';
  const GUESSES = spec.records.flatMap((rec) => rec.fields).filter((f) => isOpen(f) && isGuess(f)).length;
  const takesFlags = (rec) => rec.flags !== false; // the whole-record choice and note
  const byItem = spec.view === 'by-item';
  const REV = new Map(); // field key -> its revision
  for (const rec of spec.records) for (const f of rec.fields) REV.set(keyOf(rec, f), revisionOf(f));

  let fb = null;
  const FIELDS = []; // { rec, f, ... } in page order, rebuilt by render()
  const stateOf = (k) => fb.draft.fields[k] || (fb.draft.fields[k] = { choice: null, from: null, text: '', refs: [], note: '', revision: REV.get(k) });
  const filled = (s) => !!s && !!(s.choice || s.text || s.note);
  const blank = (s) => !(s.text || '').trim(); // "Write my own" with no text yet: still pending, never an answer
  // an option choice is kept only while the option still says what the reader chose, an allowed value while it is offered
  const kept = (s, f) => picked(s) !== null ? allowedOf(f).includes(picked(s)) : !(s.choice && s.choice.startsWith('opt:')) || optsOf(f).some((o) => 'opt:' + o.id === s.choice && o.value === s.optValue);

  // Before anything reads the draft: each saved answer is restored or held.
  function partition() {
    let moved = false;
    for (const rec of spec.records) for (const f of rec.fields) {
      const k = keyOf(rec, f), s = fb.draft.fields[k];
      if (!s) continue;
      const same = s.revision === REV.get(k);
      if (same && kept(s, f)) {
        // an Edit keeps the reader's text, but not an origin whose option now says something else
        if (s.from && !optsOf(f).some((o) => o.id === s.from && o.value === s.fromValue)) { s.from = null; s.fromValue = null; moved = true; }
        continue;
      }
      if (filled(s)) fb.draft.held[k] = Object.assign({}, s, { revision: s.revision == null ? null : s.revision });
      delete fb.draft.fields[k]; moved = true;
    }
    if (moved) fb.save();
  }
  function said(h) {
    const out = [];
    if (h.choice && h.choice.startsWith('opt:')) out.push(h.optValue != null ? `chose “${h.optValue}”` : `chose the option with id ${h.choice.slice(4)}`);
    else if (picked(h) !== null) out.push(`chose “${picked(h)}”`);
    else if (h.choice === 'own') out.push(`wrote “${h.text || ''}”`);
    else if (h.choice === 'unknown') out.push('Don’t know yet');
    else if (h.choice === 'drop') out.push('Drop this field');
    else if (h.choice === 'wrong') out.push(`Wrong question: “${h.reason || ''}”`);
    if (h.note) out.push(`note “${h.note}”`);
    return out.join('; ') || 'nothing chosen';
  }
  // Recover: the held answer becomes the field's, checked against the field as it is now. An option comes back only
  // while it says the same; otherwise its old text waits under Write my own and the reader chooses again. An origin
  // that changed is dropped, refs keep only entities the dictionaries still hold, and the rules run on the text.
  function recover(x) {
    const h = fb.draft.held[x.key], list = optsOf(x.f), find = (id) => list.find((o) => o.id === id);
    const s = { choice: null, from: null, text: '', refs: [], note: h.note || '', revision: REV.get(x.key) };
    let told = 'Recovered.';
    if (h.choice && h.choice.startsWith('opt:')) {
      const o = find(h.choice.slice(4));
      if (o && h.optValue != null && o.value === h.optValue) { s.choice = h.choice; s.optValue = o.value; }
      else { s.text = isGuess(x.f) && h.choice === 'opt:says' ? '' : h.optValue || ''; told = 'The option it chose changed or is gone: choose again' + (s.text ? ', or pick Write my own, which holds the old text.' : '.'); }
    } else if (picked(h) !== null) {
      if (allowedOf(x.f).includes(picked(h))) s.choice = h.choice;
      else { s.text = picked(h); told = 'The value it chose is no longer offered: choose again, or pick Write my own, which holds the old text.'; }
    } else if (h.choice === 'own') {
      s.choice = 'own'; s.text = h.text || '';
      const o = h.from && find(h.from);
      if (o && o.value === h.fromValue) { s.from = o.id; s.fromValue = o.value; }
      s.refs = (h.refs || []).filter((r) => ENTITY.has(r.dictionary + '/' + r.id)).map((r) => ({ dictionary: r.dictionary, id: r.id, text: ENTITY.get(r.dictionary + '/' + r.id).text }));
    } else if (h.choice === 'unknown' || h.choice === (isGuess(x.f) ? 'wrong' : 'drop')) { s.choice = h.choice; s.reason = h.reason; }
    else if (h.choice) told = 'This field no longer takes that answer: choose again.';
    fb.draft.fields[x.key] = s; delete fb.draft.held[x.key];
    fb.save(); render(x.key, told);
  }
  function discard(x) { delete fb.draft.held[x.key]; fb.save(); render(x.key, 'Discarded.'); }
  function heldNotice(x) {
    const h = fb.draft.held[x.key], n = el('div', 'fw-held');
    n.setAttribute('role', 'status');
    n.append(el('p', null, (h.revision === null
      ? 'A draft saved before fields had revisions holds an answer here; the field may have changed since, so it was not applied: '
      : 'This field changed since your answer was saved, so it was not applied: ') + said(h) + '.'));
    const acts = el('div', 'fw-held-actions'), rb = el('button', 'fw-held-recover', 'Recover it'), db = el('button', 'fw-held-discard', 'Discard it');
    rb.type = db.type = 'button';
    rb.addEventListener('click', () => recover(x)); db.addEventListener('click', () => discard(x));
    acts.append(rb, db); n.append(acts);
    return n;
  }

  function entryOf(rec, f) {
    const s = fb.draft.fields[keyOf(rec, f)];
    if (!s) return null;
    const note = s.note || '';
    let decision = null, value = null, from = null, refs = [];
    const guess = isGuess(f) && guessOf(f, s);
    if (guess) ({ decision, value, from } = guess);
    else if (s.choice && s.choice.startsWith('opt:')) {
      const o = optsOf(f).find((x) => x.id === s.choice.slice(4));
      if (o) { decision = 'approve'; value = o.value; from = o.id; refs = refsOf(o); }
    } else if (picked(s) !== null) { value = picked(s); decision = 'own'; } else if (s.choice === 'own' && !blank(s)) {
      value = s.text; from = s.from || null; decision = from ? 'edit' : 'own';
      refs = (s.refs || []).filter((r) => r.text && holds(value, r.text)); // a ref whose text was deleted goes with it
    } else if (s.choice === 'unknown' || s.choice === 'drop') decision = s.choice;
    if (!decision && !note) return null;
    return { record: rec.id, field: f.id, revision: REV.get(keyOf(rec, f)), decision, value, from, refs, breaks: value ? breaks(value, f).map((b) => b.id) : [], note, ...(guess && guess.reason ? { reason: guess.reason } : {}) };
  }
  function entries() {
    const out = [];
    for (const rec of spec.records) {
      const r = takesFlags(rec) ? fb.draft.records[rec.id] : null;
      if (r && (r.flag || r.note)) out.push({ record: rec.id, field: '*', decision: r.flag || null, note: r.note || '' });
      for (const f of rec.fields) { const e = entryOf(rec, f); if (e) out.push(e); }
    }
    return out;
  }
  function showUnsent() {
    const missing = FIELDS.filter(({ f, key }) => {
      const s = fb.draft.fields[key];
      return isGuess(f) && s && s.choice === 'wrong' && !(s.reason || '').trim();
    });
    unsent.hidden = !missing.length;
    unsent.replaceChildren();
    if (!missing.length) return;
    unsent.append('Wrong question answers without a reason stay open and are not copied. Add a reason for each field.');
    for (const x of missing) {
      const b = el('button', null, x.rec.label + ', ' + x.f.label);
      b.type = 'button';
      b.addEventListener('click', () => {
        if (!isOpen(x.f) && openOnly()) root.querySelector('.fw-show input').click();
        show(x.rec.id);
        x.reason.focus();
      });
      unsent.append(b);
    }
  }
  function summary(p) {
    showUnsent();
    // Only open fields count as progress. An answer to a settled field is named instead, also while that field is hidden.
    const answered = p.entries.filter((e) => e.field !== '*' && e.decision);
    const fe = answered.filter((e) => OPEN.has(e.record + '/' + e.field));
    showProgress(fe);
    const count = (d) => fe.filter((e) => e.decision === d).length;
    left.textContent = `${OPEN.size - fe.length} left`;
    if (GUESSES) left.textContent += `, ${count(KEPT)} of ${GUESSES} kept`;
    if (!p.entries.length) return 'Answer the fields above, then copy the JSON and paste it in the chat.';
    const SAID = [[KEPT, 'kept'], [CHANGED, 'changed'], [WRONG, 'with a wrong question'], ['approve', 'approved'], ['edit', 'edited'], ['own', 'written'], ['unknown', 'not known yet'], ['drop', 'dropped']];
    const parts = SAID.filter(([d]) => count(d)).map(([d, l]) => `${count(d)} ${l}`);
    const settled = [];
    for (const rec of spec.records) for (const f of rec.fields) {
      const e = !isOpen(f) && answered.find((y) => y.record === rec.id && y.field === f.id);
      if (e) settled.push(`${rec.label}, ${f.label} (${SAID.find(([d]) => d === e.decision)[1]})`);
    }
    const broken = answered.filter((e) => e.breaks.length).length;
    const flagged = p.entries.filter((e) => e.field === '*' && e.decision).length;
    return `${fe.length} of ${OPEN.size} open fields answered` + (parts.length ? ': ' + parts.join(', ') : '') + '.' +
      (settled.length ? ` Settled fields with a new answer: ${settled.join('; ')}.` : '') +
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
        if (ent && ent.firstMention && !holds(e.value, ent.firstMention)) due.push(ent);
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
    const pool = names.flatMap((n) => DICTS[n].entries.map((e) => ({ dictionary: n, from: DICTS[n].label, id: e.id, text: e.text, keys: [e.text, ...(e.aliases || [])].map(lf) })));
    const list = el('ul', 'fw-list'); list.id = input.id + '-list'; list.hidden = true;
    list.setAttribute('role', 'listbox'); list.setAttribute('aria-label', 'Matches from ' + names.map((n) => DICTS[n].label).join(', '));
    input.setAttribute('role', 'combobox'); input.setAttribute('aria-autocomplete', 'list');
    input.setAttribute('aria-expanded', 'false'); input.setAttribute('aria-controls', list.id);
    let items = [], active = -1, match = null; // match: the text the items were found for, and the input's value then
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
        if (hit.length) { match = { start: at, end: caret, value: input.value }; items = hit.slice(0, 8); return draw(); }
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
      // Replace the matched text wherever the caret is by now; a match for another value is out of date.
      if (input.value !== match.value) return close();
      const it = items[i];
      const { start, end } = match;
      const s = stateOf(x.key), name = lf(it.text), at = start + name.length;
      s.text = input.value.slice(0, start) + name + input.value.slice(end);
      x.put(s.text);
      if (!input.isConnected) x.input.focus(); // an entity's text with a line break took another editor
      x.input.setSelectionRange(at, at);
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
    // The radio group's name, and the stem of the editor, listbox and option ids. An id never holds the key's "/", so
    // two fields never share one.
    const key = keyOf(rec, f), name = 'fw-field-' + key;
    const x = { rec, f, key };
    const fs = el('fieldset', 'fw-field');
    fs.dataset.record = rec.id; fs.dataset.field = f.id; fs.dataset.kind = f.kind; fs.dataset.revision = REV.get(key);
    if (!isOpen(f)) fs.dataset.fwDecided = f.status;
    const lg = el('legend', 'fw-legend');
    lg.append(el('span', 'fw-label', f.label));
    if (spec.showKind) lg.append(el('span', 'fw-kind', { fact: 'Fact', copy: 'Copy', assumption: 'Assumption' }[f.kind]));
    const limit = limitOf(f);
    if (limit != null) { const m = el('span', 'fw-limit', '≤ ' + limit); m.title = `At most ${limit} characters`; lg.append(m); }
    fs.append(lg);
    if (!isOpen(f)) fs.append(el('p', 'fw-decided', (f.status === 'dropped' ? 'Dropped' : 'Decided') + (f.value ? ': ' + f.value : '')));
    if (f.help) fs.append(el('p', 'fw-help', f.help));
    if (fb.draft.held[key]) fs.append(heldNotice(x));

    const opts = el('div', 'fw-opts'), list = optsOf(f);
    for (const o of isGuess(f) ? [] : list) {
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

    const allowed = allowedOf(f), also = el('div', 'fw-allowed');
    also.append(el('p', 'fw-allowed-l', list.length ? 'Other allowed values' : 'Allowed values'), ...allowed.map((v) => radio(name, ALLOWED + v, v)));

    const own = radio(name, 'own', 'Write my own'), ownInput = own.querySelector('input');
    const editor = el('div', 'fw-editor');
    const origin = el('p', 'fw-origin');
    const box = el('div', 'fw-combo');
    // The editor's size: the spec's `input`, else a one-line input for a fact and a two-row textarea for the other kinds.
    const size = f.input || (f.kind === 'fact' ? 'short' : 'copy');
    fs.dataset.size = size; // the by-item grid sets short fields side by side
    function mount(area) {
      const input = el(area ? 'textarea' : 'input');
      if (area) input.rows = { long: 4, copy: 2, short: 1 }[size]; else input.type = 'text';
      input.id = name + '-text'; input.className = 'fw-input' + (area && size !== 'copy' ? ' fw-grow' : '');
      input.setAttribute('aria-label', f.label + ': your text'); input.spellcheck = f.kind !== 'fact';
      if (f.placeholder) input.placeholder = f.placeholder;
      x.input = input;
      const lb = combobox(input, f, x);
      box.replaceChildren(input, ...(lb ? [lb] : []));
      input.addEventListener('input', () => { const t = stateOf(key); t.text = input.value; if (!t.text) { t.from = null; t.refs = []; } changed(x); });
    }
    // Every text the page sets goes through put(). A one-line input drops line breaks when its value is set, so a text
    // with one gets a textarea first; the next text without one gets the input back.
    x.put = (text) => {
      const area = size !== 'short' || /[\r\n]/.test(text);
      if (!x.input || (x.input.tagName === 'TEXTAREA') !== area) mount(area);
      x.input.value = text;
    };
    // A growing editor is as tall as its text. The box keeps its height while it is measured, so the page never jumps.
    x.fit = () => {
      const i = x.input;
      if (!i.classList.contains('fw-grow') || !i.offsetWidth) return;
      box.style.minHeight = box.offsetHeight + 'px';
      i.style.overflowY = 'hidden'; i.style.height = 'auto';
      i.style.height = i.scrollHeight + 'px';
      i.style.overflowY = ''; box.style.minHeight = '';
    };
    // fits again when the width changes: a narrower window, or a hidden field shown. In a frame of its own, since a
    // resize inside the observer's own callback is reported as a page error.
    let wide = 0;
    new ResizeObserver(([e]) => { if (e.contentRect.width !== wide) { wide = e.contentRect.width; requestAnimationFrame(x.fit); } }).observe(box);
    const live = el('p', 'fw-check fw-live'); live.setAttribute('aria-live', 'polite');
    const first = el('div', 'fw-first'); first.hidden = true;
    editor.append(origin, box, live, first);
    const unknown = radio(name, 'unknown', 'Don’t know yet'), drop = radio(name, 'drop', 'Drop this field');
    const noteL = el('label', 'fw-note'), note = el('input'); note.type = 'text'; note.placeholder = 'A note on this field';
    noteL.append(el('span', 'fw-note-l', 'Note'), note);
    if (isGuess(f)) assumption(); else fs.append(opts, ...(allowed.length ? [also] : []), own, editor, unknown, drop);
    fs.append(noteL);
    if (f.places) { x.places = window.fwPlaces(f.places, spec.templates); fs.append(x.places.node); }

    // An assumption's own controls. The alternatives stay closed until Change opens them, or while they hold the answer.
    function assumption() {
      const alts = el('div', 'fw-alts'), change = el('button', 'fw-change', 'Change'), reasonL = el('label', 'fw-note fw-reason'), reason = el('input');
      const about = el('p', 'fw-meta fw-guess-about');
      about.append(el('span', 'fw-sure', 'How sure the agent is: ' + f.sure), el('span', 'fw-src', 'Seen in: ' + f.source));
      opts.append(el('p', 'fw-says', f.says), about);
      alts.id = name + '-alternatives'; alts.append(...list.slice(1).map((o) => radio(name, 'opt:' + o.id, o.value)), own, editor);
      change.setAttribute('aria-controls', alts.id);
      reason.placeholder = 'Why, or what to ask instead'; reason.value = stateOf(key).reason || '';
      x.reason = reason;
      reasonL.append(el('span', 'fw-note-l', 'Reason'), reason);
      let opened = false;
      change.addEventListener('click', () => { opened = alts.hidden; x.sync(); });
      reason.addEventListener('input', () => { stateOf(key).reason = reason.value; changed(x); });
      x.open = (s) => {
        const c = s.choice || '';
        alts.hidden = !(opened || c === 'own' || (c.startsWith('opt:') && c !== 'opt:says') || (!c && s.text));
        change.setAttribute('aria-expanded', !alts.hidden);
        reasonL.hidden = c !== 'wrong';
      };
      fs.append(opts, radio(name, 'opt:says', 'Keep'), change, alts, radio(name, 'wrong', 'Wrong question'), reasonL, unknown);
    }

    x.first = first;
    x.sync = () => {
      const s = stateOf(key);
      editor.hidden = s.choice !== 'own';
      if (x.open) x.open(s);
      const o = s.from && list.find((y) => y.id === s.from);
      origin.hidden = !o;
      origin.textContent = o ? `Edited from the ${o.type === 'seed' ? 'draft' : 'candidate'} “${o.value}”` : '';
      const e = entryOf(rec, f), pending = s.choice !== 'own' || blank(s);
      if (checked(f)) showCheck(live, pending ? [] : breaks(s.text, f), pending);
      fs.dataset.answered = e && e.decision ? 'true' : 'false';
      if (x.places) x.places.show(e && e.decision ? e.value : f.status === 'decided' ? f.value : null);
      x.fit();
    };
    x.startFrom = (o) => {
      const s = stateOf(key);
      s.choice = 'own'; s.from = o.id; s.fromValue = o.value; s.text = lf(o.value); s.refs = refsOf(o);
      ownInput.checked = true; x.put(s.text); changed(x);
      x.input.focus(); x.input.setSelectionRange(s.text.length, s.text.length);
    };
    x.addFirst = (ent) => {
      const s = stateOf(key);
      if (s.choice && s.choice.startsWith('opt:')) { const o = list.find((y) => 'opt:' + y.id === s.choice); if (o) x.startFrom(o); }
      const named = lf(ent.text), add = lf(ent.firstMention), i = s.text.indexOf(named), end = i + named.length;
      s.text = i < 0 ? s.text + ' (' + add + ')' : s.text.slice(0, end) + ', ' + add + s.text.slice(end);
      x.put(s.text); changed(x);
    };

    // restore the draft, or what Recover just put there; one saved before issue #584 can hold the source's line breaks
    const s = stateOf(key); s.text = lf(s.text || '');
    for (const i of fs.querySelectorAll(`input[name="${CSS.escape(name)}"]`)) i.checked = i.value === s.choice;
    x.put(s.text); note.value = s.note || '';

    fs.addEventListener('change', (e) => {
      if (e.target.name !== name) return;
      const t = stateOf(key), o = list.find((y) => 'opt:' + y.id === e.target.value);
      t.choice = e.target.value; t.optValue = o ? o.value : null; changed(x);
    });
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
    sec.append(head);
    if (takesFlags(rec)) head.append(flagsOf(rec)); else if (hasFlags(rec)) head.append(suppressed(rec));
    for (const f of rec.fields) sec.append(renderField(rec, f));
    if (!rec.fields.some(isOpen)) sec.dataset.fwDecided = 'all';
    return sec;
  }
  const hasFlags = (rec) => { const r = fb.draft.records[rec.id]; return !!r && !!(r.flag || r.note); };
  function suppressed(rec) {
    const r = fb.draft.records[rec.id], said = [r.flag === 'merge' && 'merge into another', r.flag === 'drop' && 'drop the record', r.note && `note “${r.note}”`].filter(Boolean);
    return el('p', 'fw-held fw-flag-kept', `Earlier feedback on the whole record is kept in this browser and not copied: ${said.join('; ')}.`);
  }
  function flagsOf(rec) {
    const r = fb.draft.records[rec.id] || { flag: null, note: '' };
    const flagRow = el('div', 'fw-flag'), set = el('div', 'fb-set'), name = 'fw-' + rec.id + '--*'; // "*" is never a field id, so no field's group shares this name
    set.setAttribute('role', 'radiogroup'); set.setAttribute('aria-label', 'Whole record: ' + rec.label);
    for (const [v, l] of [['', 'Keep'], ['merge', 'Merge into another'], ['drop', 'Drop the record']]) {
      const p = radio(name, v, l, 'fb-pill'); p.querySelector('input').checked = (r.flag || '') === v; set.append(p);
    }
    const note = el('input'); note.type = 'text'; note.className = 'fw-flag-note'; note.value = r.note || '';
    note.placeholder = 'Merge into which record, or why'; note.setAttribute('aria-label', 'Note on the whole record: ' + rec.label);
    flagRow.append(el('span', 'fw-flag-l', 'Whole record'), set, note);
    const keep = () => (fb.draft.records[rec.id] = fb.draft.records[rec.id] || { flag: null, note: '' });
    set.addEventListener('change', (e) => { keep().flag = e.target.value || null; fb.save(); });
    note.addEventListener('input', () => { keep().note = note.value; fb.save(); });
    return flagRow;
  }

  // The by-item view: an index of records under their groups, and the one that is shown.
  const ITEMS = []; // { recs, node, count } per index row, a record's or a group's
  let shown = null; // the id of the record shown, never saved with the draft
  const openOnly = () => root.classList.contains('fw-open-only');
  const visible = (rec) => !openOnly() || rec.fields.some(isOpen);
  // Records without a group first, then each group where its first record stands.
  function indexOrder() {
    const by = new Map([['', []]]);
    for (const rec of spec.records) { const g = rec.group || ''; if (!by.has(g)) by.set(g, []); by.get(g).push(rec); }
    return [...by].filter(([, recs]) => recs.length);
  }
  // show(id) shows that record, or the first one that is not hidden when it is hidden or there is none.
  function show(id) {
    if (!byItem) return;
    const list = indexOrder().flatMap(([, recs]) => recs).filter(visible);
    const rec = list.find((r) => r.id === id) || list[0];
    shown = rec ? rec.id : null;
    for (const sec of records.children) sec.hidden = sec.dataset.record !== shown;
    for (const { recs, node } of ITEMS) if (node.tagName === 'BUTTON') { if (recs[0].id === shown) node.setAttribute('aria-current', 'true'); else node.removeAttribute('aria-current'); }
  }
  // answers: the entries that answer an open field, the ones the summary line counts
  function showProgress(answers) {
    for (const { recs, count } of ITEMS) {
      const ids = new Set(recs.map((r) => r.id)), done = answers.filter((e) => ids.has(e.record)).length;
      const total = recs.reduce((n, r) => n + r.fields.filter(isOpen).length, 0);
      count.replaceChildren(...(total ? [el('span', null, `${done}/${total}`), el('span', 'fw-sr', `${done} of ${total} answered`)] : [el('span', null, 'Decided')]));
      count.firstChild.setAttribute('aria-hidden', String(!!total));
      count.dataset.done = String(!!total && done === total);
    }
  }
  // The full titles that are open: tip -> its button. Each stands beside its button, moved up as far as the window's
  // edge needs, and shows only while that button is in view and cuts its title off. Only hover or focus opens one, never
  // a scroll or a resize.
  const TIPS = new Map(), EDGE = 8;
  const closeTip = (tip) => { TIPS.delete(tip); tip.hidden = true; };
  const closeTips = () => [...TIPS.keys()].forEach(closeTip);
  const cutOff = (b) => { const t = b.querySelector('.fw-index-title'); return t.scrollHeight > t.clientHeight + 1; };
  function placeTips() {
    const W = document.documentElement.clientWidth, H = document.documentElement.clientHeight;
    for (const [tip, b] of TIPS) {
      const r = b.getBoundingClientRect(), index = b.closest('.fw-index').getBoundingClientRect();
      tip.hidden = !cutOff(b) || r.bottom <= Math.max(0, index.top) || r.top >= Math.min(H, index.bottom);
      if (tip.hidden) continue;
      tip.style.left = r.right + 'px';
      const box = tip.getBoundingClientRect(); // its height depends on the room right of the button
      tip.style.left = Math.max(EDGE, Math.min(r.right, W - EDGE - box.width)) + 'px';
      tip.style.top = Math.max(EDGE, Math.min(r.top, H - EDGE - box.height)) + 'px';
    }
  }
  function indexButton(rec) {
    const li = el('li'), b = el('button', 'fw-index-item'), title = el('span', 'fw-index-title', rec.label), count = el('span', 'fw-count');
    b.type = 'button'; b.dataset.record = rec.id;
    // the full title beside the button on hover and focus, only while the button cuts it off; Escape takes it away
    const tip = el('span', 'fw-index-tip', rec.label); tip.setAttribute('aria-hidden', 'true'); tip.hidden = true;
    const untip = () => closeTip(tip);
    const tell = () => {
      if (!cutOff(b)) return;
      TIPS.set(tip, b); placeTips();
    };
    b.append(title, ' ', count, tip); li.append(b);
    b.addEventListener('mouseenter', tell); b.addEventListener('focus', tell);
    b.addEventListener('mouseleave', untip); b.addEventListener('blur', untip);
    b.addEventListener('click', (e) => {
      show(rec.id);
      // bring the record's top into view when it is above the window, or when a pointer chose it from a stacked index
      const top = records.getBoundingClientRect().top;
      if (top < 0 || (e.detail && top > innerHeight / 2)) records.scrollIntoView({ block: 'start' });
    });
    if (!rec.fields.some(isOpen)) li.dataset.fwDecided = 'all';
    ITEMS.push({ recs: [rec], node: b, count });
    return li;
  }
  function renderIndex() {
    const nav = el('nav', 'fw-index'); nav.setAttribute('aria-label', 'Items');
    indexOrder().forEach(([label, recs], i) => {
      const box = el('div', 'fw-index-group'), ul = el('ul');
      if (label) {
        const h = el('p', 'fw-index-group-label'), name = el('span', null, label), count = el('span', 'fw-count');
        name.id = 'fw-index-group-' + i; ul.setAttribute('aria-labelledby', name.id);
        h.append(name, ' ', count); box.append(h); ITEMS.push({ recs, node: h, count });
      }
      ul.append(...recs.map(indexButton)); box.append(ul);
      if (!recs.some((r) => r.fields.some(isOpen))) box.dataset.fwDecided = 'all';
      nav.append(box);
    });
    if (!OPEN.size) nav.dataset.fwDecided = 'all';
    const onScroll = placeTips;
    nav.addEventListener('scroll', onScroll, { passive: true }); window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', placeTips);
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeTips(); });
    return nav;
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
    c.addEventListener('change', () => { root.classList.toggle('fw-open-only', !c.checked); show(shown); });
    root.classList.add('fw-open-only');
    root.append(l);
  }
  const records = el('div', 'fw-records');
  if (byItem) {
    root.classList.add('fw-by-item');
    const layout = el('div', 'fw-layout'); layout.append(renderIndex(), records); root.append(layout);
  } else root.append(records);
  // "Next unanswered", fixed at the window's bottom edge, so the page around it keeps its layout.
  let at = null; // the key of the field the reader was last in
  const bar = el('div', 'fw-next'), nextB = el('button', 'fw-next-b', 'Next unanswered'), left = el('span', 'fw-next-left'), went = el('span', 'fw-sr');
  went.setAttribute('role', 'status');
  bar.append(left, nextB, went); root.append(bar);
  const visit = (e) => { const fs = e.target.closest('.fw-field'); if (fs) at = fs.dataset.record + '/' + fs.dataset.field; };
  records.addEventListener('focusin', visit); records.addEventListener('change', visit); // Safari does not focus a clicked radio
  nextB.addEventListener('click', () => {
    const order = byItem ? indexOrder().flatMap(([, recs]) => recs) : spec.records;
    const list = order.flatMap((rec) => FIELDS.filter((x) => x.rec === rec)), here = list.findIndex((x) => x.key === at);
    // by item, a record the reader turned to is where to go on from, not the field left in another one
    const from = byItem && (here < 0 || list[here].rec.id !== shown) ? list.findIndex((x) => x.rec.id === shown) : here + 1;
    const open = [...list.slice(from), ...list.slice(0, from)].filter((x) => isOpen(x.f) && !(entryOf(x.rec, x.f) || {}).decision), to = open[0];
    if (!to) { went.textContent = 'No open field is left.'; return; }
    show(to.rec.id);
    const fs = to.first.closest('fieldset');
    for (const x of root.querySelectorAll('[data-fw-here]')) x.removeAttribute('data-fw-here');
    fs.dataset.fwHere = ''; // marks the field while the focus is in it
    (fs.querySelector('input:checked') || fs.querySelector('input')).focus(); fs.scrollIntoView({ block: 'start' });
    went.textContent = `${open.length} open field${open.length > 1 ? 's' : ''} left. Now at ${to.rec.label}, ${to.f.label}.`;
  });
  // render(key, told) after Recover or Discard: focus goes back into that field, with what happened said there.
  function render(key, told) {
    FIELDS.length = 0; records.textContent = '';
    for (const rec of spec.records) records.append(renderRecord(rec));
    show(shown); FIELDS.forEach((x) => x.sync()); firstMentions(); fb.refresh();
    const x = key && FIELDS.find((y) => y.key === key);
    if (!x) return;
    const fs = x.first.closest('fieldset'), done = el('p', 'fw-held-done', told);
    done.setAttribute('role', 'status'); fs.querySelector('.fw-opts').before(done);
    (fs.querySelector('input:checked') || fs.querySelector('input')).focus();
  }
  fb = window.fwFeedback({
    root, key: 'fill-worksheet:' + spec.worksheet + ':' + spec.round,
    worksheet: spec.worksheet, round: spec.round, entries, summary, onClear: () => render(),
  });
  const unsent = el('div', 'fw-unsent');
  unsent.setAttribute('aria-live', 'polite');
  root.querySelector('.fb-actions').before(unsent);
  partition();
  render();
})();
