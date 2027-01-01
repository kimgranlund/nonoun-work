import {flatten, library, wheel, wheels as pins} from './icon-parts.mjs'
// Original drawings. All coordinates, including painted distances, use the 32-unit box.
const masters = {
  16: { before: 11.5, after: 13, roof: 8, knee: 9, tip: 3, elbow: 3, base: 5, peak: 8, reach: 9, slope: 20 },
  32: { before: 12, after: 13.5, roof: 9, knee: 9, tip: 3, elbow: 4, base: 6, peak: 8, reach: 9.5, slope: 21 },
}
const path = d => `<path d="${d}"/>`
const frame = (size, stroke, parts) =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="${stroke}" stroke-linejoin="round" stroke-linecap="round">${Object.values(parts).join('')}</svg>`

function chassis(r) {
  const instances = r===wheel.parameters.radius.value ? structuredClone(pins) : pins.map(pin=>({...pin,parameters:{radius:r}}))
  const wheels = flatten(library([wheel]),instances).ink.map(({cx,cy,r},i)=>
    ({id:instances[i].id,revision:instances[i].revision,cx,cy,r}))
  const ring = ({cx, cy, r}) => `<circle cx="${cx}" cy="${cy}" r="${r}"/>`
  const parts = {
    sill: path(`M${8+r} 23H${24-r}`),
    rearWheel: ring(wheels[0]),
    frontWheel: ring(wheels[1]),
  }
  return { wheels, parts, instances }
}

export function draw({ size, stroke = 2, wheelRadius = 3, cab = 'after', window = false }) {
  if (![16,32].includes(size) || !['before','after'].includes(cab) || typeof window !== 'boolean')
    throw new TypeError('Unsupported pickup master or detail')
  if (!Number.isFinite(stroke) || stroke <= 0 || stroke > 3 ||
      !Number.isFinite(wheelRadius) || wheelRadius < 2 || wheelRadius > 4)
    throw new RangeError('Invalid stroke or wheel radius')

  const { roof, knee, tip, elbow, base, peak, reach, slope } = masters[size]
  const post = masters[size][cab]
  const { wheels, parts: underbody, instances } = chassis(wheelRadius)
  const paths=[]
  function line(d) {
    paths.push({d,stroke})
    return path(d)
  }
  const parts = {
    bed: line(`M${8-wheelRadius} 23H3Q2 23 2 22V16H11.5`),
    cab: line(`M11.5 16H${post}V${roof}H${slope}L26 16`),
    hood: line(`M26 16H29Q30 16 30 17V22Q30 23 29 23H${24+wheelRadius}`),
    ...underbody,
    ...(window ? {window: line(`M${post+3} ${roof+3}V16H22`)} : {}),
    charge: line(`M${peak} ${tip}L${elbow} ${knee}H${reach}L${base} 12`),
  }
  // The rightmost bolt vertex projects onto the vertical post. The
  // small horizontal bed extension has at least four units of y separation.
  const gap = post - reach - stroke
  paths.push({d:`M${8+wheelRadius} 23H${24-wheelRadius}`,stroke})
  for (const {cx,cy,r} of wheels) {
    paths.push({d:`M${cx-r} ${cy}a${r} ${r} 0 1 0 ${2*r} 0a${r} ${r} 0 1 0 ${-2*r} 0Z`,stroke})
  }
  return { svg: frame(size, stroke, parts), gap, wheels, instances, parts, paths }
}

const {charge, ...pickup} = draw({ size: 32 }).parts
const { parts } = chassis(3)
export const neighbours = [
  { id: 'pickup', status: 'approved', reason: 'Open bed and short hood identify the base vehicle.',
    svg: frame(32, 2, pickup) },
  { id: 'bus', status: 'approved', reason: 'Wheel centres and sill set the running gear alignment.',
    svg: frame(32, 2, { body: path('M5 23H2V9Q2 7 4 7H28Q30 7 30 9V23H27M2 15H30M9 7V15M16 7V15M23 7V15'), ...parts }) },
  { id: 'van', status: 'confusable', reason: 'A roof over the bed would suggest an enclosed cargo van.',
    svg: frame(32, 2, { body: path('M5 23H2V11Q2 9 4 9H21L26 16H29Q30 16 30 17V23H27M16 9V16H26'), ...parts }) },
]
