## Division of labour

| Question | Owner |
|---|---|
| How tall, how far in, how round, how far apart; a cast's layers and its elevation level, a recess's inset series | **ui-geometry** (run its calculator, quote its symbols); without it, this skill's copy, `node scripts/derive.mjs` |
| What a part is (layer, relief, face), how each setting paints it, how states move it | **this skill** |
| Which colours fill the faces | the palette, **ui-colors** by default: a material reads them only through its palette inputs |
| The showcase canvas, its packing and its checks | **ui-showcase-bento**; this skill supplies the material brief |
| One system's token names, recipes and components | that system's skill; **instrumental-modernism** is a reference implementation |

When asked to generate any UI, derive the geometry with ui-geometry first, then paint it with this skill. Words the
siblings own keep their meaning here: surface, ink, role, accent, mode, scheme and theme are ui-colors'; edge, stratum
and elevation levels are ui-geometry's; specimen and group are ui-showcase-bento's ([terms.json](terms.json) › `foreign`,
and its scheme and elevation-level concepts). The one exception is `ground`: ui-colors' word for the page's neutral family
is this skill's relief value, a public name ([terms.json](terms.json) › ground).
