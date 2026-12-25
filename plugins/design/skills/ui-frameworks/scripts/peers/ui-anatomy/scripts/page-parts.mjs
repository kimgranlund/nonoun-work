// Generated copy of plugins/design/skills/ui-anatomy/scripts/page-parts.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// Reads the parts of a component from the page, as plain facts. Both functions run inside the page, after `reader` of
// page-rules.mjs. parts-record.mjs compares the facts with a record, or writes a first record from them.

/** The names in data-part, in document order: what the page calls its parts when no map does. */
export function marked() {
  const { all } = window[Symbol.for('ui-anatomy')].read()
  return [...new Set(all.map((el) => el.getAttribute('data-part')).filter(Boolean))]
}

/**
 * One entry per root: { parts: [facts], stops: tab stops, states: { name: holds } }. A part belongs to the nearest root
 * around it, so a component inside its own kind keeps its parts to itself.
 * `selectors` is { part name: CSS selector }, with root; `states` is the record's.
 */
export function describe({ selectors, states }) {
  const { inner, above, all, shown, given, label, relation, says, words, text, naming, path, tag, interactive, stop, once } = window[Symbol.for('ui-anatomy')].read()
  const NAMED = ['button', 'cell', 'checkbox', 'columnheader', 'gridcell', 'heading', 'link', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'option', 'radio', 'row', 'rowheader', 'switch', 'tab', 'tooltip', 'treeitem']
  /** does the element take its name from its content? */
  const byContent = (el) => given(el) ? NAMED.includes(given(el)) : el.matches('a[href], button, h1, h2, h3, h4, h5, h6, option, summary, td, th, tr')
  const nameFrom = (el) => {
    if (relation(el, 'labelledby').found.some((n) => text(n))) return 'aria-labelledby'
    if (says(label(el))) return 'aria-label'
    if (naming(el).some((n) => text(n, el))) return 'label'
    if (byContent(el) && says(words(el), el.querySelector('img')?.alt)) return 'content'
    return says(el.title) ? 'title' : 'none'
  }
  const custom = (el) => el.constructor.formAssociated === true
  const field = (el) => el.matches('input, select, textarea, button') || custom(el)
  const editable = (el) => el.isContentEditable && !el.parentElement?.isContentEditable
  const draws = (el, which) => { const style = getComputedStyle(el, which); return !['none', 'normal'].includes(style.content) && style.display !== 'none' }
  const labelled = all.filter((el) => el.localName === 'label').map((el) => el.control ?? el.getRootNode().getElementById(el.htmlFor))

  const isRoot = (el) => el.matches(selectors.root)
  return all.filter(isRoot).map((root) => {
    const own = all.filter((el) => el === root || (!isRoot(el) && above(el).find(isRoot) === root))
    const names = new Map(own.map((el) => [el, Object.keys(selectors).filter((name) => el.matches(selectors[name]))]))
    const partsOf = (el) => names.get(el) ?? []
    const parts = own.filter((el) => partsOf(el).length)

    /** the least restricted thing an element holds that is no part: nothing, text, elements, or something to operate */
    const holds = (el) => {
      let most = 0, what = ''
      const raise = (level, sign) => { if (level > most) [most, what] = [level, sign] }
      const look = (node) => {
        for (const child of node.childNodes) {
          if (child.nodeType === Node.TEXT_NODE && says(child.data)) raise(1, `"${child.data.trim().slice(0, 40)}"`)
          if (child.nodeType !== Node.ELEMENT_NODE || partsOf(child).length || child.matches('script, style, template')) continue
          if (child.localName !== 'slot') raise(interactive(child) ? 3 : 2, tag(child))
          look(child)
        }
      }
      if (inner(el)) look(inner(el))
      look(el)
      return { content: ['none', 'text', 'static', 'any'][most], what }
    }
    const beside = (el) => {
      const line = [...el.parentNode.childNodes].filter((n) => n.nodeType === Node.ELEMENT_NODE || (n.nodeType === Node.TEXT_NODE && says(n.data)))
      return { before: line.slice(0, line.indexOf(el)).map(partsOf), behind: line.slice(line.indexOf(el) + 1).map(partsOf) }
    }
    const relations = (el) => {
      const out = {}
      for (const name of ['labelledby', 'describedby', 'controls', 'owns', 'activedescendant', 'errormessage']) {
        const { set, missing, found } = relation(el, name)
        if (set) out[`aria-${name}`] = { missing, to: found.map(partsOf) }
      }
      if (el.localName === 'label') {
        const target = el.control ?? el.getRootNode().getElementById(el.htmlFor)
        if (target) out.for = { missing: [], to: [partsOf(target)] }
        else if (el.htmlFor) out.for = { missing: [el.htmlFor], to: [] }
      }
      return out
    }
    const stops = shown.filter((el) => own.includes(el) && (stop(el) || editable(el)))
    return {
      parts: parts.map((el) => ({
        names: partsOf(el), path: path(el), tag: el.localName, role: given(el), name: nameFrom(el), ...holds(el),
        parent: parts.indexOf(above(el).find((n) => parts.includes(n))), ...beside(el),
        tree: el.getRootNode() === root.getRootNode() ? 'light' : 'shadow',
        attrs: Object.fromEntries([...el.attributes].map((a) => [a.name, a.value])), relations: relations(el),
        pseudo: { '::before': draws(el, '::before'), '::after': draws(el, '::after') },
        stop: stops.includes(el),
        focusable: el.hasAttribute('tabindex') || (el.tabIndex >= 0 && !el.matches('a:not([href])')) || inner(el)?.delegatesFocus === true || editable(el),
        labelable: custom(el) || el.labels != null, labelled: labelled.includes(el),
        field: field(el), sends: field(el) && el.hasAttribute('name') && !['submit', 'button', 'reset', 'image'].includes(el.type),
      })),
      stops: once(stops).length,
      states: Object.fromEntries(Object.entries(states).map(([name, { part, source }]) => [name, parts.some((el) => partsOf(el).includes(part) && el.matches(source))])),
    }
  })
}
