// The answers of a ship digest page. Vanilla, no dependencies.
// The copy with a clipboard fallback and the two-press Clear come from the shared page kit
// (plugins/design/shared/page-kit/feedback.js), generated into the block at the top of the function by its sync
// script; the saved answers and the payload are this skill's own.
//
// scripts/build.mjs renders the forms and the actions as plain HTML; this module binds them. Answers are kept in
// localStorage under "ship-digest:answers:<repo>", the same for every period, as { saved: [answer, ...], done: [key, ...] }.
// An answer is { k, id, revision, decision, note, aside, words, source, at, twin }: k its own key, id the learning's stable name,
// revision what the learning said, and words, source and at to show it or find it again when the page has no such id.
// Per learning at most one answer is not aside. It is active when its revision is the one on the page. Every other one is
// offered with Recover it and Discard it, and is not counted or copied. A learning whose words changed has a new id; it
// takes over an answer with the same evidence and time when it is the only one there.
// Pages before T-1399 saved under "ship-digest:<repo>/<start>..<end>" by number. Those are read, matched by their revision
// and offered; they are never changed, and `done` lists the ones the reader recovered or discarded.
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
  const WORDS = { ticket: 'Ask for a ticket', 'not-needed': 'No action needed' };
  const data = JSON.parse(document.getElementById('sd-data').textContent);
  const key = 'ship-digest:answers:' + data.repo, oldKey = 'ship-digest:' + data.repo + '/';
  const learnings = new Map(data.learnings.map((l) => [l.id, l]));
  const cards = new Map([...document.querySelectorAll('.sd-learning')].map((c) => [c.dataset.id, c]));
  const plural = (n, one) => n + ' ' + one + (n === 1 ? '' : 's');

  // Saved answers. Each change starts from what is stored now, so a second page of this repository loses none.
  let store = { saved: [], done: [] }, kept = true;
  function load() {
    if (!kept) return;
    try {
      const got = JSON.parse(localStorage.getItem(key));
      store = { saved: [].concat(got.saved).filter((x) => typeof x?.id === 'string'), done: [].concat(got.done) };
    } catch (e) { /* no storage or not ours: keep what this page holds */ }
  }
  function change(edit) {
    load(); edit();
    try { localStorage.setItem(key, JSON.stringify(store)); } catch (e) { kept = false; }
    draw();
  }
  // The answers of the pages before T-1399, each with the learning whose revision it was saved for.
  function oldAnswers() {
    const out = [];
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const name = localStorage.key(i), page = name.slice(oldKey.length);
        if (!name.startsWith(oldKey) || !/^\d{4}-\d\d-\d\d\.\.\d{4}-\d\d-\d\d$/.test(page)) continue;
        let got; try { got = JSON.parse(localStorage.getItem(name)) || {}; } catch (e) { continue; }
        for (const part of [got.answers, got.held]) for (const [n, list] of Object.entries(part || {})) for (const x of [].concat(list).filter(Boolean)) {
          const k = JSON.stringify(x), l = data.learnings.find((l) => l.old.includes(x.revision));
          if ((x.decision || x.note) && !store.done.includes(k) && !out.some((o) => o.k === k)) out.push({ k, id: l ? l.id : '', decision: x.decision, note: x.note, old: true, words: 'learning ' + n + ' on the page ' + page });
        }
      }
    } catch (e) { /* no storage */ }
    return out;
  }
  // Identical words can share a stable name when only a line number differs. Its suffix
  // can change on a rebuild. Remember that ambiguity even if just one answer was saved.
  const twin = (x) => data.learnings.some((l) => l.words === x.words && l.source !== x.source);
  // Otherwise use the stable name, then the only learning with this evidence and time.
  function learningOf(x) {
    if (!x.old && (x.twin || (twin(x) && data.learnings.some((l) => l.words === x.words && l.source === x.source)) ||
        store.saved.some((y) => y.words === x.words && y.source !== x.source))) {
      const exact = data.learnings.filter((l) => l.source === x.source && l.words === x.words);
      return exact.length === 1 ? exact[0] : null;
    }
    if (learnings.has(x.id)) return learnings.get(x.id);
    const like = data.learnings.filter((l) => l.source === x.source && l.at === x.at);
    return like.length === 1 ? like[0] : null;
  }
  // Every answer with its learning. The revision holds the status too, so an active answer is always for an open learning.
  const all = () => store.saved.concat(oldAnswers()).map((x) => { const l = learningOf(x); return { x, l, active: !!l && !x.aside && x.revision === l.revision }; });
  const activeOf = (id) => (all().find((o) => o.active && o.l.id === id) || {}).x;
  const drop = (x) => { store.saved = store.saved.filter((y) => y.k !== x.k); if (x.old) store.done.push(x.k); };
  // Save an answer as the active one of a learning, and set the others of that learning aside.
  function put(id, decision, note) {
    const l = learnings.get(id), now = activeOf(id);
    if (now) { now.decision = decision; now.note = note; return; }
    for (const o of all()) if (o.l === l) o.x.aside = true;
    store.saved.push({ k: Date.now().toString(36) + Math.random().toString(36).slice(2), id, revision: l.revision, decision, note, words: l.words, source: l.source, at: l.at, twin: twin(l) });
  }
  // Recovering over an active answer sets that one aside.
  const recover = (id, x) => change(() => { drop(x); const now = activeOf(id); if (now) now.aside = true; put(id, x.decision, x.note); });
  const said = (x) => (WORDS[x.decision] || 'no answer') + (x.note ? ', note "' + x.note + '"' : '');

  const box = document.querySelector('.fb-overall'), aside = document.querySelector('.sd-aside');
  const out = box && box.querySelector('.fb-json textarea'), details = box && box.querySelector('.fb-json');
  const status = box && box.querySelector('.fb-status'), sum = box && box.querySelector('.fb-sum');
  const asideRow = aside.querySelector('li'), heldRows = new Map([...cards].map(([id, c]) => [id, c.querySelector('.sd-held-row')]));
  const press = (row, name, fn) => row.querySelector(name).addEventListener('click', fn);

  function draw() {
    const every = all();
    for (const [id, card] of cards) {
      const mine = every.filter((o) => o.l && o.l.id === id), now = (mine.find((o) => o.active) || {}).x || {}, held = mine.filter((o) => !o.active);
      card.querySelectorAll('input').forEach((i) => { i.checked = i.value === (now.decision || ''); });
      card.querySelector('textarea').value = now.note || ''; // the caret stays: the text is the one just typed
      const list = card.querySelector('.sd-held');
      list.hidden = !held.length;
      list.replaceChildren(...held.map(({ x, l }) => {
        const row = heldRows.get(id).cloneNode(true);
        const why = x.old ? 'An answer from an earlier page' : x.revision === l.revision ? 'Another answer saved for this learning' : 'An answer saved for an earlier wording of this learning';
        row.querySelector('span').textContent = why + ' waits for you: ' + said(x) + '.';
        press(row, '.sd-recover', () => recover(id, x));
        press(row, '.sd-discard', () => change(() => drop(x)));
        return row;
      }));
    }
    const rest = every.filter((o) => !cards.has(o.l?.id));
    aside.hidden = !rest.length;
    aside.querySelector('summary').textContent = plural(rest.length, 'saved answer') + ' for learnings that are not open on this page';
    aside.querySelector('ul').replaceChildren(...rest.map(({ x, l }) => {
      const row = asideRow.cloneNode(true);
      row.querySelector('span').textContent = said(x) + ', for: ' + (l ? l.words + ' (now: ' + l.status + ')' : x.words + ' (not on this page)');
      press(row, '.sd-discard', () => change(() => drop(x)));
      return row;
    }));
    if (!box) return;
    // An answer needs a decision. A note alone stays on the page, and the line says that it is not copied.
    const now = every.filter((o) => o.active), entries = now.filter((o) => o.x.decision).map(({ x, l }) => ({ n: l.n, id: l.id, revision: x.revision, decision: x.decision, note: x.note })).sort((x, y) => x.n - y.n);
    const count = (d) => entries.filter((e) => e.decision === d).length, notes = now.length - entries.length;
    out.value = JSON.stringify({ skill: 'ship-digest', schema: 1, page: data.page, period: data.period, entries, capturedAt: new Date().toISOString() }, null, 2);
    sum.textContent = entries.length + ' of ' + cards.size + ' open learnings answered: ' + count('ticket') + ' ask for a ticket, ' + count('not-needed') + ' need no action.' +
      (notes ? ' ' + plural(notes, 'note') + ' without an answer will not be copied.' : '') + (kept ? '' : ' This browser does not keep the answers: copy them before you leave.');
    return entries.length;
  }

  for (const [id, card] of cards) {
    const form = card.querySelector('form');
    form.addEventListener('input', () => {
      const decision = form.querySelector('input:checked').value, note = form.querySelector('textarea').value;
      status.textContent = '';
      change(() => { if (decision || note) put(id, decision, note); else { const now = activeOf(id); if (now) drop(now); } });
    });
  }
  load(); draw();
  if (!box) return; // no open learning: nothing to answer or copy
  // The kit writes its own sentence after a copy; this page adds that no ticket exists yet.
  const told = { set textContent(text) { status.textContent = text + ' Nothing is filed yet.'; } };
  box.querySelector('.fb-copy').addEventListener('click', () => {
    load();
    if (draw()) kitCopy(out, details, told); else status.textContent = 'There is nothing to copy: no learning has an answer yet.';
  });
  kitClear(box.querySelector('.fb-clear'), () => {
    change(() => { for (const o of all()) if (cards.has(o.l?.id)) drop(o.x); });
    status.textContent = 'Cleared the answers to the open learnings on this page.';
  });
})();
