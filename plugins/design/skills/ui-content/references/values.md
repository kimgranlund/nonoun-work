# Print values

How a number, a unit, a size or a time prints, and the width it takes. Each rule holds for any system and any face.

Contents: [Figures and signs](#figures-and-signs) · [Fields](#fields) · [Units, sizes and floors](#units-sizes-and-floors) · [Width](#width) · [Time](#time) · [Counts and missing values](#counts-and-missing-values)

## Figures and signs

**Figures.** A value that changes in place (a readout, counter, timer, meter or slider value) or lines up with other
values (a table column, an axis, a list of amounts) is set in tabular figures, `font-variant-numeric: tabular-nums`,
so every digit has one width. Numbers in running text keep the face's default figures. A numeric column aligns to its
end, or on the decimal mark, and holds one count of decimals. Check a face before relying on it: "1111" and "0000"
measure the same width with the feature on. A face without tabular figures yields to one that has them, for values only.

**Signs.** A negative value prints U+2212 MINUS SIGN (−), never the hyphen-minus (-). A change
(a gain, an offset, a delta) prints + above zero, because its sign carries meaning. A plain quantity (a volume, a
count, a price) never prints +. In both, zero prints with no sign, and −0 prints as 0. Use `formatSigned` for a change
and `formatNumber` for a quantity, both in [scripts/values.mjs](../scripts/values.mjs):

| Number | As a quantity | As a change |
|---|---|---|
| 50 | 50 | +50 |
| `-4.2` | −4.2 | −4.2 |
| 0 | 0 | 0 |

`Intl.NumberFormat` gives the hyphen-minus in some locales and U+2212 in others, and ar-EG and he-IL put an invisible
direction mark before it, so replacing a leading U+002D misses it. Format with `formatToParts`, replace only the
`minusSign` part and join the rest untouched; both helpers do. What a
machine reads keeps ASCII: a `value` attribute, a `data-` value, a copied or exported number. A field that takes a
number accepts both − and - as its sign.

## Fields

**Editing a signed value.** Keep three things apart: the text shown, the draft being typed and the committed number.
Chromium's `<input type="number">` drops a typed or pasted U+2212, so "−6.0" becomes 6 and no range check notices
when 6 is valid too; reading the number afterwards is too late. Use `<input type="text" inputmode="decimal">` and:

1. While typing, leave the draft as typed. Nothing is committed yet.
2. On Enter or on leaving the field, validate the whole draft: either minus as the sign, then digits to the end.
   `parseFloat` is no test, since it reads `6abc` as 6. Check range and step in whole steps, not in floating point.
3. If it is valid, commit the number, print it with a true minus and serialize it in ASCII.
4. If it is not (empty, a sign alone, trailing text, off the step, out of range), keep the draft in view, mark the field
   invalid with the reason, and keep the last valid number. Empty is not zero.

`parseDraft`, `commitDraft` and `serialize` in [scripts/values.mjs](../scripts/values.mjs) do this. Give the field's own
`min`, `max` and `step`: `parseDraft('-5', { min: 0, max: 100, step: 1 })` refuses with the reason `range`. Steps count
from `min`, as they do in HTML, so `min: 1, step: 2` takes 1, 3 and 5. Give all three or none. Without them the field is the worked example,
−12 to +12 in steps of 0.1. Drafts are read in en-US, with a full stop as the decimal mark; another locale needs its own
digits and decimal mark. `−6.0` and `-6.0` both commit −6, print "−6.0" beside the field's unit and serialize as `-6`.
Validate on commit, not at each key. After a refused commit keep focus where the reader put it, and tie the reason to
the field with `aria-describedby`. For reset and for focus across a whole form, use `ui-interaction-dev` if it is installed.

## Units, sizes and floors

**Units.** Every value a reader sees has its unit in sight: beside the value (a readout, a field, a stat), or once at
the head of the set it belongs to (a column header, an axis title, a legend). A bare number the reader must place is
a fault. Join the number and the unit with a no-break space (U+00A0, or U+202F where the face spaces it well), so they
never part at a line end; no space before the degree, minute and second of an angle, as the SI has it. A field's unit
sits beside the field, outside its editable text. A count's unit is its noun ("3 tracks"), and a share of a whole is %.
Put the unit in the accessible value too, in words a voice can read ("6 decibels").

**Dimensions.** A width and height print as one pair with U+00D7 (×) and one unit that names the pixel space. A bare
"px" does not say whether a reader gets layout or a bitmap. Join the whole pair with no-break spaces
(`formatDimensions` in [scripts/values.mjs](../scripts/values.mjs)). One selection, as its output changes:

| Output | Readout |
|---|---|
| Layout bounds | 320 × 180 CSS px |
| Image at double resolution | 640 × 360 image px |
| Crop that runs past the image's right and bottom edges | 301 × 127 image px |

Print the size of the output itself, after clipping and rounding: it equals the decoded file's. Preview zoom is a
readout of its own ("50%") and never changes the pair. Data keeps the width and height as numbers beside the space.

**Floors.** A logarithmic scale whose bottom means none (a level in dB down to silence, a send turned fully off)
prints that floor as −∞ (U+2212 U+221E) on its marks and in its readout, not as the lowest number the control reaches.
The floor is a mark of its own, at the end of the travel. How the control travels to it is not a matter of text.

## Width

**Widths that hold.** A readout, counter, timer or control that prints a changing value keeps one width whatever the
value: as wide as the widest text it can show over its whole range. Measure both ends, a step in from each, the floor
(−∞), the sign, the unit and the text for no value. With tabular figures, 1ch is one digit, but a sign or a unit is
not a digit: either add their measured width, or stack an invisible copy of the widest text in the same grid cell as
the value (both in `grid-area: 1 / 1`, the copy `visibility: hidden` and `aria-hidden`), which holds for any glyph.
Align the value inside that width: to its end where values are compared, centred under a control. Recompute when the
range, step, unit or locale changes, never when the value does. Test it: set the value to each end and the floor and
read the box width; the widths are equal. A readout that switches unit (CSS px to image px) reserves the widest text of
every mode. This rule names the texts to measure, not the box around them. A label with no bound (an identifier, a path) cannot
hold one width: let its track shrink (`min-inline-size: 0`), then wrap it (`overflow-wrap: anywhere` for long names without spaces), or truncate it and keep the whole text in
reach. For the lengths of a narrow panel, use `ui-geometry` if it is installed.

## Time

**Time.** A position or length in media, and a timer, prints as `m:ss` under an hour and `h:mm:ss` from an hour: the
leading unit unpadded, the rest two digits (0:05, 4:00, 1:02:03). Build it; `Intl.DurationFormat`'s digital style pads
the leading unit. A readout whose length reaches an hour reserves the `h:mm:ss` width from the start (Widths that
hold). Time remaining prints with a minus (−0:42). A duration in a label or in running text names its units
("2 h 5 min", "350 ms"), never a bare count of seconds. A clock time or a date follows the locale
(`Intl.DateTimeFormat`) and carries its ISO 8601 form in `<time datetime>`. A relative time ("3 min ago") keeps the
absolute time in reach: in its `datetime` and in a visible detail. `formatTime` in [scripts/values.mjs](../scripts/values.mjs) prints
whole seconds and drops the fraction, so a position never shows a second that has not passed:

| Seconds | Printed |
|---|---|
| 5 | 0:05 |
| 240 | 4:00 |
| 3723 | 1:02:03 |
| `-42` | −0:42 |

## Counts and missing values

**Plurals.** A count and its noun agree by the locale's plural rules, not by a test for 1: English has two forms, Polish
four and Japanese one. Hold a whole form for each category that `Intl.PluralRules` names, and never add an "s" or print
"track(s)". `formatCount` in [scripts/values.mjs](../scripts/values.mjs) picks the form and fails when one is missing:

| Count | Printed |
|---|---|
| 0 | 0 tracks |
| 1 | 1 track |
| 1200 | 1,200 tracks |

**Compact numbers.** Shorten a number (1.2K) only where its rough size is enough, such as a badge or an axis. Print it in
full where a reader compares, pays or edits. Keep the full number in reach, use one form throughout a set, and let the
locale choose the letters: `formatCompact` in [scripts/values.mjs](../scripts/values.mjs). It rounds, so 999,950 prints 1M.

| Number | Compact |
|---|---|
| 950 | 950 |
| 1234 | 1.2K |
| 999950 | 1M |

**No value.** Use one readable label across the product and reserve its width. Check before converting to a number:
`Number(null)` and `Number("")` both give zero. `formatNumber` prints "Not set" for null, undefined or blank text.
Translate that label for other languages. Keep a real zero.

For a Price (USD) column, set both fraction limits. The default rounds to one decimal place.
`formatNumber(price, "en-US", {"minimumFractionDigits": 2, "maximumFractionDigits": 2})` prints
"2.75" for 2.75, "0.00" for zero and "Not set" for a missing price.
