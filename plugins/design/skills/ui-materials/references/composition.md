# Composition: how the four settings combine

## The fixed order

```
fills → delineation → lighting → transmission → chroma
```

Five passes. Each rewrites only the tokens it owns, reading what the passes before it left (the writers of every token are
in [terms.json](terms.json) › `tokens`):

| Pass | Owns | Reads |
|---|---|---|
| fills | every token's base value ([fills.md](fills.md)) | the palette inputs |
| delineation `line` | neutral faces → the base ground's colour; shadows → line rings | fills |
| lighting `lit` | face shading (fill only), bevels (fill only), casts (both), recess shadows (fill only), lamp glows and holes, the scheme constants | fills; under `line` it adds only the casts |
| transmission | the overlay face, shadow (rim, when lit) and backdrop filter; the pane's lower inner edge appended to the display shadow, and the display cover (lit only); never the recessed or field shadows; `--glass-k` | the face left so far (the ground colour under `line`, `--element` under `fill`) |
| chroma `mono` | the primary solid and `--on-solid`, emissive, data, media, status | everything above |

## Interactions

| Combination | Result |
|---|---|
| none + frosted / clear | glass body without rim or cast; no cover panes |
| lit + line | line rings plus casts; no face shading, bevels or recess shadows |
| line + frosted / clear | translucent body with a strong line instead of a rim |
| mono + lit | lamps keep their inset shading but lose the coloured glow |
| mono + transmission | unchanged: the glass body is neutral already; ordinary media under it is greyscaled, artwork under colour inspection is not |
| reduced transparency | transmission forced to `opaque`, whatever the preset says |
| forced colors | delineation forced to `line`, lighting to `none`, transmission to `opaque`, chroma to the system colours; every shadow is dropped, so an edge that must stay is a border or a pseudo-element in a system colour ([line-and-mono.md](line-and-mono.md) › Edges in forced colours) |

## Review on the actual ground

Paint that reads on the page can vanish in a panel: a #888 track is plain on white and gone on a #888 panel. Review each part where it is
used, at its intended size.

1. Capture the part at device scale 1 on every ground it can sit on, the page and the inside of a panel at least, in both
   schemes and every state it supports (for a jack: empty, armed, connected, disabled). An enlarged view separates layers
   that merge at the intended size.
2. List the pairs that touch: track and panel, fill and empty track, and each neighbouring layer of a compound part (nut,
   sleeve, hole). Read both composited colours from the capture, not from the declarations.
3. Judge a pair that carries information (an operable boundary, a value, a live or connected state) by ui-colors'
   criteria: `apca.ui` for non-text, `apca.series` for data. ui-colors gives disabled pairs no threshold. The filled part
   of a meter must stand out more than its empty part, or a rising level reads as a falling one.
4. Judge decorative relief by eye from the crop. It takes no threshold, but two neighbours with the same colour are one
   shape.
5. Record a miss by pair, ground, scheme and state. A pass on the page says nothing about the panel. Move the face off
   its ground before making a shadow stronger.

`node scripts/check-paint.mjs <project-with-playwright> layers` runs this review on two generic parts and writes the crops
and the pair report; its broken track is the example above.

## CSS layout

One table per setting, keyed by its own attribute. A preset is a shorthand that sets the four attributes.

```css
:root                              { /* fills.md: base block */ }
[data-delineation="line"]          { /* line-and-mono.md */ }
[data-lighting="lit"]              { /* lighting.md (fill) */ }
[data-lighting="lit"][data-delineation="line"] { /* casts only */ }
[data-transmission="frosted"]      { /* transmission.md */ }
[data-transmission="clear"]        { /* … */ }
[data-transmission]:not([data-transmission="opaque"])[data-lighting="lit"] { /* rims and cover panes */ }
[data-lens="on"][data-transmission="clear"] { /* the lens backdrop */ }
[data-chroma="mono"]               { /* line-and-mono.md */ }
```

Selector tables compose only when all four attributes sit on one element.

**Nesting presets.** Where a region carries a whole preset (all four settings), write each preset's table as
`@scope ([data-material="<id>"]) to ([data-material]:not([data-material="<id>"]))`. The scope root is the region that
names the preset; the limit is any region that names another preset, so the outer table stops at the inner region and the
inner preset wins below it, in both nesting orders, with no toggles. Without the `to (...)` limit, scoping proximity still
lets the inner table win the properties both tables set, but a property only the outer table sets leaks into the inner
region. Keep the toggle chain below for nesting single settings (a lit region inside a page whose other settings come from
elsewhere) and for targets without `@scope`.

Where a page nests single settings (a lit region inside an Outline page), use inherited toggles: each value a custom property that is empty while it holds and `initial` while
not; each entry `var(<lit toggle>) var(<fill toggle>) <value>`, valid only while every toggle holds; a token the last valid
entry in pass order; the tokens declared again on every element that carries a setting or a scheme. Build the fallback
chain so the last pass is tried first, test the chain by evaluating it, and write an empty toggle as `/**/` where a style
system drops a value that is only a space.

A bare presence selector such as `[data-transmission]` also matches `opaque`, which would give Physical the glass rims;
always exclude the value that must not match.

```js
// a preset expands into the four settings; a page may override any of them afterwards
const PRESETS = {
  flat:     { lighting: 'none', transmission: 'opaque',  delineation: 'fill', chroma: 'colour' },
  physical: { lighting: 'lit',  transmission: 'opaque',  delineation: 'fill', chroma: 'colour' },
  frosted:  { lighting: 'lit',  transmission: 'frosted', delineation: 'fill', chroma: 'colour' },
  glass:    { lighting: 'lit',  transmission: 'clear',   delineation: 'fill', chroma: 'colour' },
  outline:  { lighting: 'none', transmission: 'opaque',  delineation: 'line', chroma: 'mono'   },
};
function applyMaterial(el, name) { for (const [k, v] of Object.entries(PRESETS[name])) el.dataset[k] = v; }
```

When tokens are computed in script (as in a canvas or a design tool), run the same five passes in the same order over one
token object.
