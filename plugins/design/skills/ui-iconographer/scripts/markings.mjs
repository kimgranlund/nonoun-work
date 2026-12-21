// Convert a supplied NOISE guide registry without loading app code.
function drawing(book, icon, size) {
  // Older v2 snapshots have native drawings only. Resolve each proof row separately.
  const master = book.optical && (size === book.optical.size || icon.master?.allSizes)
  const shape = master ? icon.master : icon
  const frame = master ? book.optical : book
  if (!shape) throw new Error('Missing optical master for ' + icon.id)
  const grid = shape.grid ?? frame.grid
  const scale = grid / frame.grid
  const outline = path => ({
    d: path.d, stroke: path.stroke ?? frame.stroke, nativeStroke: path.nativeStroke,
    cap: book.cap, join: book.join
  })
  const paths = shape.shackle ? [{d: shape.d}, outline(shape.shackle)]
    : shape.filled ? [{d: shape.d}] : [outline(shape)]
  const guides = {...shape.construction}
  if (shape.keyline) {
    const [width, height] = frame.keylines[shape.keyline]
    guides.keyline = {shape: shape.keyline === 'circle' ? 'ellipse' : 'rect',
      width: width * scale, height: height * scale}
  }
  return {
    id: icon.id, group: [icon.family, master ? shape.change : icon.review, shape.status].filter(Boolean).join(' / '),
    box: [grid, grid], step: frame.step * scale, size: icon.size, paths, guides,
    dots: (shape.dots ?? []).map(([x,y]) => [x, y, shape.dotRadius ?? book.dotRadius]),
    note: shape.note ?? icon.label, master: Boolean(master)
  }
}

export function fromMarkings(book, size) {
  if (book.version !== 2 || !Array.isArray(book.icons) || !(book.grid > 0) ||
      !Number.isFinite(book.grid) || !(book.referencePx > 0))
    throw new Error('Expected a Markings v2 registry')
  return {
    title: book.name, referencePx: book.referencePx, credit: book.credit,
    icons: book.icons.map(icon => ({
      ...drawing(book, icon, size ?? icon.size),
      referenceDrawing: drawing(book, icon, book.referencePx)
    }))
  }
}
