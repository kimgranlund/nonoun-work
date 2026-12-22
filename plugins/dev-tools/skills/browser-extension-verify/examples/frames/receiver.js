// Generated copy of plugins/dev-tools/skills/chrome-extension/examples/frames/receiver.js. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// Synthetic receiver for replies from the embedding host. RECEIVER_CONFIG.mode picks the implementation:
//   parent-only  trusts window.parent: the defect, right for a direct child, wrong under an intermediate frame
//   explicit     trusts the one window this fixture declares (expected: 'parent' or 'parent.parent'), never "any ancestor"
// Either way a message must also come from the exact host origin, have the reply shape, name a pending request,
// and arrive before dismissal; a valid reply is consumed once. Every delivered message is logged with its decision.
(() => {
  const cfg = window.RECEIVER_CONFIG
  const expected = cfg.mode === 'explicit' && cfg.expected === 'parent.parent' ? window.parent.parent : window.parent
  const pending = new Map(), consumed = new Set(), dismissed = new Set(), log = []
  let seq = 0
  const status = (text) => { const el = document.getElementById('status'); if (el) el.textContent = text }
  function check(ev) {
    if (ev.source !== expected) return 'sender'
    if (ev.origin !== cfg.hostOrigin) return 'origin'
    const d = ev.data
    if (!d || typeof d !== 'object' || typeof d.type !== 'string') return 'shape'
    if (d.type === 'init') return typeof d.theme === 'string' ? '' : 'shape'
    if (d.type !== 'reply' || typeof d.id !== 'string' || typeof d.ok !== 'boolean') return 'shape'
    // The result field must match the branch before the id is consumed: a string value on success, a string error on failure.
    if (typeof (d.ok ? d.value : d.error) !== 'string') return 'shape'
    if (consumed.has(d.id)) return 'replay'
    if (dismissed.has(d.id)) return 'after dismissal'
    if (!pending.has(d.id)) return 'unknown id'
    return ''
  }
  function onMessage(ev) {
    const reason = check(ev), d = ev.data
    log.push({ type: d && d.type, id: d && d.id, decision: reason ? 'rejected' : 'accepted', reason })
    if (reason) return
    if (d.type === 'init') { document.documentElement.dataset.theme = d.theme; return }
    pending.delete(d.id)
    consumed.add(d.id)
    status(d.ok ? `picked ${d.value}` : d.error)
  }
  addEventListener('message', onMessage)
  const up = (payload) => window.parent.postMessage(payload, cfg.parentOrigin)
  window.receiver = {
    log, pending,
    request(op) { const id = `req-${++seq}`; pending.set(id, op); status(`waiting for ${id}`); up({ type: 'request', id, op }); return id },
    dismiss() { for (const id of pending.keys()) dismissed.add(id); pending.clear(); status('dismissed'); up({ type: 'dismissed' }) },
    resize(height) { up({ type: 'resize', height }) },
    stop() { removeEventListener('message', onMessage) },
  }
  addEventListener('DOMContentLoaded', () => document.getElementById('act').addEventListener('click', () => window.receiver.request('pick')))
  // The app owns Escape while it has focus: it dismisses and the host returns focus to its opener.
  addEventListener('keydown', (e) => { if (e.key === 'Escape') { e.preventDefault(); window.receiver.dismiss() } })
  up({ type: 'ready' })
})()
