// The per-learning form of a ship digest page. Vanilla, no dependencies.
// The copy with a clipboard fallback and the two-press Clear come from the shared page kit
// (plugins/design/shared/page-kit/feedback.js), generated into the block at the top of the function by its sync
// script; the draft store, the held answers and the payload are this skill's own.
//
// scripts/build.mjs renders the forms and the actions as plain HTML; this module binds them. Each learning card
// (li.sd-learning) carries data-n and data-revision, a hash of what the learning says. The draft lives in localStorage
// under "ship-digest:<page id>" as { answers: { <n>: { decision, note, revision } }, held: { ... } }. An answer saved
// for another revision of its learning is held: not shown, counted or copied until the reader recovers it.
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
  try {
    const got = JSON.parse(localStorage.getItem(key));
    if (got && typeof got === 'object') {
      Object.assign(draft.held, got.held || {});
      for (const [n, a] of Object.entries(got.answers || {})) {
        if (rev.get(n) === a.revision) draft.answers[n] = a; else draft.held[n] = a;
      }
    }
  } catch (e) { /* no storage: start empty */ }

  const out = box.querySelector('.fb-json textarea'), details = box.querySelector('.fb-json');
  const status = box.querySelector('.fb-status'), sum = box.querySelector('.fb-sum');

  function show(card) {
    const n = card.dataset.n, a = draft.answers[n] || {}, h = draft.held[n];
    card.querySelectorAll('input[type=radio]').forEach((i) => { i.checked = i.value === a.decision; });
    card.querySelector('textarea').value = a.note || '';
    const held = card.querySelector('.sd-held');
    held.hidden = !(h && rev.get(n) !== h.revision);
    if (!held.hidden) held.querySelector('span').textContent = `An answer saved for an earlier wording of this learning is set aside: ${WORDS[h.decision] || 'no answer'}${h.note ? `, note "${h.note}"` : ''}.`;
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
    const held = card.querySelector('.sd-held');
    held.querySelector('.sd-recover').addEventListener('click', () => { draft.answers[n] = { ...draft.held[n], revision: rev.get(n) }; delete draft.held[n]; save(); show(card); });
    held.querySelector('.sd-discard').addEventListener('click', () => { delete draft.held[n]; save(); show(card); });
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
