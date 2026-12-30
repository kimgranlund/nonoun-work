// Generated copy of plugins/design/skills/ui-anatomy/scripts/page-rules.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// The rules, as functions that run inside the page. Each one stands alone: Playwright sends its source to the browser.
// `keep` and `reader` run before the page's own scripts, `look` runs the rules on what is shown, `focusIn` and `focusAfter` measure
// focus around a redraw. What each rule reports and why: references/page-check.md.

/** Every rule: what it needs to find on the page before it can say anything. */
export const RULES = {
  'half-combobox': 'a shown text field with aria-activedescendant (open the popup and move to an option)',
  'relation-target': 'a shown aria-labelledby or aria-describedby, or an aria-controls, aria-owns or aria-activedescendant on an element with aria-expanded="true"',
  'double-role': 'a shown combobox, grid, listbox, radiogroup, searchbox, slider, spinbutton, tablist, textbox, tree or treegrid',
  'popup-name': 'a shown menu, listbox, tree, grid or dialog',
  'label-target': 'a shown label with a for attribute',
  'nested-interactive': 'a shown button, link, checkbox, radio, switch, option, tab, menu item or tree item',
  'tab-stops': 'a shown grid, listbox, menu, menubar, radiogroup, tablist, toolbar, tree or treegrid',
  'focus-redraw': 'a state with a redraw',
}

/** Keeps every ElementInternals and shadow root the page creates; a private field or a closed root is not readable later. */
export function keep() {
  const kept = window[Symbol.for('ui-anatomy')] = { internals: new WeakMap(), roots: new WeakMap() }
  const { attachInternals } = HTMLElement.prototype, { attachShadow } = Element.prototype
  HTMLElement.prototype.attachInternals = function () {
    const made = attachInternals.call(this)
    kept.internals.set(this, made)
    return made
  }
  Element.prototype.attachShadow = function (options) {
    const made = attachShadow.call(this, options)
    kept.roots.set(this, made)
    return made
  }
}

/** Adds `read()`, which reads the page as it is now and returns what `look` and page-parts.mjs share. */
export function reader() {
  const kept = window[Symbol.for('ui-anatomy')]
  kept.read = () => {
    const { internals, roots } = kept
    // ---- reading the page ----
    const inner = (el) => el.shadowRoot ?? roots.get(el)
    const up = (el) => el.assignedSlot ?? el.parentElement ?? el.getRootNode().host ?? null
    const above = (el) => { const line = []; for (let n = up(el); n; n = up(n)) line.push(n); return line }
    const all = []
    const walk = (node) => { for (const el of node.children) { all.push(el); if (inner(el)) walk(inner(el)); walk(el) } }
    walk(document)
    const shown = all.filter((el) => el.checkVisibility({ visibilityProperty: true })
      && ![el, ...above(el)].some((n) => n.matches('[inert], [aria-hidden="true"]')))

    const NATIVE = { button: 'button', dialog: 'dialog', tr: 'row' }
    const FIELD = { text: 'textbox', email: 'textbox', tel: 'textbox', url: 'textbox', textarea: 'textbox', search: 'searchbox', number: 'spinbutton', range: 'slider', 'select-one': 'combobox' }
    const native = (el) => {
      if (el.matches('a[href]')) return 'link'
      if (el.matches('input, select, textarea')) return FIELD[el.type]
      return NATIVE[el.localName]
    }
    /** the role someone gave the element, or null: then its native one applies */
    const given = (el) => el.getAttribute('role')?.trim().split(/\s+/)[0].toLowerCase() || internals.get(el)?.role || null
    const role = (el) => given(el) ?? native(el)
    const expanded = (el) => el.getAttribute('aria-expanded') ?? internals.get(el)?.ariaExpanded
    const label = (el) => el.getAttribute('aria-label') ?? internals.get(el)?.ariaLabel

    const PROP = { controls: 'ariaControlsElements', owns: 'ariaOwnsElements', labelledby: 'ariaLabelledByElements', describedby: 'ariaDescribedByElements', activedescendant: 'ariaActiveDescendantElement', errormessage: 'ariaErrorMessageElements' }
    /** a relation, given by ids, by element reference or through ElementInternals; ids are looked up here, because Chromium 153 has no ariaOwnsElements */
    const relation = (el, name) => {
      const attribute = el.getAttribute(`aria-${name}`), ids = attribute?.split(/\s+/).filter(Boolean) ?? []
      const reference = el[PROP[name]] ?? internals.get(el)?.[PROP[name]]
      const byId = (id) => el.getRootNode().getElementById(id)
      return {
        set: attribute != null || reference != null,
        missing: ids.filter((id) => !byId(id)),
        found: ids.length ? ids.map(byId).filter(Boolean) : [reference ?? []].flat().filter((n) => n.isConnected),
      }
    }
    const says = (...texts) => texts.some((text) => text?.trim())
    /** the text in a node, without that of `skip`: a label may hold the control it names */
    const words = (node, skip) => node === skip ? '' : node.nodeType === Node.TEXT_NODE ? node.data : [...node.childNodes].map((n) => words(n, skip)).join('')
    const text = (el, skip) => says(words(el, skip), label(el), el.title, el.alt, el.querySelector('img')?.alt)
    const PART = { table: 'caption', fieldset: 'legend' }
    /** the elements that name this one in HTML: a caption, a legend, label elements */
    const naming = (el) => {
      const part = [...el.children].find((n) => n.localName === PART[el.localName])
      const custom = el.localName.includes('-')
      const labels = custom ? el.constructor.formAssociated && internals.get(el)?.labels : el.labels // else reading labels throws
      return [part, ...labels || []].filter((n) => shown.includes(n))
    }
    const named = (el) => says(label(el), el.getAttribute('title'))
      || relation(el, 'labelledby').found.some((n) => text(n))
      || naming(el).some((n) => text(n, el))
      || (el instanceof SVGElement && [...el.children].some((n) => n.localName === 'title' && text(n)))

    // ---- naming an element: a Playwright selector, and its start tag ----
    const path = (el) => {
      const root = el.getRootNode(), steps = []
      for (let n = el; n; n = n.parentElement) {
        if (n.id && root.querySelectorAll(`#${CSS.escape(n.id)}`).length === 1) { steps.unshift(`#${CSS.escape(n.id)}`); break }
        const same = [...n.parentNode.children].filter((s) => s.localName === n.localName)
        steps.unshift(CSS.escape(n.localName) + (same.length > 1 ? `:nth-of-type(${same.indexOf(n) + 1})` : ''))
      }
      return (root.host ? `${path(root.host)} >> ` : '') + steps.join(' > ')
    }
    const tag = (el) => {
      const full = `<${el.localName}${[...el.attributes].map((a) => ` ${a.name}="${a.value}"`).join('')}>`
      return full.length > 160 ? `${full.slice(0, 157)}...` : full
    }

    // ---- operating an element ----
    const HOLDERS = ['button', 'checkbox', 'link', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'option', 'radio', 'switch', 'tab', 'treeitem']
    const interactive = (el) => el.matches('input, select, summary, [tabindex]') || [...HOLDERS, 'combobox', 'searchbox', 'slider', 'spinbutton', 'textbox'].includes(role(el))
    const stop = (el) => el.tabIndex >= 0
      && !el.matches(':disabled')
      && !el.matches('a:not([href], [tabindex])') // tabIndex says 0, but it takes no focus
      && !inner(el)?.delegatesFocus // the control inside is the stop
      && !above(el).some((n) => inner(n) && n.matches('[tabindex^="-"]')) // such a shadow host takes its content out
    /** tab stops, with native radios of one name as one */
    const once = (stops) => [...new Map(stops.map((s) => [s.type === 'radio' && s.name ? s.name : s, s])).values()]
    return { internals, inner, above, all, shown, HOLDERS, given, role, expanded, label, relation, says, words, text, naming, named, path, tag, interactive, stop, once }
  }
}

/** Runs the named rules once. Returns { counts: { rule: elements looked at }, findings: [...] }. */
export function look(rules) {
  const { inner, above, shown, HOLDERS, role, expanded, relation, text, named, path, tag, interactive, stop, once } = window[Symbol.for('ui-anatomy')].read()
  const ARIA = 'https://www.w3.org/TR/wai-aria-1.2/#', HTML = 'https://html.spec.whatwg.org/multipage/', APG = 'https://www.w3.org/WAI/ARIA/apg/'

  const counts = {}, findings = []
  const report = (kind) => (rule, el, is, expected, source) => findings.push({ kind, rule, element: path(el), html: tag(el), is, expected, source })
  const finding = report('finding'), question = report('question')

  // ---- the rules: each returns how many elements it looked at ----
  const GROUPS = ['grid', 'listbox', 'menu', 'menubar', 'radiogroup', 'tablist', 'toolbar', 'tree', 'treegrid']
  const check = {
    'half-combobox'() {
      const active = (el) => { const r = relation(el, 'activedescendant'); return r.found.length || r.missing.length }
      const fields = shown.filter((el) => (['combobox', 'searchbox', 'textbox'].includes(role(el)) || el.isContentEditable) && active(el))
      for (const el of fields) {
        const lacks = []
        if (role(el) !== 'combobox') lacks.push('role="combobox"')
        if (expanded(el) == null) lacks.push('aria-expanded')
        if (!relation(el, 'controls').set) lacks.push('aria-controls')
        if (!lacks.length) continue
        const is = `aria-activedescendant points to an active option, without ${lacks.join(', ')}`
        // ARIA in HTML allows a text area no role but textbox, and a textbox may point into a list it controls.
        if (el.localName === 'textarea' && role(el) === 'textbox') {
          if (lacks.includes('aria-controls')) finding('half-combobox', el, is, 'at least aria-controls that names the list; a text area may not take role="combobox", so to announce an open popup use an input or an editable element with that role', `${ARIA}aria-activedescendant`)
          else question('half-combobox', el, is, 'does the user learn that a list is open? A text area may not take role="combobox"; an input or an editable element may', 'https://www.w3.org/TR/html-aria/#el-textarea')
        } else finding('half-combobox', el, is, 'role="combobox", aria-expanded and aria-controls on the element that holds focus', `${ARIA}combobox`)
      }
      return fields.length
    },

    'relation-target'() {
      let count = 0
      for (const el of shown) for (const name of ['activedescendant', 'controls', 'describedby', 'labelledby', 'owns']) {
        const { set, missing, found } = relation(el, name), open = expanded(el) === 'true', empty = !missing.length && !found.length
        if (!set) continue
        if (['activedescendant', 'controls', 'owns'].includes(name) && !open) continue
        if (empty && (name === 'activedescendant' || !open)) continue
        count++
        const expected = `aria-${name} names elements that exist in the same tree${open ? ' while the popup is open' : ''}`
        if (missing.length) finding('relation-target', el, `aria-${name} names ${missing.map((id) => `"${id}"`).join(', ')}, which no element in its tree has as id`, expected, `${ARIA}aria-${name}`)
        else if (empty) finding('relation-target', el, `aria-${name} is there and refers to nothing`, `${expected}; an element reference into a shadow tree reads back empty`, `${HTML}common-dom-interfaces.html#attr-associated-element`)
      }
      return count
    },

    'double-role'() {
      const ROLES = ['combobox', 'grid', 'listbox', 'radiogroup', 'searchbox', 'slider', 'spinbutton', 'tablist', 'textbox', 'tree', 'treegrid']
      const widgets = shown.filter((el) => ROLES.includes(role(el)))
      for (const el of widgets) for (const outer of above(el)) {
        if (role(outer) === 'row') break // a widget in a cell is another widget
        if (role(outer) !== role(el)) continue
        finding('double-role', outer, `role ${role(el)} is here and again inside, on ${path(el)}`, `one element with role ${role(el)} in one widget: the one that holds focus`, `${ARIA}${role(el)}`)
        break
      }
      return widgets.length
    },

    'popup-name'() {
      const popups = shown.filter((el) => ['dialog', 'grid', 'listbox', 'menu', 'tree'].includes(role(el)))
      for (const el of popups) {
        if (named(el)) continue
        const kind = role(el)
        if (kind === 'grid' && el.localName === 'table' && !el.caption && el.getAttribute('summary')?.trim()) {
          finding('popup-name', el, 'a grid named only by the obsolete summary attribute', 'a <caption>, aria-labelledby or aria-label', `${HTML}obsolete.html#attr-table-summary`)
        } else {
          finding('popup-name', el, `a ${kind} without a name`, 'aria-labelledby that points to its title or to the control that opens it, or aria-label', kind === 'menu' ? `${APG}practices/names-and-descriptions/#accessiblenameguidancebyrole` : `${ARIA}${kind}`)
        }
      }
      return popups.length
    },

    'label-target'() {
      const labels = shown.filter((el) => el.matches('label[for]'))
      for (const el of labels) if (!el.control) {
        const target = el.getRootNode().getElementById(el.htmlFor)
        finding('label-target', el, target ? `for points to ${path(target)}, and a <${target.localName}> cannot be labelled` : `for names "${el.htmlFor}", which no element in its tree has as id`, 'the id of a button, input (not hidden), meter, output, progress, select, textarea or form-associated custom element; for any other element use aria-labelledby', `${HTML}forms.html#attr-label-for`)
      }
      return labels.length
    },

    'nested-interactive'() {
      for (const el of shown) {
        if (!interactive(el) || role(el) === 'treeitem') continue // a branch holds its items
        for (const outer of [el, ...above(el)]) {
          if (role(outer) === 'menu') break // a submenu is a widget of its own
          if (outer === el || !HOLDERS.includes(role(outer))) continue
          const is = `an interactive element is inside this ${role(outer)}: ${path(el)}`
          if (role(outer) === 'treeitem') question('nested-interactive', outer, is, 'can it be reached and used by keyboard, and is its text meant to be part of the name of the item? If not, a treegrid or a list with buttons fits better', `${ARIA}treeitem`)
          else finding('nested-interactive', outer, is, `no interactive element and no tabindex inside a ${role(outer)}`, 'https://www.w3.org/TR/html-aria/#allowed-descendants-of-aria-roles')
          break
        }
      }
      return shown.filter((el) => HOLDERS.includes(role(el))).length
    },

    'tab-stops'() {
      const owner = (el) => [el, ...above(el)].find((n) => [...GROUPS, 'dialog'].includes(role(n)))
      const stops = shown.filter(stop), groups = shown.filter((el) => GROUPS.includes(role(el)))
      for (const el of groups) {
        const own = once(stops.filter((s) => owner(s) === el))
        if (own.length > 1) finding('tab-stops', el, `${own.length} tab stops in one ${role(el)}: ${own.slice(0, 3).map(path).join(', ')}${own.length > 3 ? ' and more' : ''}`, 'one tab stop: tabindex="0" on the active item and "-1" on the others, or focus on the container with aria-activedescendant', role(el) === 'toolbar' ? `${APG}patterns/toolbar/` : `${APG}practices/keyboard-interface/#kbd_general_within`)
      }
      return groups.length
    },
  }
  for (const rule of rules) if (check[rule]) counts[rule] = check[rule]()
  return { counts, findings }
}

/** Puts focus on `target` and starts to watch `group`. Returns false when the element does not take focus. */
export async function focusIn([group, target]) {
  const kept = window[Symbol.for('ui-anatomy')], inner = (el) => el.shadowRoot ?? kept.roots.get(el)
  kept.active = () => { let el = document.activeElement; while (inner(el)?.activeElement) el = inner(el).activeElement; return el }
  kept.inside = (el, outer) => { for (let n = el; n; n = n.assignedSlot ?? n.parentElement ?? n.getRootNode().host) if (n === outer) return true; return false }
  target.focus()
  await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
  if (!kept.inside(kept.active(), target)) return false
  kept.group = group
  kept.changes = 0
  const observer = new MutationObserver((records) => { kept.changes += records.length })
  const watch = (node) => {
    observer.observe(node, { subtree: true, childList: true, attributes: true, characterData: true })
    for (const el of [node, ...node.querySelectorAll('*')]) if (inner(el)) watch(inner(el))
  }
  watch(group)
  return true
}

/** After the redraw: was anything drawn, and is focus still in the group that is there now (null when it is gone)? */
export async function focusAfter(group) {
  const kept = window[Symbol.for('ui-anatomy')]
  await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
  const active = kept.active()
  return { drawn: kept.changes > 0 || !kept.group.isConnected, held: kept.inside(active, group), now: active.localName + (active.id ? `#${active.id}` : '') }
}
