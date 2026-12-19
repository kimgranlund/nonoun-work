// node --test   The async.* rules as a worked model: controllable promises and a fake clock, no browser.
// Each scenario runs twice: with the ownership guard it passes; with a phase-only guard (apply while the phase reads
// pending) it fails on the named wrong outcome, the negative control the rules call for.
import { test } from 'node:test'
import assert from 'node:assert/strict'

const deferred = () => { let resolve, reject; const promise = new Promise((y, n) => { resolve = y; reject = n }); return { promise, resolve, reject } }
const flush = () => new Promise((r) => setImmediate(r))

function fakeClock() {
  let now = 0, seq = 0
  const timers = new Map()
  return {
    setTimeout: (fn, ms) => { timers.set(++seq, { at: now + ms, fn }); return seq },
    clearTimeout: (id) => { timers.delete(id) },
    advance(ms) {
      const end = now + ms
      for (;;) {
        const next = [...timers].filter(([, t]) => t.at <= end).sort((a, b) => a[1].at - b[1].at)[0]
        if (!next) break
        timers.delete(next[0]); now = next[1].at; next[1].fn()
      }
      now = end
    },
  }
}

/**
 * A surface that runs one async operation per slot ('save' fills result, 'restore' fills choice).
 * guard 'owner': an operation carries an identity bound to the target and options it started for, and applies
 * success, failure and cleanup only while it is still its slot's owner; a target or option change, a manual choice
 * or a close takes ownership away. Each confirmation owns its own expiry timer.
 * guard 'phase': the common bug, which applies anything that arrives while the slot's phase reads pending.
 */
function surface({ guard, clock, confirmFor = 3000 }) {
  const s = { target: null, options: null, open: true, busy: false, result: null, error: null, choice: null, confirmation: null, notes: [] }
  const owner = {}, phase = {}
  let feedback = null, seq = 0
  const key = () => JSON.stringify([s.target, s.options])
  const owns = (op) => guard === 'owner' ? owner[op.slot] === op && op.key === key() && s.open : phase[op.slot] === 'pending'
  const invalidate = (slot) => { owner[slot] = null; if (slot === 'save') s.busy = false }
  function confirm(text) {
    s.confirmation = text
    if (guard === 'owner') {
      const mine = { text }
      feedback = mine
      clock.setTimeout(() => { if (feedback === mine) { feedback = null; s.confirmation = null } }, confirmFor)
    } else clock.setTimeout(() => { if (phase.save === 'done') s.confirmation = null }, confirmFor)
  }
  async function begin(slot, work, apply) {
    const op = { id: ++seq, slot, key: key() }
    owner[slot] = op; phase[slot] = 'pending'
    if (slot === 'save') { s.busy = true; s.error = null }
    try {
      const value = await work
      if (!owns(op)) return
      apply(value); phase[slot] = 'done'
    } catch (e) {
      if (!owns(op)) return
      if (slot === 'save') s.error = e.message
      phase[slot] = 'failed'
    }
    if (slot === 'save') s.busy = false
  }
  return {
    state: s,
    select(target, options = s.options) { s.target = target; s.options = options; invalidate('save') },
    save(work) { return begin('save', work, (v) => { s.result = v; confirm(`saved ${v}`) }) },
    restore(work) { return begin('restore', work, (v) => { s.choice = v }) },
    choose(v) { invalidate('restore'); s.choice = v },
    note(text) { s.notes.push(text) },
    close() { s.open = false; invalidate('save'); invalidate('restore') },
  }
}

// A starts, the target changes, B starts; A settles while B is pending.
async function lateSuccess(guard) {
  const ui = surface({ guard, clock: fakeClock() }), a = deferred(), b = deferred()
  ui.select('x'); ui.save(a.promise)
  ui.select('y'); ui.save(b.promise)
  a.resolve('A'); await flush()
  assert.equal(ui.state.result, null, 'A committed its result over B')
  assert.equal(ui.state.busy, true, "A's cleanup cleared B's busy state")
  b.resolve('B'); await flush()
  assert.equal(ui.state.result, 'B', "B's result was dropped")
  assert.equal(ui.state.busy, false)
}

async function lateFailure(guard) {
  const ui = surface({ guard, clock: fakeClock() }), a = deferred(), b = deferred()
  ui.select('x'); ui.save(a.promise)
  ui.select('x', { size: 2 }); ui.save(b.promise)
  a.reject(new Error('A failed')); await flush()
  assert.equal(ui.state.error, null, "A's failure was shown while B runs")
  assert.equal(ui.state.busy, true, "A's cleanup cleared B's busy state")
  b.resolve('B'); await flush()
  assert.equal(ui.state.result, 'B', "B's result was dropped")
}

// A's confirmation expires at 3000 while B's, shown at 1000, lasts until 4000; a persistent note stays throughout.
async function feedbackLifetime(guard) {
  const clock = fakeClock(), ui = surface({ guard, clock }), a = deferred(), b = deferred()
  ui.note('offline: changes are kept locally')
  ui.select('x'); ui.save(a.promise); a.resolve('A'); await flush()
  assert.equal(ui.state.confirmation, 'saved A')
  clock.advance(1000)
  ui.select('y'); ui.save(b.promise); b.resolve('B'); await flush()
  assert.equal(ui.state.confirmation, 'saved B')
  clock.advance(2000)
  assert.equal(ui.state.confirmation, 'saved B', "A's expiry erased B's confirmation")
  assert.deepEqual(ui.state.notes, ['offline: changes are kept locally'])
  clock.advance(1000)
  assert.equal(ui.state.confirmation, null, "B's confirmation outlived its own expiry")
  assert.deepEqual(ui.state.notes, ['offline: changes are kept locally'], 'expiry cleared a persistent note')
}

// A saved preference arrives after the user chose by hand.
async function latePreference(guard) {
  const ui = surface({ guard, clock: fakeClock() }), saved = deferred()
  ui.select('x'); ui.restore(saved.promise)
  ui.choose('manual')
  saved.resolve('saved'); await flush()
  assert.equal(ui.state.choice, 'manual', 'the saved preference overwrote the newer manual choice')
}

test('async: A settling after B starts commits nothing; only B commits and clears busy', async () => {
  await lateSuccess('owner')
  await lateFailure('owner')
})

test("async: A's confirmation expiry keeps B's confirmation until its own expiry, and persistent notes", async () => {
  await feedbackLifetime('owner')
})

test('async: a saved preference delivered after a manual choice leaves the choice', async () => {
  await latePreference('owner')
})

test('async: retry after a current failure commits; a close during pending work drops the late result', async () => {
  const ui = surface({ guard: 'owner', clock: fakeClock() }), b = deferred(), c = deferred(), d = deferred()
  ui.select('x'); ui.save(b.promise); b.reject(new Error('B failed')); await flush()
  assert.equal(ui.state.error, 'B failed'); assert.equal(ui.state.busy, false)
  ui.save(c.promise); c.resolve('C'); await flush()
  assert.equal(ui.state.result, 'C'); assert.equal(ui.state.error, null)
  ui.save(d.promise); ui.close(); d.resolve('D'); await flush()
  assert.equal(ui.state.result, 'C', 'a result landed after close'); assert.equal(ui.state.busy, false)
})

test('async negative control: a phase-only guard fails each ownership scenario', async () => {
  await assert.rejects(lateSuccess('phase'), /A committed its result over B/)
  await assert.rejects(lateFailure('phase'), /A's failure was shown while B runs/)
  await assert.rejects(feedbackLifetime('phase'), /A's expiry erased B's confirmation/)
  await assert.rejects(latePreference('phase'), /the saved preference overwrote the newer manual choice/)
})
