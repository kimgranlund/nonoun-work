# Delineation `line` and chroma `mono`

Two independent settings. The Outline preset uses both (with no lighting and opaque transmission), but either works alone.

## `delineation: line`

Every face loses its fill and every part draws an even 1px line **inside** its box, as `box-shadow: inset 0 0 0 1px …`,
so the box doesn't change; a part with a reserved border width paints the line on that border instead. No part keeps a fill, and no line implies depth: never a cast, a heavier or doubled lower edge,
a one-sided line or an offset. Parts and states differ only by the ring's weight, its ink, dots, text weight and marks.

| Part | Face | Shadow |
|---|---|---|
| ground (base) | `--bg` | none |
| raised · neutral | `--bg` | `--line-strong` ring for a field-like trigger, `--line` ring for a button or key |
| pressed | `--bg` | a 2px `--line-strong` ring |
| open (a trigger whose list is shown) | `--bg` | the pressed ring, a 2px `--line-strong` ring: open takes the pressed face as a tint, so it takes the pressed weight |
| etched · neutral (a shown value) | transparent | `--line` ring at its faintest: the same ring whatever the lit form is |
| recessed · neutral (well, tray, track) | transparent | `--line` ring |
| recessed · neutral, operable (a field) | transparent | `--line-strong` ring: its boundary must meet ui-colors' `apca.ui` threshold |
| recessed · display | transparent; its marks in `--ink` | `--line-strong` ring |
| overlay body | `--bg`, opaque (or translucent when transmission isn't opaque) | `--line-strong` ring, no cast |
| solid (primary, selected) | transparent | a 2px ring in `--ink`, with heavier text in `--ink` |
| tint (a row chosen among several) | transparent | a `--line` ring; the checked box carries the selection |
| emissive | a filled dot in `--ink` (it is the size of a mark) | none |
| hole | transparent | `--line-strong` ring: an unlit lamp is an empty ring |
| disabled | transparent | a dotted `--line` ring, with faded ink |
| hover, highlighted row | transparent | hover: the ring one weight up (`--line` to `--line-strong`; a part already on `--line-strong` strengthens its ink); a highlighted row: a `--line` ring; no fill |

- **Line colours:** `--line-strong` (ui-colors `border-strong`) is the line for operable boundaries: ui-colors reports its
  APCA contrast on the page against `apca.ui`. `--line` (ui-colors `border`) is the step below it.
- **Marks follow the fill.** Where a face loses its fill, the marks drawn for it lose their fill too: `--on-display` and
  `--on-solid` become `--ink` (a muted mark on such a face, `--ink-muted`), as `--on-selected` does. A light mark left on
  a transparent face lands on the page and disappears.
- **Dashed is not used.** Dotted means disabled; weight means pressed or selected.
- **State fills, kept.** A system that must read state at a glance may keep, under `line`, the fills that carry state:
  `--pressed-face` while held (a solid part: `--solid-pressed-face`), the solid face (primary, latched, selected),
  `--tint-face` and the emissive face (a lamp on keeps its colour and size). Every neutral face still becomes `--bg` or
  transparent, and so does a container in a dark or solid fill (a bar of keys on the display fill, an ink tooltip or
  toast, a display window): that fill says what the part is, not its state, so it becomes the page with its ring, its
  marks in `--ink`; the state fills inside it stay, and every part keeps its even ring, so no box moves. Hover is not a state fill: it stays the ring one
  weight up, with no fill. This is a documented variant of `line`, not a new value; name it apart from Outline (for
  example "Outline with state fills"). Outline itself keeps no fill.
- **With lighting** (an off-preset mix), `line` keeps the cast and replaces only the bevel, giving a lit line drawing. The
  Outline preset has no lighting, so it has no cast.
- Use `line` for `prefers-contrast: more` and as the base for `forced-colors: active` (map faces
  to `Canvas`, selected and highlighted parts to `Highlight` with `HighlightText`, and draw
  the lines again as below, because forced colours drop every shadow). A part that shows only as a fill in
  other materials (a hover or selection highlight) must be given this paint, or it paints nothing. ui-colors serves its
  contrast modes under the same query; both apply.
- **Marks drawn as paint.** Forced colours replace every ground with `Canvas` and drop `background-image`, so a part
  whose paint is its content vanishes: a slider's filled track and thumb, a determinate bar, a switch track, a radio
  dot, a menu item's mark, carousel dots, a caret cut with `clip-path`. Every mark drawn as a background, gradient,
  mask, image or clip-path gets a forced-colours answer: `currentcolor` with `preserve-parent-color` (the declared
  `none` before it is the fallback for engines without that value), or a system colour (`CanvasText`, `Highlight`).
  Hover and press rules that set their own ground need the same answer. A part that also sets its own `color` is still
  a mark when a mask or clip-path cuts it. `scripts/check.mjs` holds every css block in these references to this rule.

```css
.tree-caret { clip-path: polygon(0 0, 100% 50%, 0 100%); background: currentcolor; }
@media (forced-colors: active) {
  .tree-caret { forced-color-adjust: none; forced-color-adjust: preserve-parent-color; color: inherit; background: currentcolor; }
}
```

### Edges in forced colours

Forced colours set every `box-shadow` to `none`, so a ring drawn as a shadow is gone whatever its colour is: mapping it to
`CanvasText` keeps nothing. A part whose edge carries meaning (a field, a trigger, an overlay body) draws it a second way
that takes no room:

- **A reserved border**, for a field, an `input` included: the border width is there in every material and only its colour
  changes, and it carries the line in place of `--field-shadow` (an inset ring inside a border is a second contour).
- **An inset pseudo-element**, for a part with no border: `::after` over the box, under forced colours only. A replaced
  element such as `input` has no `::after`. On a body that scrolls, put it on the frame around the scrolling part.

```css
.edge-field {
  border: 1px solid var(--line-strong);   /* reserved in every material: only its colour changes */
  background: var(--recessed-face);
}
.edge-menu {
  position: relative;   /* or the absolute or fixed position it already has: the pseudo-element needs one */
  background: var(--overlay-face); box-shadow: var(--overlay-shadow);
}
.edge-field:focus-visible, .edge-menu :focus-visible { outline: 2px solid var(--colors-focus-ring); outline-offset: 2px; }
@media (forced-colors: active) {
  .edge-field { border-color: CanvasText; }
  .edge-menu::after { content: ""; position: absolute; inset: 0; border: 1px solid CanvasText; border-radius: inherit; pointer-events: none; }
  .edge-field:focus-visible, .edge-menu :focus-visible { outline-color: Highlight; }
}
```

The outline belongs to focus. An edge drawn as an outline moves out to the focus ring when the part takes focus, and the
edge is gone. Use system colours and leave `forced-color-adjust` alone, so the reader's own palette holds. Increased
contrast alone keeps shadows, so check it apart from forced colours (`scripts/check-paint.mjs` › `edges`).

## `chroma: mono`

Every colour that isn't a neutral maps to one ink:

| Token | Mono value |
|---|---|
| the primary solid, solid faces (held as well: `--solid-pressed-face`) | the text colour (`--ink`); `--on-solid` becomes `--bg`. Under `line` the solid has no fill, so it is the ink ring above |
| emissive | `--ink`; its glow drops, so a lamp on is a filled dot and a lamp off is an empty ring (or a hole when lit) |
| data series | `--on-display` or `--ink`. Series then need direct labels or patterns, never colour alone. |
| danger and status text | `--ink`, with the meaning carried by the words or an icon; a status mark carries its meaning in its shape (hollow, filled, bar, halo), never strike-through, which reads as cancelled |
| ordinary media | `--media-filter: grayscale(1)`, applied to the media element itself, never an ancestor of an overlay or of inspected artwork |
| artwork under colour inspection | no filter on it or on any ancestor (Inspected artwork, below) |

Neutral greys, ink and lines stay as they are. Contrast never drops below the colour version's, because solid and emissive
faces become the strongest ink there is.

### Inspected artwork

Where judging colour is the task (a capture, an image or a design preview under inspection), the artwork keeps its source
colours while the controls and the ordinary media around it turn grey. This is an exception for that content only, never
the default for media.

```css
.media { filter: var(--media-filter); }
.inspector { display: grid; isolation: isolate; }   /* no filter here or on any ancestor */
.inspector > * { grid-area: 1 / 1; }
.inspector > .ground { background: var(--bg); }     /* the reader picks the comparison ground */
.inspector > .artwork { filter: none; }
.inspector > .guides { border: 1px solid var(--line-strong); pointer-events: none; }
```

- **Clear the ancestors too.** A filter on a parent acts on the finished picture of everything inside it, so `filter: none`
  on the child undoes nothing: red still shows as grey.
- **Ground, artwork and guides are three siblings.** Changing the ground or hiding the bounds then repaints neither of the
  others, and a transparent pixel shows the chosen ground.
- **Export the source**, not the composed preview: the file holds no ground and no guides, and is the same bytes whatever
  is shown. An unchanged file does not prove the preview: read a pixel of the screen (`scripts/check-paint.mjs` › `mono`).
- **System settings win.** Under forced colours the ground becomes the reader's `Canvas` and images keep their colours; add
  no `forced-color-adjust` to hold the ground.
