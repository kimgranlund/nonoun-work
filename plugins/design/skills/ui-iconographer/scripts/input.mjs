// Input checks shared by the proof and its type specimen.
export const escape = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;').replaceAll('"', '&quot;')
export const positive = n => Number.isFinite(n) && n > 0
export function requireValue(ok, message) {
  if (!ok) throw new Error(message)
}
