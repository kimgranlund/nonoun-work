// The per-learning form of a ship digest page. Vanilla, no dependencies.
// The copy with a clipboard fallback and the two-press Clear come from the shared page kit
// (plugins/design/shared/page-kit/feedback.js), generated into the block at the top of the function by its sync
// script; the draft store, the held answers and the payload are this skill's own.
//
// scripts/build.mjs renders the forms and the actions as plain HTML; this module binds them. Each learning card
// (li.sd-learning) carries data-n and data-revision, a hash of what the learning says and its status. The draft lives
// in localStorage under "ship-digest:<page id>" as { answers: { <n>: { decision, note, revision } }, held: { <n>:
// [answer, ...] } }, oldest first; a draft saved before T-1196 holds one bare answer per learning there. A held answer
// is offered with Recover it and Discard it, and is not counted or copied. On load, per learning:
//   the active answer matches the revision      it stays active; the held ones stay offered
//   it does not match, or there is none         it joins the held ones; then a held answer is active again only when it
//                                               is the only one and matches, else the reader picks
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
  const WORDS = { ticket: 'Ticket it', 'not-needed': 'Not needed' };
  const data = JSON.parse(document.getElementById('sd-data').textContent);
  const box = document.querySelector('.fb-overall');
  if (!box) return; // a page with no learnings has no form
  const key = 'ship-digest:' + data.page;
  const cards = [...document.querySelectorAll('li.sd-learning')];
  const rev = new Map(cards.map((c) => [c.dataset.n, c.dataset.revision]));
  const draft = { answers: {}, held: {} };
  const alike = (x, y) => x.decision === y.decision && x.note === y.note && x.revision === y.revision;
  const hold = (list, x) => { if (!list.some((h) => alike(h, x))) list.push(x); };
  try {
    const got = JSON.parse(localStorage.getItem(key));
    if (got && typeof got === 'object') {
      const active = got.answers || {}, held = got.held || {};
      for (const n of new Set([...Object.keys(active), ...Object.keys(held)])) {
        const list = [];
        const live = active[n] && active[n].revision === rev.get(n);
        for (const h of [].concat(held[n] || [])) if (!live || !alike(h, active[n])) hold(list, h);
        if (live) draft.answers[n] = active[n]; else if (active[n]) hold(list, active[n]);
        if (!live && list.length === 1 && list[0].revision === rev.get(n)) draft.answers[n] = list.pop();
        if (list.length) draft.held[n] = list;
      }
    }
  } catch (e) { /* no storage: start empty */ }

  const out = box.querySelector('.fb-json textarea'), details = box.querySelector('.fb-json');
  const status = box.querySelector('.fb-status'), sum = box.querySelector('.fb-sum');

  const rows = new Map(cards.map((c) => [c, c.querySelector('.sd-held-row')])); // the row each held answer is drawn from
  // Take a held answer out of the list: recover makes it the active one, for the learning as it reads now, and sets an
  // active answer aside in its place, so recovering never loses one.
  function take(card, h, recover) {
    const n = card.dataset.n, list = draft.held[n].filter((x) => x !== h);
    if (recover) {
      if (draft.answers[n]) hold(list, draft.answers[n]);
      draft.answers[n] = { ...h, revision: rev.get(n) };
    }
    if (list.length) draft.held[n] = list; else delete draft.held[n];
    save(); show(card);
  }
  function show(card) {
    const n = card.dataset.n, a = draft.answers[n] || {};
    card.querySelectorAll('input[type=radio]').forEach((i) => { i.checked = i.value === a.decision; });
    card.querySelector('textarea').value = a.note || '';
    const list = draft.held[n] || [], held = card.querySelector('.sd-held');
    held.hidden = !list.length;
    held.replaceChildren(...list.map((h) => {
      const row = rows.get(card).cloneNode(true);
      const why = h.revision === rev.get(n) ? 'Another answer saved for this learning' : 'An answer saved for an earlier wording or status of this learning';
      row.querySelector('span').textContent = `${why} is set aside: ${WORDS[h.decision] || 'no answer'}${h.note ? `, note "${h.note}"` : ''}.`;
      row.querySelector('.sd-recover').addEventListener('click', () => take(card, h, true));
      row.querySelector('.sd-discard').addEventListener('click', () => take(card, h, false));
      return row;
    }));
  }
  function payload() {
    const entries = [];
    for (const card of cards) {
      const n = card.dataset.n, a = draft.answers[n];
      if (a && (a.decision || a.note)) entries.push({ n: Number(n), revision: a.revision, decision: a.decision || null, note: a.note || '' });
    }
    return { skill: 'ship-digest', schema: 1, page: data.page, period: data.period, entries, capturedAt: new Date().toISOString() };
  }
  function refresh() {
    const p = payload();
    out.value = JSON.stringify(p, null, 2);
    const t = p.entries.filter((e) => e.decision === 'ticket').length, x = p.entries.filter((e) => e.decision === 'not-needed').length;
    sum.textContent = `${p.entries.length} of ${cards.length} learnings answered: ${t} to ticket, ${x} not needed.`;
  }
  function save() { try { localStorage.setItem(key, JSON.stringify(draft)); } catch (e) { /* draft not kept */ } refresh(); }

  for (const card of cards) {
    const n = card.dataset.n, form = card.querySelector('form');
    form.addEventListener('submit', (e) => e.preventDefault());
    form.addEventListener('input', () => {
      const d = (form.querySelector('input[type=radio]:checked') || {}).value || null, note = form.querySelector('textarea').value;
      if (d || note) draft.answers[n] = { decision: d, note, revision: rev.get(n) }; else delete draft.answers[n];
      save();
    });
    show(card);
  }
  box.querySelector('.fb-copy').addEventListener('click', () => { refresh(); kitCopy(out, details, status); });
  kitClear(box.querySelector('.fb-clear'), () => {
    try { localStorage.removeItem(key); } catch (err) { /* nothing stored */ }
    draft.answers = {}; draft.held = {};
    cards.forEach(show);
    status.textContent = 'Cleared.';
    refresh();
  });
  refresh();
})();
