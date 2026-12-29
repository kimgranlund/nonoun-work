// The in-page half of neighbours.mjs: reads the lengths of named parts as the page shows them. It runs after conditions.js.
//   uiGeometryNeighbours.read(pairs)   the two parts of each pair, or why a part is not there; throws when a selector names several
//   uiGeometryNeighbours.page()        every shown part, for the proposals: with its parent and the part it opens
// A part is { element, box: [left, top, width, height], corners: [[across, down] x 4, clockwise from the top left], text }.
// Its text is { left, right, baseline }: the ends of its lines, and the line its first line stands on; null without text.
// It reports numbers and decides nothing: every limit is in neighbours.mjs. Light DOM of the top document only.
;(() => {
  const round = (x) => Math.round(x * 100) / 100
  const shown = (el) => { const r = el.getBoundingClientRect(); return el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) && r.width > 0 && r.height > 0 }

  /** The corners as they are drawn: a share of the box in px, and all of them smaller when two do not fit on one side. */
  const corners = (el, r) => {
    const s = getComputedStyle(el), px = (v, side) => (v.endsWith('%') ? (parseFloat(v) / 100) * side : Number(v.replace('px', '')))
    const all = ['TopLeft', 'TopRight', 'BottomRight', 'BottomLeft'].map((c) => { const [x, y = x] = s[`border${c}Radius`].split(' '); return [px(x, r.width), px(y, r.height)] })
    if (all.flat().some(Number.isNaN)) throw new Error(`cannot read the corners of ${uiGeometryConditions.path(el)}: ${s.borderRadius}`)
    const [a, b, c, d] = all, fit = Math.min(1, r.width / (a[0] + b[0]), r.width / (c[0] + d[0]), r.height / (a[1] + d[1]), r.height / (b[1] + c[1]))
    return all.map((k) => k.map((v) => round(v * fit)))
  }

  /** From the top of a line of text to its baseline, measured on a line of its own in the same font, taken away at once. */
  const ascent = (el) => {
    const line = document.createElement('span'), foot = document.createElement('span'), s = getComputedStyle(el), range = document.createRange()
    line.style.cssText = 'all: initial !important'
    for (const p of ['font-family', 'font-size', 'font-weight', 'font-style', 'font-stretch']) line.style.setProperty(p, s.getPropertyValue(p), 'important')
    foot.style.cssText = 'all: initial !important; display: inline-block !important'
    line.append('x', foot); document.documentElement.append(line)
    range.selectNodeContents(line.firstChild)
    const down = foot.getBoundingClientRect().bottom - range.getBoundingClientRect().top
    line.remove()
    return down
  }
  const text = (el) => {
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), lines = []
    for (let n; (n = walk.nextNode());) if (n.data.trim() && shown(n.parentElement)) { const r = document.createRange(); r.selectNodeContents(n); for (const q of r.getClientRects()) lines.push([q, n.parentElement]) }
    if (!lines.length) return null
    const [first, owner] = lines[0]
    return { left: Math.min(...lines.map(([q]) => q.left)), right: Math.max(...lines.map(([q]) => q.right)), baseline: first.top + ascent(owner) }
  }
  const part = (el) => { const r = el.getBoundingClientRect(); return { box: [r.left, r.top, r.width, r.height].map(round), corners: corners(el, r), text: text(el) } }

  globalThis.uiGeometryNeighbours = {
    read: (pairs) => pairs.map((p) => p.parts.map((element) => {
      const found = document.querySelectorAll(element)
      if (found.length > 1) throw new Error(`"${element}" names ${found.length} elements; name one`)
      if (!found.length) return { why: `no element matches ${element}` }
      return shown(found[0]) ? { element, ...part(found[0]) } : { why: `${element} is not shown` }
    })),
    page() {
      const all = [...document.body.querySelectorAll('*')].filter(shown), at = (el) => all.indexOf(el)
      return all.map((el) => {
        return {
          element: uiGeometryConditions.path(el), up: at(el.parentElement), opens: at(document.getElementById(el.getAttribute('aria-controls') ?? el.getAttribute('popovertarget'))), control: el.matches('button, input, select, textarea'),
          ...part(el), ...([...el.childNodes].some((n) => n.nodeType === 3 && n.data.trim()) ? {} : { text: null }),
        }
      })
    },
  }
})()
