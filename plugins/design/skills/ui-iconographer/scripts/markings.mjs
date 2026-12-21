// Convert the generated NOISE guide registry to proof data without loading app code.
export function fromMarkings(book) {
  if (book.version !== 2 || !Array.isArray(book.icons) || !(book.grid > 0) ||
      !Number.isFinite(book.grid) || !(book.referencePx > 0))
    throw new Error('Expected a Markings v2 registry')
  return {
    title: book.name, referencePx: book.referencePx, credit: book.credit,
    icons: book.icons.map(icon => {
      const grid = icon.grid ?? book.grid
      const scale = grid / book.grid
      const outline = path => ({
        d: path.d, stroke: path.stroke ?? book.stroke, nativeStroke: path.nativeStroke,
        cap: book.cap, join: book.join
      })
      const paths = icon.shackle ? [{d: icon.d}, outline(icon.shackle)]
        : icon.filled ? [{d: icon.d}] : [outline(icon)]
      const guides = {...icon.construction}
      if (icon.keyline) {
        const [width, height] = book.keylines[icon.keyline]
        guides.keyline = {shape: icon.keyline === 'circle' ? 'ellipse' : 'rect',
          width: width * scale, height: height * scale}
      }
      return {
        id: icon.id, group: [icon.family, icon.review, icon.status].filter(Boolean).join(' / '),
        box: [grid, grid], step: book.step * scale, size: icon.size, paths, guides,
        dots: (icon.dots ?? []).map(([x,y]) => [x, y, icon.dotRadius ?? book.dotRadius]),
        note: icon.note ?? icon.label
      }
    })
  }
}
