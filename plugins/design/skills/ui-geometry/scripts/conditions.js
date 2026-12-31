// The in-page half of conditions.mjs: changes one thing on the open page and reads what the page then has.
//   uiGeometryConditions.arrive()              what the page shows after it opened: title, h1, a password field, how much text
//   uiGeometryConditions.prepare(container, scan) remembers the text sizes, the labels and the container of the normal page
//   uiGeometryConditions.set(name, value)      narrow-container in px, large-text and long-labels in percent; returns what
//                                              read() must then find, or null when the page has nothing to change
//   uiGeometryConditions.read(selectors)       { had, facts, named }: the sizes the page has, the lengths the rules in
//                                              conditions.mjs judge, and which element each selector names
// It reports numbers and decides nothing: every limit is in conditions.mjs. Light DOM of the top document only.
;(() => {
  const CONTROLS = 'a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [role=link], [role=tab], [role=checkbox], [role=radio], [role=switch], [role=menuitem], [role=option], [role=slider], [role=combobox]'
  const LABELS = `${CONTROLS}, label, legend, th`, VALUES = 'input[type=submit], input[type=button], input[type=reset]'
  const all = () => [document.documentElement, ...document.body.querySelectorAll('*'), document.body]
  const css = (el, part) => getComputedStyle(el, part), size = (el) => parseFloat(css(el).fontSize)
  const shown = (el) => el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) && !el.closest('[inert]')
  const texts = (el) => [...el.childNodes].filter((n) => n.nodeType === 3 && n.data.trim())
  const lines = (el) => texts(el).flatMap((n) => { const r = document.createRange(); r.selectNodeContents(n); return [...r.getClientRects()] }).filter((r) => r.width)
  const round = (x) => Math.round(x * 100) / 100
  const paths = new Map() // an element keeps its first name, so a fault can be followed from size to size
  let was = null

  /** A selector for one element: its id when that is unique, else its place under the nearest ancestor that has one. */
  const path = (el) => { if (!paths.has(el)) paths.set(el, find(el)); return paths.get(el) }
  const find = (el) => {
    if (el.id && document.querySelectorAll(`#${CSS.escape(el.id)}`).length === 1) return `#${CSS.escape(el.id)}`
    const tag = el.localName, up = el.parentElement
    if (!up || el === document.body) return tag
    const same = [...up.children].filter((c) => c.localName === tag)
    return `${path(up)} > ${CSS.escape(tag)}${same.length > 1 ? `:nth-of-type(${same.indexOf(el) + 1})` : ''}`
  }

  // The window scrolls as html says, or as body says when html says nothing; body then has no scrolling of its own.
  const scroller = () => document.scrollingElement ?? document.documentElement
  const windowOverflow = () => {
    const html = css(document.documentElement), of = html.overflowX === 'visible' && html.overflowY === 'visible' ? document.body : document.documentElement
    return { of, overflowX: css(of).overflowX, overflowY: css(of).overflowY }
  }
  const still = (overflow) => overflow === 'hidden' || overflow === 'clip'
  const holder = (el) => (['absolute', 'fixed'].includes(css(el).position) ? el.offsetParent : el.parentElement)

  /**
   * Follows a box outwards through everything that cuts or scrolls it. `paint` is what shows of it at rest, `lost` what no
   * scrolling brings back, `reached` whether its middle can be brought into view, `by` the first box in the way.
   * Null when a box of 1px or less holds it: hidden on purpose. `from` is the first box that can cut it: el itself for
   * the text in it, and what holds el for its own box.
   */
  const trace = (from, box, stop) => {
    const axis = (lo, hi) => ({ paint: [lo, hi], first: lo, last: hi, mid: [(lo + hi) / 2, (lo + hi) / 2], lost: 0 })
    const X = axis(box.left, box.right), Y = axis(box.top, box.bottom)
    let by = null, reached = true
    // One box in the way, on one axis: it shows lo to hi, and scrolling moves what it holds by `back` or by `on`.
    const limit = (a, lo, hi, back, on, who) => {
      const cut = (v) => Math.min(hi, Math.max(lo, v)), before = a.lost
      a.first += back; a.last -= on; a.mid = [Math.max(lo, a.mid[0] - on), Math.min(hi, a.mid[1] + back)]
      a.lost += Math.max(0, lo - a.first) + Math.max(0, a.last - hi)
      a.first = cut(a.first); a.last = cut(a.last)
      if (a.mid[0] > a.mid[1]) reached = false
      if (a.lost > before) by ??= who
    }
    const within = (who, s, left, top) => {
      const rtl = css(who).direction === 'rtl', isWindow = who === scroller()
      for (const [a, over, lo, room, whole, at, mirrored] of [[X, s.overflowX, left, who.clientWidth, who.scrollWidth, who.scrollLeft, rtl], [Y, s.overflowY, top, who.clientHeight, who.scrollHeight, who.scrollTop]]) {
        if (over === 'visible' && !isWindow) continue
        if (room <= 1) return false
        const scrolls = !still(over), more = scrolls ? whole - room : 0, back = scrolls ? (mirrored ? more + at : at) : 0
        if (!isWindow || !scrolls) a.paint = [Math.max(lo, a.paint[0]), Math.min(lo + room, a.paint[1])]
        limit(a, lo, lo + room, back, more - back, who)
      }
      return true
    }
    const root = windowOverflow(), html = document.documentElement
    let up = from
    for (; up && up !== stop && up !== html; up = holder(up)) {
      if (root.of === up || css(up).display === 'inline') continue
      const r = up.getBoundingClientRect()
      if (!within(up, css(up), r.left + up.clientLeft, r.top + up.clientTop)) return null
    }
    const fixed = !up
    if (!stop) within(scroller(), fixed ? { overflowX: 'hidden', overflowY: 'hidden' } : root, 0, 0)
    const width = X.paint[1] - X.paint[0], height = Y.paint[1] - Y.paint[0]
    return { fixed, reached, by: by === scroller() ? 'the window' : by && path(by), lost: { x: X.lost, y: Y.lost }, paint: width > 0 && height > 0 ? [round(X.paint[0]), round(Y.paint[0]), round(width), round(height)] : null }
  }

  /** What sticks out sideways of the window or of the container: the outermost elements, not what is inside them. */
  const sideways = (box) => {
    const el = box ?? scroller(), over = (box ? css(box) : windowOverflow()).overflowX, r = box?.getBoundingClientRect()
    const lo = box ? r.left + box.clientLeft : -scrollX, hi = lo + el.clientWidth, rtl = css(el).direction === 'rtl', out = []
    const past = (from, rect) => { const t = trace(from, rect, box); return t?.paint && !t.fixed ? (rtl ? lo - t.paint[0] : t.paint[0] + t.paint[2] - hi) : 0 }
    const visit = (x) => { const by = Math.max(past(holder(x), x.getBoundingClientRect()), ...lines(x).map((q) => past(x, q))); if (by > 0.5) out.push({ element: path(x), by: round(by) }); else [...x.children].forEach(visit) }
    ;[...(box ?? document.documentElement).children].forEach(visit)
    return { can: !still(over), room: el.clientWidth, width: el.scrollWidth, root: box ? path(box) : 'html', out }
  }

  const textFacts = () => all().filter((el) => shown(el) && lines(el).length).flatMap((el) => {
    const T = lines(el).map((r) => ({ r, t: trace(el, r) }))
    if (T.some(({ t }) => !t)) return []
    const cut = T.map(({ r, t }) => ({ x: Math.min(r.width, t.lost.x), y: Math.min(r.height, t.lost.y), whole: t.lost.x >= r.width - 1 || t.lost.y >= r.height - 1, by: t.by }))
    let dots = false
    for (let p = el; p && !dots; p = p.parentElement) dots = css(p).textOverflow === 'ellipsis'
    return [{ element: path(el), size: size(el), x: round(Math.max(...cut.map((c) => c.x))), y: round(Math.max(...cut.map((c) => c.y))), seen: cut.some((c) => !c.whole), by: cut.find((c) => c.by)?.by ?? null, ellipsis: dots }]
  })

  /** The area a finger can hit: the box, its own ::before and ::after, and the label of a checkbox or radio. */
  const touch = (el, r) => {
    let box = [r.left, r.top, r.right, r.bottom]
    const add = (l, t, w, h) => { box = [Math.min(box[0], l), Math.min(box[1], t), Math.max(box[2], l + w), Math.max(box[3], t + h)] }
    if (css(el).position !== 'static') for (const part of ['::before', '::after']) {
      const s = css(el, part)
      if (s.content !== 'none' && s.position === 'absolute' && s.pointerEvents !== 'none') add(r.left + el.clientLeft + parseFloat(s.left), r.top + el.clientTop + parseFloat(s.top), parseFloat(s.width), parseFloat(s.height))
    }
    if (el.matches('[type=checkbox], [type=radio]')) for (const l of el.labels) { const q = l.getBoundingClientRect(); add(q.left, q.top, q.width, q.height) }
    return [box[0], box[1], box[2] - box[0], box[3] - box[1]].map(round)
  }
  const controlFacts = () => [...document.querySelectorAll(CONTROLS)].filter(shown).flatMap((el) => {
    const r = el.getBoundingClientRect(), t = r.width && r.height ? trace(holder(el), r) : null
    if (!t) return []
    const whole = t.paint && t.paint[2] > r.width - 1 && t.paint[3] > r.height - 1 // partly scrolled away: no area to compare
    let layer = '', inside = []
    for (let p = el; p && !layer; p = p.parentElement) if (['fixed', 'sticky'].includes(css(p).position)) layer = path(p)
    for (let p = el.parentElement?.closest(CONTROLS); p; p = p.parentElement?.closest(CONTROLS)) inside.push(path(p))
    const own = [...[...el.getClientRects()].map((q) => trace(holder(el), q)), ...[el, ...el.querySelectorAll('*')].filter(shown).flatMap((x) => lines(x).map((q) => trace(x, q)))]
    return [{
      element: path(el), name: (el.getAttribute('aria-label') || el.textContent || el.value || '').trim().replace(/\s+/g, ' ').slice(0, 30), layer, inside,
      rects: own.map((q) => q?.paint).filter(Boolean), box: [r.left, r.top, r.width, r.height].map(round), touch: whole ? touch(el, r) : null, reached: t.reached, by: t.by,
      field: el.matches('input, textarea, select'), inText: css(el).display === 'inline' && texts(el.parentElement).length > 0,
    }]
  })

  /** The size most of the visible text has, by characters. */
  const mostRead = () => {
    const n = new Map()
    for (const el of all()) if (texts(el).length && shown(el)) n.set(size(el), (n.get(size(el)) ?? 0) + texts(el).reduce((a, t) => a + t.data.trim().length, 0))
    return [...n].sort((a, b) => b[1] - a[1])[0]?.[0] ?? null
  }
  /** The label with its words repeated up to the wanted length; the spaces around it stay. */
  const longer = ({ text }, percent) => {
    const words = text.trim(), long = `${words} `.repeat(Math.ceil(percent / 100)).slice(0, Math.round((words.length * percent) / 100))
    return text.replace(words, () => long)
  }

  // Read once, before resizing. An opaque import must not hide its siblings.
  const media = () => {
    const queries = new Set(), unreadable = new Set(), seen = new Set()
    const visit = (owner) => {
      if (owner.media?.mediaText) queries.add(owner.media.mediaText)
      if (owner instanceof CSSImportRule) {
        if (owner.styleSheet) visit(owner.styleSheet)
        else unreadable.add(owner.href)
        return
      }
      if (seen.has(owner)) return
      seen.add(owner)
      let rules
      try { rules = owner.cssRules } catch { unreadable.add(owner.href || 'inline style sheet'); return }
      if (rules) for (const rule of rules) visit(rule)
    }
    for (const sheet of [...document.styleSheets, ...document.adoptedStyleSheets]) visit(sheet)
    // A failed download leaves no sheet in document.styleSheets.
    for (const link of document.querySelectorAll('link[rel~=stylesheet i][href]')) if (!link.sheet && !link.disabled) unreadable.add(link.href)
    return { queries: [...queries], unreadable: [...unreadable] }
  }

  globalThis.uiGeometryConditions = {
    path, // for neighbours.js, so that both name an element in the same way
    arrive: () => ({
      title: document.title, h1: document.querySelector('h1')?.textContent.trim() ?? '',
      password: [...document.querySelectorAll('input[type=password]')].some(shown),
      content: all().filter((el) => shown(el) && (texts(el).length || el.matches(CONTROLS))).length,
    }),
    prepare(container, scan) {
      const sheet = new CSSStyleSheet(); sheet.replaceSync('*, *::before, *::after { transition: none !important }')
      document.adoptedStyleSheets = [...document.adoptedStyleSheets, sheet]
      const box = container ? document.querySelectorAll(container) : [document.querySelector('main, [role=main]') ?? document.body]
      const nodes = [...document.querySelectorAll(LABELS)].flatMap((el) => [el, ...el.querySelectorAll('*')]).filter((el) => shown(el) && !el.closest('[aria-hidden=true]')).flatMap(texts)
      was = {
        box: box[0], sizes: all().map((el) => [el, size(el)]).filter(([, s]) => s > 0),
        labels: [...[...new Set(nodes)].map((node) => ({ node, key: 'data', text: node.data })), ...[...document.querySelectorAll(VALUES)].filter((el) => shown(el) && el.value).map((node) => ({ node, key: 'value', text: node.value }))],
      }
      return { boxes: box.length, box: box[0] && path(box[0]), width: box[0]?.offsetWidth, ...(scan && { media: media() }) }
    },
    set(name, value) {
      if (name === 'narrow-container') {
        for (const [k, v] of [['min-width', `${value}px`], ['max-width', `${value}px`], ['box-sizing', 'border-box']]) was.box.style.setProperty(k, v, 'important')
        return { container: value }
      }
      if (name === 'large-text') {
        for (const [el, s] of was.sizes) el.style.setProperty('font-size', `${(s * value) / 100}px`, 'important')
        return was.sizes.some(([el]) => texts(el).length) ? { scale: value } : null
      }
      for (const l of was.labels) l.node[l.key] = longer(l, value)
      return was.labels.length ? { labels: was.labels.reduce((a, l) => a + longer(l, value).length, 0) } : null
    },
    read(selectors, inBox) {
      const scales = was.sizes.filter(([el]) => el.isConnected && texts(el).length).map(([el, s]) => (size(el) / s) * 100)
      const live = was.labels.filter((l) => l.node.isConnected)
      return {
        had: { width: innerWidth, height: innerHeight, text: mostRead(), scale: scales.length ? [round(Math.min(...scales)), round(Math.max(...scales))] : null, container: was.box?.offsetWidth, labels: live.reduce((a, l) => a + l.node[l.key].length, 0) },
        facts: { sideways: sideways(inBox ? was.box : null), texts: textFacts(), controls: controlFacts() },
        named: selectors.map((s) => { const m = document.querySelectorAll(s); return { count: m.length, element: m.length === 1 ? path(m[0]) : null } }),
        frames: document.querySelectorAll('iframe, frame').length, shadows: all().filter((el) => el.shadowRoot).length,
      }
    },
  }
})()
