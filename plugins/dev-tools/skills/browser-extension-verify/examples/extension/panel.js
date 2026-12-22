// Generated copy of plugins/dev-tools/skills/chrome-extension/examples/extension/panel.js. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// Synthetic Crop Export, injected panel. It lives in a closed shadow root, so page scripts and ordinary
// test locators cannot reach its controls. Export downloads the crop; Copy writes a synthetic summary.
(() => {
  if (document.querySelector('synthetic-crop-panel')) return
  const host = document.createElement('synthetic-crop-panel')
  host.style.cssText = 'position:fixed;top:12px;right:12px;z-index:2147483647'
  const root = host.attachShadow({ mode: 'closed' })
  root.innerHTML = `<style>
    div { font: 13px system-ui; background: #fff; border: 1px solid #888; padding: 8px; display: grid; gap: 6px }
  </style><div role="dialog" aria-label="Crop export">
    <button id="export">Export</button><button id="copy">Copy</button><output id="status">ready</output>
  </div>`
  const status = root.getElementById('status')
  let last = null

  root.getElementById('export').addEventListener('click', async () => {
    const el = document.querySelector('[data-crop-target]')
    if (!el) { status.textContent = 'no target'; return }
    const r = el.getBoundingClientRect()
    host.style.visibility = 'hidden'
    const res = await chrome.runtime.sendMessage({
      type: 'capture',
      rect: { x: r.x, y: r.y, width: r.width, height: r.height },
      viewport: { width: innerWidth, height: innerHeight },
    })
    host.style.visibility = ''
    if (res?.error) { status.textContent = 'capture failed: ' + res.error; return }
    last = res
    const bytes = Uint8Array.from(atob(res.png), (c) => c.charCodeAt(0))
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([bytes], { type: 'image/png' }))
    a.download = 'crop.png'
    a.click()
    status.textContent = `exported ${res.bitmap.width}x${res.bitmap.height}`
  })

  root.getElementById('copy').addEventListener('click', async () => {
    const summary = JSON.stringify({ kind: 'synthetic-crop', bitmap: last?.bitmap ?? null, scale: last?.scale ?? null })
    try {
      await navigator.clipboard.writeText(summary)
      status.textContent = 'copied'
    } catch (e) {
      status.textContent = 'copy blocked: ' + e.name
    }
  })

  document.documentElement.append(host)
})()
