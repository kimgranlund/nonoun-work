import { apcaLc } from './contrast.mjs';

export const same = (a, b) => a.every((v, i) => Math.abs(v - b[i]) <= 1);

/** Lc between two painted colours: apcaLc takes L* tones, so each pixel is converted first. */
export function lc(a, b) {
  const tone = (c) => { const [r, g, bl] = c.map((v) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)), y = 0.2126 * r + 0.7152 * g + 0.0722 * bl; return y > 216 / 24389 ? 116 * Math.cbrt(y) - 16 : y * 24389 / 27; };
  return same(a, b) ? 0 : apcaLc(tone(a), tone(b));
}
