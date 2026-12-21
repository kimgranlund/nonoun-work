// Browser collector: measures rendered components and returns lengths.json for fit.mjs.
// Evaluate this file in the page (a browser tool's JavaScript runner, or the DevTools console), then:
//   uiGeometryCollect([
//     { id: 'button', kind: 'control', selector: '.btn-primary' },
//     { id: 'input', kind: 'control', selector: 'input[type=text]' },
//     { id: 'menu', kind: 'frame', selector: '[role=menu]', item: '[role=menuitem]' },
//     { id: 'tabs', kind: 'host', selector: '[role=tablist]', item: '[role=tab]' },
//     { id: 'card', kind: 'card', selector: '.card' },
//     { id: 'page', kind: 'layout', selector: 'main .grid' },
//     { id: 'checkbox', kind: 'mark', selector: 'input[type=checkbox]' },
//   ], { source: 'my-app' })
// Kinds: control, group (a row of controls: its gap), frame (+ item), host (a segmented control or tab list, + item),
// card, layout, mark. List one control per size (sm, default, lg): fit.mjs reads sizes as densities.
// Paddings include the border, because the system measures depth from the outer edge (d − b is inside),
// and each padding records the border it includes, so the fit never has to guess.
// The label inset comes from the side a label ends on, not from the left: a side that ends on an icon pads I, not 2I.
// The side is read from where the text and the icons sit, in the control's own direction; when neither side is known to
// end on text, no label inset is returned and `limits` says why. A spec may name the edge instead:
//   edge: 'text-start' | 'text-end' (a label inset) | 'icon-start' | 'icon-end' (the inset I itself) | 'none'
// A radius is one number: the top-left corner's smaller axis, percentages taken of the element's own border box and
// overlapping corners scaled down as the browser does. Unequal axes are kept as `axes: [x, y]` and named in `limits`.
// Radii carry the corner `shape`, and a host or frame depth how its border is painted: `paint` separate, continuous or unknown.
// Returns { source, n, lengths, missing, limits }. List the primary control first: ties in fit.mjs go to the first listed.
;(function () {
  const num = (v) => parseFloat(v) || 0
  const round = (v) => Math.round(v * 100) / 100
  const clear = (c) => c === 'transparent' || /^rgba\(.*,\s*0\)$/.test(c) || /\/\s*0\)$/.test(c)
  const solid = (c) => /^rgb\(/.test(c)
  // The same resolver is in observe.js: each file is evaluated on its own.
  /** The rendered axes [x, y] of the top-left corner, or null when the computed value is not in px or %. */
  const corner = (cs, box) => {
    const part = (v, side) => (/^[\d.e+-]+px$/.test(v) || v === '0' ? parseFloat(v) : /^[\d.e+-]+%$/.test(v) ? (parseFloat(v) / 100) * side : NaN)
    const [x, y = x] = (cs.borderTopLeftRadius || '0px').trim().split(/\s+(?![^(]*\))/), rx = part(x, box.width), ry = part(y, box.height)
    if (Number.isNaN(rx) || Number.isNaN(ry)) return null
    const fit = Math.min(1, rx > 0 ? box.width / 2 / rx : 1, ry > 0 ? box.height / 2 / ry : 1)
    return [rx * fit, ry * fit]
  }
  /** How a border meets the fill inside it. */
  const borderPaint = (cs) => {
    const sides = ['Top', 'Right', 'Bottom', 'Left'].map((s) => [cs[`border${s}Width`], cs[`border${s}Style`], cs[`border${s}Color`]].join('|'))
    const line = cs.borderTopColor, fill = cs.backgroundColor, clip = cs.backgroundClip.split(',').pop().trim()
    if (new Set(sides).size > 1 || cs.borderTopStyle !== 'solid' || (cs.borderImageSource && cs.borderImageSource !== 'none')) return 'unknown'
    if (clear(line)) return clear(fill) || cs.backgroundImage !== 'none' ? 'unknown' : clip === 'border-box' ? 'continuous' : 'separate'
    if (!solid(line) || cs.backgroundImage !== 'none') return 'unknown'
    return clear(fill) ? 'separate' : !solid(fill) ? 'unknown' : line === fill ? 'continuous' : 'separate'
  }
  const FIELD = 'input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color]):not([type=image]):not([type=file]):not([type=hidden]), select, textarea'
  /** Which side of a control ends on its label: { side: 'start' | 'end' } or { why }. */
  const textEdge = (el, cs, iconSel) => {
    if (el.matches(FIELD)) return { side: 'start' }
    if (cs.writingMode && !cs.writingMode.startsWith('horizontal')) return { why: 'the control is set vertically' }
    const texts = [], marks = [], icons = [...el.querySelectorAll(iconSel)], inIcon = (e) => icons.some((i) => i.contains(e))
    const seen = (e) => {
      for (let x = e; x && x !== el; x = x.parentElement) { const c = getComputedStyle(x), b = x.getBoundingClientRect(); if (c.visibility === 'hidden' || c.opacity === '0' || (c.position === 'absolute' && b.width <= 1.5 && b.height <= 1.5)) return false }
      return true
    }
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)
    while (walk.nextNode()) {
      const t = walk.currentNode, at = t.parentElement
      if (!t.data.trim() || inIcon(at) || !seen(at) || at.closest('select, textarea')) continue
      const r = document.createRange(); r.selectNodeContents(t); const b = r.getBoundingClientRect(); if (b.width > 0) texts.push(b)
    }
    for (const e of el.querySelectorAll('*')) {
      const b = e.getBoundingClientRect(); if (!(b.width > 0 && b.height > 0) || !seen(e)) continue
      if (e.matches(FIELD)) texts.push(b)
      else if (icons.includes(e) || (!inIcon(e) && !e.childElementCount && !e.textContent.trim() && !e.closest('select'))) marks.push(b)
    }
    if (!texts.length) return { why: 'no visible label' }
    const L = Math.min(...texts.map((b) => b.left)), R = Math.max(...texts.map((b) => b.right)), rtl = cs.direction === 'rtl'
    // Generated content has no box to measure, so a side that carries some is not known to end on text.
    const drawn = (which) => { const p = getComputedStyle(el, which); return p.content && !['none', 'normal'].includes(p.content) && p.display !== 'none' && !['absolute', 'fixed'].includes(p.position) && (p.content !== '""' || num(p.width) > 0) }
    const left = !marks.some((b) => b.left < L - 0.5), right = !marks.some((b) => b.right > R + 0.5)
    if ((rtl ? right : left) && !drawn('::before')) return { side: 'start' }
    if ((rtl ? left : right) && !drawn('::after')) return { side: 'end' }
    return { why: 'neither side is known to end on the label' }
  }
  function collect(spec, opts = {}) {
    const lengths = [], missing = [], limits = []
    let n = opts.n
    const put = (comp, role, px, border, more) => { if (px > 0 || role.endsWith('gap')) lengths.push({ id: `${comp}.${role}`, component: comp, role, px: round(px), ...(border === undefined ? {} : { border: round(border) }), ...more }) }
    const limit = (id, why) => limits.push({ id, why })
    /** put() arguments for a radius: the scalar, no border, then its shape and any unequal axes. */
    const radius = (id, cs, box) => {
      const at = corner(cs, box)
      if (!at) { limit(id, `the corner radius ${cs.borderTopLeftRadius} is not in px or %, so it was not measured`); return [0] }
      // An engine without corner-shape draws every corner round.
      const [x, y] = at.map(round), shape = cs.cornerTopLeftShape?.replace(/^superellipse\(1\)$/, 'round') ?? 'round', uneven = Math.abs(x - y) > 0.01
      if (uneven) limit(id, `the corner axes are ${x} × ${y}px; px gives the smaller, and one radius cannot describe this shape`)
      return [Math.min(x, y), undefined, { shape, ...(uneven ? { axes: [x, y] } : {}) }]
    }
    for (const s of spec) {
      const el = document.querySelector(s.selector)
      if (!el) { missing.push(s.id); continue }
      const cs = getComputedStyle(el), box = el.getBoundingClientRect()
      const bL = num(cs.borderLeftWidth), bT = num(cs.borderTopWidth)
      const padL = num(cs.paddingLeft) + bL, padT = num(cs.paddingTop) + bT
      const gap = num(cs.columnGap) || num(cs.rowGap) || num(cs.gap)
      if (s.kind === 'control') {
        if (n === undefined) n = num(cs.fontSize)
        put(s.id, 'height', box.height)
        const iconSel = s.icon || 'svg, img, [class*="icon"]', edge = s.edge ? { side: s.edge.split('-')[1], icon: s.edge.startsWith('icon') } : textEdge(el, cs, iconSel)
        if (edge.side) {
          const b = num(cs[edge.side === 'start' ? 'borderInlineStartWidth' : 'borderInlineEndWidth'])
          const depth = num(cs[edge.side === 'start' ? 'paddingInlineStart' : 'paddingInlineEnd']) + b
          if (edge.icon) put(s.id, 'inset', depth, b, { edge: `icon-${edge.side}` })
          else put(s.id, 'label-inset', depth, b, { edge: `text-${edge.side}` })
        } else if (edge.why) limit(`${s.id}.label-inset`, `not measured, ${edge.why}`)
        put(s.id, 'radius', ...radius(`${s.id}.radius`, cs, box))
        const icon = el.querySelector(iconSel)
        if (icon) put(s.id, 'icon', icon.getBoundingClientRect().height)
      } else if (s.kind === 'group') {
        put(s.id, 'control-gap', gap)
      } else if (s.kind === 'frame') {
        put(s.id, 'frame-depth', padT, bT, bT > 0 ? { paint: borderPaint(cs) } : undefined)
        put(s.id, 'frame-radius', ...radius(`${s.id}.frame-radius`, cs, box))
        const item = s.item ? el.querySelector(s.item) : el.firstElementChild
        if (item) {
          const ics = getComputedStyle(item), ib = item.getBoundingClientRect()
          put(s.id, 'row', ib.height)
          put(s.id, 'row-radius', ...radius(`${s.id}.row-radius`, ics, ib))
          put(s.id, 'item-inset', num(ics.paddingLeft))
          const next = item.nextElementSibling
          if (next) put(s.id, 'row-gap', Math.max(0, next.getBoundingClientRect().top - ib.bottom))
        }
      } else if (s.kind === 'host') {
        put(s.id, 'host-height', box.height)
        put(s.id, 'host-depth', padT, bT, bT > 0 ? { paint: borderPaint(cs) } : undefined)
        put(s.id, 'host-radius', ...radius(`${s.id}.host-radius`, cs, box))
        const item = s.item ? el.querySelector(s.item) : el.firstElementChild
        if (item) {
          const ics = getComputedStyle(item), ib = item.getBoundingClientRect()
          put(s.id, 'segment', ib.height)
          put(s.id, 'segment-radius', ...radius(`${s.id}.segment-radius`, ics, ib))
        }
      } else if (s.kind === 'card') {
        put(s.id, 'card-depth', padT, bT)
        put(s.id, 'card-radius', ...radius(`${s.id}.card-radius`, cs, box))
        if (gap) put(s.id, 'card-gap', gap)
      } else if (s.kind === 'layout') {
        put(s.id, 'gutter', gap)
        put(s.id, 'margin', padL)
      } else if (s.kind === 'mark') {
        put(s.id, 'mark', box.height)
      }
    }
    return { source: opts.source ?? location.href, n: n ?? num(getComputedStyle(document.documentElement).fontSize), lengths, missing, limits }
  }
  window.uiGeometryCollect = collect
  return 'uiGeometryCollect ready'
})()
