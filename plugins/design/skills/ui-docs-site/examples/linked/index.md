# Sizing in steps

[Interactive guide](index.html) · [Print or save a PDF](index.html#print)

Affine 0.56.0 and Nowind 1.12.0 are published npm baselines. Linked measurements use local candidates (Affine 0.56.0, Nowind 1.12.0). Nowind’s site has linked controls. The Affine site and npm packages still use earlier builds.

At 16px text, one text step is 4px. Raise a linked control from 32px to 40px and its default padding and part gap grow from 8px to 10px. The gap between controls stays at 8px.

Divide type size by four for a text step. One control unit is height divided by eight. Use two control units for padding and each part gap. Multiply one text step by layout density for a layout unit. Two layout units separate controls.

At 14px, a 1.25 label line is 17.5px. The small, medium and large icons measure 14 / 17.5 / 21px. The 28px height includes a 1px border. Centering the medium icon leaves 5.25px to the outside edge and 4.25px to the inside.

Height includes both borders. Measure padding from the inside of the border to the first or last part. Measure the part gap from the SVG box to the label box, and the control gap between outside borders. Classic Affine centers the icon in a cell, so some of the measured space comes from that cell.

Adaptive padding uses (height + radius) ÷ 3 only where text touches an end. Cap the radius at half the height. At 32px, square corners give 10.67px and a pill gives 16px. Icon ends and gaps keep their own settings.

## Published defaults

Both kits choose their own height and spacing. Read each example as height · start padding / part gap / end padding.

| Setting | Affine | Nowind |
|---|---|---|
| 14px text | 30px tall · 5.5 / 5.5 / 9px | 28px tall · 14 / 3.5 / 14px |
| 16px text | 38px tall · 8 / 8 / 13px | 32px tall · 16 / 4 / 16px |

## Linked builds

These opt-in candidates agree at the same type size and height. The last pair uses a 2px border and adaptive padding at the text end.

| Setting | Affine | Nowind |
|---|---|---|
| 14px text · 28px tall | 28px tall · 7 / 7 / 7px | 28px tall · 7 / 7 / 7px |
| 16px text · 28px tall | 28px tall · 7 / 7 / 7px | 28px tall · 7 / 7 / 7px |
| 16px text · 32px tall | 32px tall · 8 / 8 / 8px | 32px tall · 8 / 8 / 8px |
| 16px text · 36px tall | 36px tall · 9 / 9 / 9px | 36px tall · 9 / 9 / 9px |
| 16px text · 40px tall | 40px tall · 10 / 10 / 10px | 40px tall · 10 / 10 / 10px |
| 16px text · 48px tall | 48px tall · 12 / 12 / 12px | 48px tall · 12 / 12 / 12px |
| 16px text · 32px tall · pill | 32px tall · 8 / 8 / 16px | 32px tall · 8 / 8 / 16px |

## Try one region

Affine’s inline text action keeps flush ends. In the Affine candidate, new designs start linked. Older designs without a profile stay classic. In Nowind at 16px, choosing Roomy (1.25×) increases the control gap from 8px to 10px. The fixed gap-2 utility stays at 8px. A 12px form gap leaves 4px between label and field, even in a wrapper. Setting row-gap directly to 12px leaves 16px below a direct label. In both kits, treat height as a minimum for wrapping text.

Use `class="scope"` with `data-profile="linked"` in Affine or `data-spacing="linked"` in Nowind. Set `--control-height-steps: 10` at 16px for a 40px control. [Copy either example](index.html#code).

[Affine records](../affine/spacing.json) · [Nowind records](../nowind/spacing.json)
