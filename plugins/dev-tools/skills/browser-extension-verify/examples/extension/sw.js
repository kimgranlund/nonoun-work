// Generated copy of plugins/dev-tools/skills/chrome-extension/examples/extension/sw.js. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// Synthetic Crop Export, service worker. The toolbar action injects the panel into the tab it was invoked on;
// the panel asks for a capture and gets back a crop of its marked region.
chrome.action.onClicked.addListener(async (tab) => {
  await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ['panel.js'] })
})

chrome.runtime.onMessage.addListener((msg, sender, reply) => {
  if (msg?.type !== 'capture') return false
  capture(sender.tab, msg).then(reply, (e) => reply({ error: String(e?.message || e) }))
  return true
})

async function capture(tab, { rect, viewport }) {
  const url = await chrome.tabs.captureVisibleTab(tab.windowId, { format: 'png' })
  const bitmap = await createImageBitmap(await (await fetch(url)).blob())
  // Scale is measured from the decoded bitmap, separately on each axis, never taken from devicePixelRatio.
  const sx = bitmap.width / viewport.width, sy = bitmap.height / viewport.height
  const w = Math.round(rect.width * sx), h = Math.round(rect.height * sy)
  const canvas = new OffscreenCanvas(w, h)
  canvas.getContext('2d').drawImage(bitmap, Math.round(rect.x * sx), Math.round(rect.y * sy), w, h, 0, 0, w, h)
  const blob = await canvas.convertToBlob({ type: 'image/png' })
  const bytes = new Uint8Array(await blob.arrayBuffer())
  let bin = ''
  for (const b of bytes) bin += String.fromCharCode(b)
  return { png: btoa(bin), bitmap: { width: bitmap.width, height: bitmap.height }, scale: { x: sx, y: sy } }
}
