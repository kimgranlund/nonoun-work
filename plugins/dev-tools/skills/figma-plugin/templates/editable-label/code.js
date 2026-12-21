// Development example. One open UI sends one increasing sequence of requests.
figma.showUI(__html__, { width: 320, height: 196, themeColors: true })

const face = { family: 'Inter', style: 'Regular' }
let lastId = 0
let busy = false

async function createLabel(value) {
  const page = figma.currentPage
  await figma.loadFontAsync(face)
  if (figma.currentPage.id !== page.id) throw new Error('Page changed')
  const prior = page.selection
  const center = figma.viewport.center
  const made = []
  try {
    const frame = figma.createFrame()
    made.push(frame)
    frame.name = 'Label'
    frame.layoutMode = 'HORIZONTAL'
    frame.primaryAxisSizingMode = 'AUTO'
    frame.counterAxisSizingMode = 'AUTO'
    frame.paddingTop = frame.paddingBottom = 8
    frame.paddingLeft = frame.paddingRight = 12
    frame.fills = [{ type: 'SOLID', color: { r: 0.89, g: 0.94, b: 1 } }]
    frame.cornerRadius = 8

    const text = figma.createText()
    made.push(text)
    text.name = 'Label text'
    text.fontName = face
    text.fontSize = 16
    text.characters = value
    text.fills = [{ type: 'SOLID', color: { r: 0.04, g: 0.18, b: 0.32 } }]
    frame.appendChild(text)
    text.textAutoResize = 'WIDTH_AND_HEIGHT'
    frame.x = center.x - frame.width / 2
    frame.y = center.y - frame.height / 2
    page.selection = [frame]
    figma.commitUndo()
  } catch (error) {
    for (const node of made.reverse()) if (!node.removed) node.remove()
    page.selection = prior
    throw error
  }
}

figma.ui.onmessage = async (message) => {
  if (!message || message.type !== 'create' || !Number.isSafeInteger(message.id) ||
      message.id <= lastId) return
  const id = message.id
  lastId = id
  if (busy) {
    figma.ui.postMessage({ type: 'result', id, ok: false, reason: 'busy' })
    return
  }
  const value = message.value
  if (typeof value !== 'string' || value.length > 60 || !value.trim() || /[\r\n]/.test(value)) {
    figma.ui.postMessage({ type: 'result', id, ok: false, reason: 'input' })
    return
  }
  busy = true
  let reply
  try {
    await createLabel(value.trim())
    reply = { type: 'result', id, ok: true }
  } catch {
    reply = { type: 'result', id, ok: false, reason: 'create' }
  } finally {
    busy = false
  }
  // A lost acknowledgement after a commit does not make the write safe to repeat.
  figma.ui.postMessage(reply)
}
