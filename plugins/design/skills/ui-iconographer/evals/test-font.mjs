// Makes a small TrueType font for the tests, so the skill ships no font file. Its letters are boxes with known heights:
// capitals and digits reach `cap`, lowercase letters reach `x`, in thousandths of the font size. Every letter is 600 wide.
export function makeFont({ x, cap }) {
  const u16 = (...v) => { const b = Buffer.alloc(v.length * 2); v.forEach((n, i) => b.writeUInt16BE(n & 0xffff, i * 2)); return b }
  const u32 = (...v) => { const b = Buffer.alloc(v.length * 4); v.forEach((n, i) => b.writeUInt32BE(n >>> 0, i * 4)); return b }
  const ascent = 800, descent = -200, em = 1000
  // One closed contour of four points: the box from (50, 0) to (550, top).
  const box = top => Buffer.concat([u16(1, 50, 0, 550, top, 3, 0), Buffer.from([1, 1, 1, 1]),
    u16(50, 0, 500, 0), u16(0, top, 0, -top)])
  const pad = b => Buffer.concat([b, Buffer.alloc(-b.length & 3)])
  const glyphs = [box(cap), box(x), box(cap), Buffer.alloc(0)].map(pad) // .notdef, lowercase, capital, space
  const offsets = [0]
  for (const g of glyphs) offsets.push(offsets.at(-1) + g.length)
  const codes = Array.from({ length: 95 }, (_, i) => i + 32)
  const glyphOf = c => c === 32 ? 3 : c >= 97 && c <= 122 ? 1 : 2
  const map = u16(4, 32 + 95 * 2, 0, 4, 4, 1, 0, 126, 0xffff, 0, 32, 0xffff, 0, 1, 4, 0, ...codes.map(glyphOf))
  const names = ['Proof Test', 'Regular', 'Proof Test', 'ProofTest-Regular'].map(s => Buffer.from(s, 'utf16le').swap16())
  const ids = [1, 2, 4, 6]
  let at = 0
  const records = names.map((n, i) => { const r = u16(3, 1, 0x409, ids[i], n.length, at); at += n.length; return r })
  const tables = {
    'OS/2': Buffer.concat([u16(4, 600, 400, 5, 0, 650, 700, 0, 140, 650, 700, 0, 480, 50, 300, 0), Buffer.alloc(10),
      u32(1, 0, 0, 0), Buffer.from('TEST'), u16(0x40, 32, 126, ascent, descent, 0, ascent, -descent), u32(1, 0), u16(x, cap, 0, 32, 1)]),
    cmap: Buffer.concat([u16(0, 1, 3, 1), u32(12), map]),
    glyf: Buffer.concat(glyphs),
    head: Buffer.concat([u32(0x10000, 0x10000, 0, 0x5f0f3cf5), u16(3, em), Buffer.alloc(16), u16(50, 0, 550, Math.max(x, cap), 0, 8, 2, 1, 0)]),
    hhea: Buffer.concat([u32(0x10000), u16(ascent, descent, 0, 600, 50, 50, 550, 1, 0, 0, 0, 0, 0, 0, 0, 4)]),
    hmtx: u16(...glyphs.flatMap(g => [600, g.length ? 50 : 0])),
    loca: u32(...offsets),
    maxp: Buffer.concat([u32(0x10000), u16(4, 4, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0)]),
    name: Buffer.concat([u16(0, 4, 6 + 12 * 4), ...records, ...names]),
    post: u32(0x30000, 0, 0xff9c0032, 0, 0, 0, 0, 0)
  }
  const sum = b => { let s = 0; for (let i = 0; i < b.length; i += 4) s = (s + b.readUInt32BE(i)) >>> 0; return s }
  const tags = Object.keys(tables).sort((a, b) => a < b ? -1 : 1)
  let offset = 12 + tags.length * 16
  const head = [u32(0x10000), u16(tags.length, 128, 3, tags.length * 16 - 128)], body = []
  for (const tag of tags) {
    const data = pad(tables[tag])
    head.push(Buffer.from(tag), u32(sum(data), offset, tables[tag].length))
    body.push(data); offset += data.length
  }
  const file = Buffer.concat([...head, ...body])
  let headAt = 12 + tags.length * 16
  for (const tag of tags.slice(0, tags.indexOf('head'))) headAt += pad(tables[tag]).length
  file.writeUInt32BE((0xb1b0afba - sum(file)) >>> 0, headAt + 8)
  return file
}

// A file that starts like a TrueType font and holds nothing a browser can use.
export const brokenFont = () => Buffer.concat([Buffer.from('00010000', 'hex'), Buffer.alloc(60)])
