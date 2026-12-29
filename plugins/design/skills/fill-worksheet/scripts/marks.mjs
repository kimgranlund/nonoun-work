// What the page and scripts/reconcile.mjs must work out the same way: a field's options, its revision, what an answer
// to an assumption is called, and the fingerprint of the copied answers. This is their one home. build.mjs puts the functions into
// the page as window.fwMarks, so they are plain browser JavaScript with no imports. A change to the result of revisionOf() holds
// every saved draft, and a change to fingerprintOf() makes every earlier paste read as changed.

const hash = (t) => { let h = 0x811c9dc5; for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 0x01000193); } return (h >>> 0).toString(36); };

// The answers to an assumption. A kept one says what it was: nobody had decided it before.
export const KEPT = 'confirmed from a guess', CHANGED = 'changed', WRONG = 'wrong question';

// An assumption's options are its sentence, under the id "says", and its alternatives. A fact field never offers
// a seed, even if a spec built by other means carries one: the agent never drafts a fact.
export const optionsOf = (f) => f.kind === 'assumption' ? [
  { id: 'says', value: f.says },
  ...(f.alternatives || []),
] : [
  ...(f.candidates || []).map((o) => Object.assign({ type: 'candidate' }, o)),
  ...(f.kind === 'copy' ? f.seeds || [] : []).map((o) => Object.assign({ type: 'seed' }, o)),
];

// The spec's revision, else a hash of the kind, label and option ids and values, in a fixed order.
export const revisionOf = (f) => f.revision ||
  'h' + hash(JSON.stringify([f.kind, f.label, optionsOf(f).map((o) => JSON.stringify([o.type, o.id, o.value])).sort()]));

// What a saved choice on an assumption says, or null while it is no answer: a change with no text, a wrong question
// with no reason. "Don't know yet" is not one of these; it reads the same on every kind of field.
export const guessOf = (f, s) => {
  const o = optionsOf(f).find((x) => 'opt:' + x.id === s.choice);
  if (o) return { decision: o.id === 'says' ? KEPT : CHANGED, value: o.value, from: o.id };
  if (s.choice === 'own' && (s.text || '').trim()) return { decision: CHANGED, value: s.text, from: null };
  if (s.choice === 'wrong' && (s.reason || '').trim()) return { decision: WRONG, value: null, from: null, reason: s.reason };
  return null;
};

// "<number of entries>-<hash>" over the entries, the worksheet, the round and the overall block, whatever the order of
// the keys or the layout of the JSON. capturedAt is left out, so the same answers copied twice read the same. It finds
// an accident, such as a retyped value or a lost line; it is not a signature.
export const fingerprintOf = (p) => {
  const inOrder = (v) => (Array.isArray(v) ? v.map(inOrder) : v && typeof v === 'object' ? Object.keys(v).sort().map((k) => [k, inOrder(v[k])]) : v);
  return `${p.entries.length}-${hash(JSON.stringify(inOrder([p.worksheet, p.round, p.entries, p.overall])))}`;
};
