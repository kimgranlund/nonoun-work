// Feedback capture for a worksheet page. Vanilla, no dependencies.
// The copy with a clipboard fallback and the two-press Clear come from the shared page kit
// (plugins/design/shared/page-kit/feedback.js), generated into the block at the top of the function by its sync
// script; the draft, the overall block, the payload and the preview are this skill's own.
//
// window.fwFeedback({ root, key, worksheet, round, entries, summary, onClear }) keeps one draft in localStorage under
// `key` ({ fields: {}, held: {}, records: {}, overall: { next, note } }), appends "Send feedback" at the end of `root`,
// and returns { draft, save, refresh, payload }. The page writes its answers into draft.fields and draft.records and
// calls save(); entries() turns the draft into the JSON's entries, and summary(payload) gives the line above the form.
// The payload ends with a fingerprint (window.fwMarks, from scripts/marks.mjs), so a paste changed on its way is noticed.
// draft.held keeps answers saved for another revision of a field (worksheet.js moves them there): saved with the
// draft, never in the JSON, and gone on Clear.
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
  const NEXT = [
    ['apply', 'Apply what was approved'],
    ['draft', 'Draft more for the flagged fields'],
    ['ask', 'Ask the rest in chat'],
    ['review', 'Review the approved copy'],
  ];
  const blank = () => ({ fields: {}, held: {}, records: {}, overall: { next: null, note: '' } });
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };

  window.fwFeedback = function ({ root, key, worksheet, round, entries, summary, onClear }) {
    const draft = blank();
    try {
      const got = JSON.parse(localStorage.getItem(key));
      if (got && typeof got === 'object') {
        Object.assign(draft.fields, got.fields || {}); Object.assign(draft.held, got.held || {}); Object.assign(draft.records, got.records || {});
        Object.assign(draft.overall, got.overall || {});
      }
    } catch (e) { /* no storage: start empty */ }

    const box = el('section', 'fb-overall');
    box.setAttribute('aria-labelledby', 'fb-overall-h');
    const h = el('h2', null, 'Send feedback'); h.id = 'fb-overall-h';
    const sum = el('p', 'fb-sum'); sum.setAttribute('aria-live', 'polite');
    const form = el('form', 'fb'); form.setAttribute('aria-label', 'Overall feedback');
    const nextRow = el('div', 'fb-row'), nextL = el('span', 'fb-l', 'Next'), nextSet = el('div', 'fb-set');
    nextSet.setAttribute('role', 'radiogroup'); nextSet.setAttribute('aria-label', 'What next');
    for (const [k, l] of NEXT) {
      const lab = el('label', 'fb-pill'), i = el('input'), s = el('span', null, l);
      i.type = 'radio'; i.name = 'fb-next'; i.value = k; i.checked = draft.overall.next === k;
      lab.append(i, s); nextSet.append(lab);
    }
    nextRow.append(nextL, nextSet);
    const noteRow = el('div', 'fb-row'), noteL = el('label', 'fb-l', 'Overall'), note = el('textarea');
    noteL.htmlFor = note.id = 'fb-overall-note'; note.rows = 3; note.value = draft.overall.note || '';
    note.placeholder = 'What to do with the open fields, what is missing, questions';
    noteRow.append(noteL, note);
    form.append(nextRow, noteRow);
    const actions = el('div', 'fb-actions');
    const copy = el('button', 'fb-copy', 'Copy feedback JSON'), clear = el('button', 'fb-clear', 'Clear');
    copy.type = clear.type = 'button';
    const status = el('span', 'fb-status'); status.setAttribute('role', 'status');
    actions.append(copy, clear, status);
    const details = el('details', 'fb-json'), summ = el('summary', null, 'Preview the JSON'), out = el('textarea');
    out.readOnly = true; out.rows = 10; out.setAttribute('aria-label', 'Feedback JSON');
    details.append(summ, out);
    box.append(h, sum, form, actions, details);
    root.appendChild(box);

    form.addEventListener('submit', (e) => e.preventDefault());
    form.addEventListener('input', () => {
      draft.overall.next = (form.querySelector('[name="fb-next"]:checked') || {}).value || null;
      draft.overall.note = note.value; save();
    });

    function payload() {
      const p = {
        skill: 'fill-worksheet', schema: 1, worksheet, round,
        entries: entries(),
        overall: { next: draft.overall.next || null, note: draft.overall.note || '' },
        capturedAt: new Date().toISOString(),
      };
      p.fingerprint = window.fwMarks.fingerprintOf(p);
      return p;
    }
    function refresh() { const p = payload(); out.value = JSON.stringify(p, null, 2); sum.textContent = summary(p); }
    function save() { try { localStorage.setItem(key, JSON.stringify(draft)); } catch (e) { /* draft not kept */ } refresh(); }

    copy.addEventListener('click', () => { refresh(); kitCopy(out, details, status); });
    kitClear(clear, () => {
      try { localStorage.removeItem(key); } catch (err) { /* nothing stored */ }
      const b = blank(); draft.fields = b.fields; draft.held = b.held; draft.records = b.records; draft.overall = b.overall;
      form.querySelectorAll('input').forEach((i) => { i.checked = false; }); note.value = '';
      status.textContent = 'Cleared.';
      if (onClear) onClear();
      refresh();
    });
    return { draft, save, refresh, payload };
  };
})();
