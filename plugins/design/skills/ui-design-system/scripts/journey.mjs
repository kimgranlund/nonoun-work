// Use with an existing Playwright page. Callers own navigation, permissions and test data.
import assert from 'node:assert/strict'

const known = ['name', 'action', 'key', 'ready', 'path', 'query', 'hash', 'pressed', 'rendered', 'timeout', 'check']

export async function journey(page, mode, steps) {
  assert.ok(['pointer', 'keyboard'].includes(mode))
  for (const step of steps) {
    const extra = Object.keys(step).filter(key => !known.includes(key))
    assert.equal(extra.length, 0, 'Unknown step key ' + extra.join(', '))
    const { action, path, query, hash, pressed, check } = step
    try {
      if (action === 'reload') await page.reload()
      else if (action) {
        const control = page.locator(action)
        if (mode === 'pointer') await control.click()
        else {
          await control.focus()
          assert.ok(await control.evaluate(el => el === document.activeElement), 'Control cannot take focus')
          await page.keyboard.press(step.key || 'Enter')
        }
      }
      if (step.ready) await page.locator(step.ready).waitFor({ state: 'visible' })
      if (path || query || hash !== undefined) {
        await page.waitForURL(url => (!path || url.pathname === path)
          && (hash === undefined || url.hash === hash)
          && Object.entries(query || {}).every(([key, value]) =>
            value === null ? !url.searchParams.has(key) :
              url.searchParams.getAll(key).length === 1 && url.searchParams.get(key) === value),
        { timeout: step.timeout || 3000 })
      }
      for (const selector of pressed || []) {
        const choice = page.locator(selector)
        await choice.waitFor({ state: 'visible' })
        const end = Date.now() + (step.timeout ?? 3000)
        while (await choice.getAttribute('aria-pressed') !== 'true') {
          assert.ok(Date.now() < end, selector + ' expected aria-pressed true')
          await page.waitForTimeout(25)
        }
      }
      for (const { selector, property, value } of step.rendered || []) {
        const timeout = step.timeout ?? 3000
        assert.ok(property && typeof value === 'string' && value, 'Specify a CSS property and expected computed value')
        const target = page.locator(selector)
        await target.waitFor({ state: 'visible', timeout })
        await target.evaluate((el, { property, value, timeout }) => new Promise((accept, reject) => {
          let frame, last, matches = 0
          const timer = setTimeout(() => {
            cancelAnimationFrame(frame)
            reject(Error(`${property} expected ${value} for two frames, last saw ${last}`))
          }, timeout)
          function sample() {
            last = el.isConnected ? getComputedStyle(el).getPropertyValue(property) : '(detached)'
            matches = last === value ? matches + 1 : 0
            if (matches === 2) {
              clearTimeout(timer)
              accept()
            } else frame = requestAnimationFrame(sample)
          }
          frame = requestAnimationFrame(sample)
        }), { property, value, timeout })
      }
      if (check) await check(page)
    } catch (cause) {
      throw new Error([mode, step.name || action || 'entry', page.url(), cause.message].join(' — '), { cause })
    }
  }
}

// Measure the actual control, before zoom. With the icon hidden or removed, gap is the space it left behind before the
// label: 0 when the label closed up, whether the control aligns its content to the start or the center.
export async function anatomy(button, icon = 'svg', label = 'span') {
  return button.evaluate((el, [icon, label]) => {
    const box = node => node?.getBoundingClientRect()
    const i = box(el.querySelector(icon)), t = box(el.querySelector(label))
    if (!t?.width || !el.offsetWidth) throw Error('Expected a visible labeled control')
    const s = getComputedStyle(el), px = k => parseFloat(s[k]) || 0
    // Firefox reports 8 px as 8.00005
    const round = n => Math.round(n * 1000) / 1000
    const own = el.getBoundingClientRect()
    const left = t.left - own.left - px('borderLeftWidth') - px('paddingLeft')
    const right = own.right - px('borderRightWidth') - px('paddingRight') - t.right
    const [lead, trail] = s.direction === 'rtl' ? [right, left] : [left, right]
    // more room after the label: aligned to the start; more before it: centered, and pushed off center by the rest
    const rest = trail - lead > 0.1 ? lead : lead - trail
    return {
      icon: round(i?.width || 0),
      gap: i?.width ? round(Math.max(t.left - i.right, i.left - t.right)) : rest < 0.1 ? 0 : round(rest),
      padding: parseFloat(s.paddingInlineStart), margin: parseFloat(s.marginInlineStart),
      radius: s.borderStartStartRadius, face: s.fontFamily, size: s.fontSize,
      align: s.alignItems, fill: s.backgroundColor
    }
  }, [icon, label])
}

export async function gutter(grid) {
  return grid.evaluate(el => {
    const items = [...el.children].filter(x => x.getClientRects().length)
    if (items.length !== 2) throw Error('Expected two visible grid items')
    const [a, b] = items.map(x => x.getBoundingClientRect())
    const vertical = b.top >= a.bottom || a.top >= b.bottom
    const gap = vertical
      ? Math.max(b.top - a.bottom, a.top - b.bottom)
      : Math.max(b.left - a.right, a.left - b.right)
    return { axis: vertical ? 'block' : 'inline', gap: Math.round(gap * 1000) / 1000 }
  })
}
