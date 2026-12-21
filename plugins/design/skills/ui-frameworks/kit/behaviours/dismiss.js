// @ts-check
/**
 * dismiss: tells a component when the user wants an open layer, such as a menu, closed.
 * A behaviour: it imports nothing, takes a root and options, and returns its cleanup (D12).
 *
 * Rules: docs/specs/foundation.md, B11 to B13.
 *
 * It calls `onDismiss(reason)` and closes nothing itself. The reasons:
 * - "escape": Escape was pressed inside the root. The event goes no further, so a layer around this one
 *   stays open (ui-interaction-dev, overlay.escape-innermost). One physical press closes one layer: the
 *   repeats a held key sends after it are consumed wherever focus went, until the key comes up.
 * - "outside": a pointer went down outside the root.
 * - "focus": focus moved from the root to somewhere outside it, as Tab does.
 *
 * An element in `ignore`, such as the button that opened a menu, is not outside for the pointer: a press on
 * it reaches the component as a click, which can then close the layer itself. Focus that moves to it without
 * a press does count as leaving. The behaviour writes no attribute.
 *
 * @param {HTMLElement} root
 * @param {{
 *   onDismiss: (reason: 'escape' | 'outside' | 'focus', event: Event) => void,
 *   active?: () => boolean,
 *   ignore?: () => (Element | null | undefined)[],
 * }} options  `active` says whether the layer is open; it is read at each event.
 * @returns {() => void}
 */
export function dismiss(root, options) {
  const off = new AbortController();
  const listen = { signal: off.signal };
  const active = () => options.active?.() ?? true;
  /** @param {EventTarget | null} node */
  const ignored = (node) => node instanceof Node && (options.ignore?.() ?? []).some((el) => el?.contains(node));
  /** A pointer is down on an ignored element, so the focus it moves is not focus leaving. */
  let pressing = false;

  root.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape' || !active()) return;
    event.preventDefault();
    event.stopPropagation();
    if (event.repeat) return; // the press was another layer's
    spend(root.ownerDocument);
    options.onDismiss('escape', event);
  }, listen);

  root.ownerDocument.addEventListener('pointerdown', (event) => {
    if (!active() || (event.target instanceof Node && root.contains(event.target))) return;
    if (ignored(event.target)) { pressing = true; setTimeout(() => { pressing = false; }); return; }
    options.onDismiss('outside', event);
  }, { ...listen, capture: true });

  root.addEventListener('focusout', (event) => {
    const to = event.relatedTarget;
    if (!active() || !(to instanceof Node) || root.contains(to) || (pressing && ignored(to))) return;
    options.onDismiss('focus', event);
  }, listen);

  return () => off.abort();
}

/**
 * This press of Escape has closed a layer, so the rest of it closes nothing. Closing moves focus out of the root,
 * and may run the behaviour's cleanup, so this listens on the document and ends by itself: at the keyup, or at the
 * next press when the keyup went to another window. A repeat is prevented too, because a native dialog closes on it.
 * @param {Document} doc
 */
function spend(doc) {
  const over = new AbortController();
  doc.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape') return;
    if (!event.repeat) return over.abort();
    event.preventDefault();
    event.stopImmediatePropagation();
  }, { signal: over.signal, capture: true });
  doc.addEventListener('keyup', (event) => { if (event.key === 'Escape') over.abort(); }, { signal: over.signal, capture: true });
}
