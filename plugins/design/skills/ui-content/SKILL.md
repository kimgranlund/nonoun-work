---
name: ui-content
description: Print values and labels in a UI so they read and line up (tabular figures, true minus, units, fixed widths); NOT type sizes (ui-geometry). Write or review headings, labels, instructions and recovery messages. Use before building a readout, meter, table column or axis. NOT for colours (ui-colors), paint (ui-materials), announcements (ui-interaction-dev) or long-form copy.
---

# UI content

The characters a UI prints for its values and labels, and the width they take: which figures, which sign, where the
unit goes, how a floor and a time are written, and how a label is worded. Each rule holds for any system and any face.
This skill decides only the text; the box it sits in, its ink and what is spoken belong to the siblings named in
[Boundaries](#boundaries).

Contents: [Values](#values) · [Labels](#labels) · [Checks](#checks) · [Boundaries](#boundaries)

## Values

**Figures.** A value that changes in place (a readout, counter, timer, meter or slider value) or lines up with other
values (a table column, an axis, a list of amounts) is set in tabular figures, `font-variant-numeric: tabular-nums`,
so every digit has one width. Numbers in running text keep the face's default figures. A numeric column aligns to its
end, or on the decimal mark, and holds one count of decimals. Check a face before relying on it: "1111" and "0000"
measure the same width with the feature on. A face without tabular figures yields to one that has them, for values only.

**Signs.** A negative value prints U+2212 MINUS SIGN (−), never the hyphen-minus (-). A quantity whose sign carries
meaning (a gain, a change, an offset, a delta) prints + above zero; zero prints with no sign, and −0 prints as 0.
`Intl.NumberFormat` gives the hyphen-minus in some locales and U+2212 in others, and ar-EG and he-IL put an invisible
direction mark before it, so replacing a leading U+002D misses it. Format with `formatToParts`, replace only the
`minusSign` part and join the rest untouched (`formatSigned` in [scripts/values.mjs](scripts/values.mjs)). What a
machine reads keeps ASCII: a `value` attribute, a `data-` value, a copied or exported number. A field that takes a
number accepts both − and - as its sign.

**Editing a signed value.** Keep three things apart: the text shown, the draft being typed and the committed number.
Chromium's `<input type="number">` drops a typed or pasted U+2212, so "−6.0" becomes 6 and no range check notices
when 6 is valid too; reading the number afterwards is too late. Use `<input type="text" inputmode="decimal">` and:

1. While typing, leave the draft as typed. Nothing is committed yet.
2. On Enter or on leaving the field, validate the whole draft: either minus as the sign, then digits to the end.
   `parseFloat` is no test, since it reads `6abc` as 6. Check range and step in whole steps, not in floating point.
3. If it is valid, commit the number, print it with a true minus and serialize it in ASCII.
4. If it is not (empty, a sign alone, trailing text, off the step, out of range), keep the draft in view, mark the field
   invalid with the reason, and keep the last valid number. Empty is not zero.

`parseDraft`, `commitDraft` and `serialize` in [scripts/values.mjs](scripts/values.mjs) do this for −12 to +12 in steps
of 0.1, in en-US with a full stop as the decimal mark; another locale needs its own digits and decimal mark. `−6.0` and
`-6.0` both commit −6, print "−6.0" beside the field's unit and serialize as `-6`. When to validate, where focus and the
error go, and reset are ui-interaction-dev's ([form](../ui-interaction-dev/references/spec.md#form),
[focus](../ui-interaction-dev/references/spec.md#focus)).

**Units.** Every value a reader sees has its unit in sight: beside the value (a readout, a field, a stat), or once at
the head of the set it belongs to (a column header, an axis title, a legend). A bare number the reader must place is
a fault. Join the number and the unit with a no-break space (U+00A0, or U+202F where the face spaces it well), so they
never part at a line end; no space before the degree, minute and second of an angle, as the SI has it. A field's unit
sits beside the field, outside its editable text. A count's unit is its noun ("3 tracks"), and a share of a whole is %.
The unit in an accessible name is ui-interaction-dev's.

**Dimensions.** A width and height print as one pair with U+00D7 (×) and one unit that names the pixel space. A bare
"px" does not say whether a reader gets layout or a bitmap. Join the whole pair with no-break spaces
(`formatDimensions` in [scripts/values.mjs](scripts/values.mjs)). One selection, as its output changes:

| Output | Readout |
|---|---|
| Layout bounds | 320 × 180 CSS px |
| Image at double resolution | 640 × 360 image px |
| Crop that runs past the image's right and bottom edges | 301 × 127 image px |

Print the size of the output itself, after clipping and rounding: it equals the decoded file's. Preview zoom is a
readout of its own ("50%") and never changes the pair. Data keeps the width and height as numbers beside the space.

**Floors.** A logarithmic scale whose bottom means none (a level in dB down to silence, a send turned fully off)
prints that floor as −∞ (U+2212 U+221E) on its marks and in its readout, not as the lowest number the control reaches.
The floor is a mark of its own, at the end of the travel. The taper is ui-interaction-dev's (`drag.value-taper`).

**Widths that hold.** A readout, counter, timer or control that prints a changing value keeps one width whatever the
value: as wide as the widest text it can show over its whole range. Measure both ends, a step in from each, the floor
(−∞), the sign, the unit and the text for no value. With tabular figures, 1ch is one digit, but a sign or a unit is
not a digit: either add their measured width, or stack an invisible copy of the widest text in the same grid cell as
the value (both in `grid-area: 1 / 1`, the copy `visibility: hidden` and `aria-hidden`), which holds for any glyph.
Align the value inside that width: to its end where values are compared, centred under a control. Recompute when the
range, step, unit or locale changes, never when the value does. Test it: set the value to each end and the floor and
read the box width; the widths are equal. A readout that switches unit (CSS px to image px) reserves the widest text of
every mode. This rule names the texts to measure; the box around them (its height,
insets and the lengths beside it) is ui-geometry's. A label with no bound (an identifier, a path) cannot hold one
width: it shrinks, wraps or truncates in its track by ui-geometry's
[narrow-panel rules](../ui-geometry/references/equations.md#14-fluid-scale-and-container-breakpoints).

**Time.** A position or length in media, and a timer, prints as `m:ss` under an hour and `h:mm:ss` from an hour: the
leading unit unpadded, the rest two digits (0:05, 4:00, 1:02:03). Build it; `Intl.DurationFormat`'s digital style pads
the leading unit. A readout whose length reaches an hour reserves the `h:mm:ss` width from the start (Widths that
hold). Time remaining prints with a minus (−0:42). A duration in a label or in running text names its units
("2 h 5 min", "350 ms"), never a bare count of seconds. A clock time or a date follows the locale
(`Intl.DateTimeFormat`) and carries its ISO 8601 form in `<time datetime>`. A relative time ("3 min ago") keeps the
absolute time in reach: in its `datetime` and in a visible detail. Typing a date is ui-interaction-dev's.

## Labels

For headings, labels, help, error recovery and agent messages, use [task language](references/task-language.md).
Test the expected action in context. For procedural text, put prerequisites first and separate successive steps.
Check the words against actual states. Keep unverified outcomes pending. Follow explicit product casing before these defaults.

**Labels.** A label is the fewest words that name the thing or the action: a noun for a setting ("Volume"), a verb
first for an action ("Save", "Add track"). No article, no trailing colon or full stop, no "Click" or "Please".
Labels, buttons, menu items, headings and column headers are in sentence case: a capital for the first word and for
proper nouns only. Capitals or small caps for display are a style (`text-transform`, `font-variant-caps`) over
sentence-case text, so one style change undoes them. A format keeps its own capitals ("Copy PNG", never "Copy png").
One function has one label wherever it appears (WCAG 3.2.4).

**Copy and save.** Two actions that give the recipient different things need different labels. Look at what lands on the
clipboard or in the file, then name the recipient when only one can read it, and the format when that settles what the
user gets. "Copy image" for both bitmap rows below would hide where each can be pasted. Put a paste or open step
the user must know in visible supporting text, not in a tooltip. Example names, not prescribed ones:

| Result | Label | Recipient | Editable as | Supporting text |
|---|---|---|---|---|
| Structured clipboard text | Copy for importer | The importer | Layers | Paste into the import field. |
| Structured clipboard text holding one bitmap | Copy image for importer | The importer | One image | Paste into the import field. Imports as one image. |
| Clipboard bitmap | Copy PNG | Any canvas that takes images | One image | Paste directly onto the canvas. |
| Saved interchange file | Save JSON | The importer | Layers | Open in the importer. |

- Toolbar: Copy for importer, Copy PNG, Save JSON
- Menu: Save JSON, Copy for importer, Copy PNG

When a selection cannot be exported as layers and falls back to one bitmap, the first row becomes the second: label,
supporting text and any claim of editable layers change together, on every surface, before the user acts.

## Checks

`node scripts/check.mjs` needs nothing installed. The examples in a real page are optional and need a project with
Playwright and its Chromium: `node scripts/check-examples-browser.mjs [draft|dimensions] [<project>]`, or without
`<project>` from inside one or with its `node_modules` in `NODE_PATH`. Without Playwright it exits 2, never a pass.

## Boundaries

- Type sizes, line heights and the box around a value (its height, insets and widths beyond the text) are ui-geometry's.
- Ink colour is ui-colors'; paint is ui-materials'.
- The accessible value (`aria-valuetext`), announcements and date entry are ui-interaction-dev's (its `announce` and
  `date` areas).
- This skill decides only the characters printed and the width they take.
