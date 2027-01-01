# How much room does a button need?

A taller button gives its contents more room. In the linked design, one control unit is an eighth of the height. Use two units for each side and for the gap between parts. At 40px tall, that gives you 10px in all three places.

Read from the inside of the border. Start runs to the icon box, gap runs from that box to the label, and end runs from the label to the other border. Both examples measure from the plus sign’s SVG box. In published Affine, part of that space comes from centering the icon in a square cell.

Each cell gives the height, then start / gap / end.

## Published defaults

Each kit chooses its own height. The plus sign sits inside the measured icon box.

| Setting | Affine | Nowind |
|---|---|---|
| 14px text | 30px tall · 5.5 / 5.5 / 9px | 28px tall · 14 / 3.5 / 14px |
| 16px text | 38px tall · 8 / 8 / 13px | 32px tall · 16 / 4 / 16px |

## Linked builds

Both builds use the same text size, height and plus icon. The first row uses 14px text. With 16px text, the gap between separate controls stays at 8px throughout the height sweep. On the pill, only the text end uses thirds. Add the height and radius, then divide by three. The icon still gets 8px on its side.

| Setting | Affine | Nowind |
|---|---|---|
| 14px text · 28px tall | 28px tall · 7 / 7 / 7px | 28px tall · 7 / 7 / 7px |
| 16px text · 28px tall | 28px tall · 7 / 7 / 7px | 28px tall · 7 / 7 / 7px |
| 16px text · 32px tall | 32px tall · 8 / 8 / 8px | 32px tall · 8 / 8 / 8px |
| 16px text · 36px tall | 36px tall · 9 / 9 / 9px | 36px tall · 9 / 9 / 9px |
| 16px text · 40px tall | 40px tall · 10 / 10 / 10px | 40px tall · 10 / 10 / 10px |
| 16px text · 48px tall | 48px tall · 12 / 12 / 12px | 48px tall · 12 / 12 / 12px |
| 16px text · 32px tall · pill | 32px tall · 8 / 8 / 16px | 32px tall · 8 / 8 / 16px |

Affine 0.56.0 and Nowind 1.12.0 are the npm releases. The linked builds are local candidates. These illustrations reproduce measurements with one typeface and color palette.

[Affine records](../affine/spacing.json) · [Nowind records](../nowind/spacing.json) · [Visual comparison](index.html)
