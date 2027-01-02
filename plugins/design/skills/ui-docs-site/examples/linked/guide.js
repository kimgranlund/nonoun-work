const el = id => document.getElementById(id)
const form = el('settings')
const fields = [...form.elements].filter(f => f.name)
// Keep exact finite fractions in the readouts. Round recurring thirds for display only.
const px = n => (Number.isInteger(n * 128) ? n : +n.toFixed(2)) + 'px'
const icon = el('add').firstElementChild.outerHTML
const button = (r, title) => `<div><strong>${title}</strong>
  <button class="sample" disabled style="height:${px(r.buttonHeight)};font-size:${px(r.labelPx)};--icon:${px(r.iconBox)};gap:${px(r.buttonGap)};border-radius:${px(r.radius)};padding-inline:${px(r.buttonStart)} ${px(r.buttonEnd)}">${icon}<span>Add</span></button>
  <span>${px(r.buttonHeight)} tall</span></div>`

// Dimension lines span boxes, including the blank area within the SVG viewBox.
function draw(h, size, start, gap, end, radius) {
  const scale = 3.5, H = h * scale, border = scale
  const a = start * scale, b = gap * scale, c = end * scale
  const glyph = size * 1.25 * scale, text = size * scale
  const x = border + a, y = x + glyph, z = y + b, right = z + text * 2.15, w = right + c + border
  const top = -H / 2, baseline = top - 35
  const marker = (x, width, label, value) => `<rect x="${x}" y="-8" width="${width}" height="16"/>
    <path d="M${x + width / 2} -8V${baseline + 9}"/>
    <text x="${x + width / 2}" y="${baseline - 19}">${label}</text>
    <text x="${x + width / 2}" y="${baseline}" font-size="14">${px(value)}</text>`
  el('diagram').innerHTML = `<svg viewBox="-57 ${baseline - 42} ${w + 110} ${H + 99}" width="100%" height="100%">
    <rect x="${border / 2}" y="${top + border / 2}" rx="${Math.max(0,radius * scale - border / 2)}" width="${w - border}" height="${H - border}" class="frame"/>
    <path d="M-8 ${top}h-8v${H}h8"/>
    <text transform="translate(-27 0) rotate(-90)">${px(h)}</text>
    <g transform="translate(${x + glyph / 2} 0)"><path class="glyph" d="M${-glyph * .35} 0h${glyph * .7}M0 ${-glyph * .35}v${glyph * .7}"/></g>
    <text class="caption" x="${(z + right) / 2}" y="${text * .34}" font-size="${text}">Add</text>
    ${marker(border, a, 'Start', start)}${marker(y, b, 'Gap', gap)}${marker(right, c, 'End', end)}
  </svg>`
}

function snippet(affine, s) {
  const profile = affine ? 'data-profile' : 'data-spacing'
  const gap = s.outside === 2 ? 'var(--control-gap)' : `calc(${s.outside} * var(--layout-unit))`
  const tag = affine ? 'ui-button' : 'button'
  const glyph = affine ? '<ui-icon name="plus"></ui-icon>' :
    '<svg aria-hidden="true" viewBox="0 0 20 20" stroke="currentColor"><path d="M3 10h14M10 3v14"/></svg>'
  return `<div class="scope" ${profile}="linked"
  style="font-size: ${s.size}px;
    --control-height-steps: ${s.steps};
    --control-side-padding-units: ${s.padding};
    --control-icon-padding-units: ${s.padding};
    --control-part-gap-units: ${s.gap};
    --control-radius-units: ${s.radius};
    --control-thirds: ${s.adaptive};
    --layout-factor: ${s.density};
    display: flex; gap: ${gap}">
  <${tag}>
    ${glyph}
    <span>Add</span>
  </${tag}>
  <${tag}>Edit</${tag}>
</div>`
}
function render() {
  const s = Object.fromEntries(fields.map(f => [f.name, f.type === 'checkbox' ? f.checked : +f.value]))
  const step = s.size / 4, layout = step * s.density
  const base = records.linked.find(r => r.labelPx === s.size && r.id.startsWith('standard'))
  const h = base.buttonHeight * s.steps / 8, unit = h / 8, radius = Math.min(h / 2, unit * s.radius)
  const start = unit * s.padding, end = s.adaptive ? (h + radius) / 3 : start
  const part = unit * s.gap, outside = layout * s.outside, local = unit * (s.local || s.gap)
  for (const opt of form.elements.steps.options) {
    opt.textContent = px(opt.value * step) + ' · ' + opt.value + ' steps'
  }
  const lengths = { size: s.size, icon: base.iconBox, h, start, end, part, radius, outside, local }
  for (const [key, n] of Object.entries(lengths)) document.documentElement.style.setProperty('--' + key, n + 'px')
  el('total').textContent = px(h) + ' control height'
  el('unit').textContent = '1 control unit = ' + px(unit)
  el('metrics').textContent = `Start ${px(start)} · Part gap ${px(part)} · End ${px(end)} · Control gap ${px(outside)}`
  el('units').textContent = `Text step ${px(step)} · Control unit ${px(unit)} · Layout unit ${px(layout)} · Radius ${px(radius)}`
  el('localValue').textContent = px(local) + (s.local ? ' local' : ' inherited')
  el('field').firstElementChild.toggleAttribute('hidden', s.hide)
  el('field').dir = s.rtl ? 'rtl' : 'ltr'
  draw(h, s.size, start, part, end, radius)
  el('compare').innerHTML = records.defaults.map((list, i) => button(list.find(r => r.labelPx === s.size),
    ['Affine', 'Nowind'][i] + ' default')).join('') +
    button({ ...base, radius, buttonHeight: h, buttonStart: start, buttonGap: part, buttonEnd: end }, 'Linked · both kits')
  el('affine').textContent = snippet(true, s)
  el('nowind').textContent = snippet(false, s)
}
function restore() {
  const params = new URLSearchParams(location.search)
  for (const f of fields) {
    const value = params.get(f.name)
    if (f.type === 'checkbox') f.checked = value === 'on'
    else if ([...f.options].some(o => o.value === value)) f.value = value
  }
  if (location.hash === '#code') el('code').open = true
  render()
}
const feedback = new WeakMap()
async function copy(text, trigger) {
  try {
    await navigator.clipboard.writeText(text)
    const prior = feedback.get(trigger)
    const label = prior?.label ?? trigger.textContent
    clearTimeout(prior?.timer)
    trigger.textContent = 'Copied'
    const timer = setTimeout(() => {
      trigger.textContent = label
      feedback.delete(trigger)
    }, 1800)
    feedback.set(trigger, { label, timer })
  } catch {
    window.prompt('Copy this text', text)
  }
}
for (const f of fields) f.oninput = render
form.onreset = () => setTimeout(render, 0)
el('restore').onclick = () => { form.elements.local.value = '0'; render() }
el('print').onclick = () => window.print()
el('share').onclick = event => {
  const url = new URL(location.href)
  url.search = new URLSearchParams(new FormData(form))
  url.hash = 'spacing'
  copy(url.href, event.currentTarget)
}
for (const b of document.querySelectorAll('[data-copy]')) b.onclick = () => copy(el(b.dataset.copy).textContent, b)
restore()
