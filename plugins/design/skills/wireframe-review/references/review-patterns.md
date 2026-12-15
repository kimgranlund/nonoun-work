# Review patterns

Four component families for review artifacts: `evidence-comparison`, `interval-timeline`, `allocation` and `kbd`. Their records live in the [component contract](style/components/contract.json); this guide owns their anatomy, native baseline, script boundary, fallback and evidence scope. Their classes ship in [wireframe.css](../assets/wireframe.css). No recipe file or runtime helper ships for them: compose the markup below in the artifact and keep behavior in the artifact controller.

Use one outer task card with `reading-flow__root` for nested prose. The patterns own their internal flow and add no card margins of their own.

## evidence-comparison

Anatomy: `div.comparison__root > div.comparison__grid`, with one child per record. Each child names its record in a heading, then lists values with their state and provenance as text (a `badge__root` may carry the state; it does not replace the text). For multiline records use `table.table__root[data-align=start]` inside each column so row headers and values share the top rail.

Native: ordinary headings, lists or tables. `comparison__root` is an inline-size container; below 48rem the grid stacks the two columns into one, and every value stays visible.

JavaScript: none ships. The application owns record selection, evidence states and any escaping of record text it inserts.

Fallback: without script the two records render as static columns, stacked in a narrow region.

Evidence: CSS and markup read against `wireframe.css`; no engine rendered this pattern in this corpus, so stacking and badge alignment are unverified.

## interval-timeline

Anatomy: a list or group (`intervals__root`, unstyled) of native `button.interval__option` elements. Each button holds its time label and uncertainty as text, then `span.interval__track[aria-hidden=true] > span.interval__fill`. The fill's inline start and size come from the interval's numeric start and span over the domain, set as inline `inset-inline-start` and `inline-size` percentages, independent of label or control width. Mark an uncertain interval with `data-uncertain=true` (dashed fill) and the selected one with `aria-pressed=true`.

Native: buttons give focus, activation and pressed state; the track is decorative and the text carries the meaning.

JavaScript: none ships. The application handles activation (for example through a `data-interval-id` on each button), keeps selection and focus in its own state and sets `aria-pressed`. Never infer a missing reading or a safety decision from the drawing.

Fallback: without script the intervals remain a readable list of labelled buttons with static tracks; selection does not change.

Evidence: CSS and markup read against `wireframe.css`; no engine rendered this pattern in this corpus, so track proportion and the pressed and uncertain paint are unverified.

## allocation

Anatomy: `fieldset.allocation__root` (unstyled) with a `legend` naming the total, one labelled whole-number input per part (compose `field__root` from the fields family) and a total feedback line in `role=status` text.

Native: fieldset and legend group the parts; `input[type=number][min=0][step=1]` with associated labels gives each part its name and numeric entry.

JavaScript: none ships. The application validates on attempt and again at commit: a nonnegative safe integer total, every part a nonnegative integer (no blank, negative, fractional or overflow value) and an exact sum. It does not mutate drafts while validating, owns when errors appear and gates commit, and binds the decision to the source revision.

Fallback: without script the fieldset still submits its parts; the total is not checked until the application validates.

Evidence: markup read only; `allocation__root` has no styles, and no engine rendered this pattern in this corpus.

## kbd

Anatomy: native `kbd.kbd__root` for a key or a whole chord. One cap may show plus-separated keys, such as `⌘+K`, with an expanded accessible name. `span.kbd-group__root` wraps several caps and wraps between caps, never inside a chord.

Native: passive content. No tabindex, action binding or button role; for an interactive chip or button use the actions family.

JavaScript: none. A kbd cap displays an input hint and registers no shortcut.

Fallback: plain `kbd` text in the monospace font when the stylesheet does not load.

Evidence: CSS read against `wireframe.css` (badge sizing: minimum square 2n, type n+4, zero block padding and d/2 inline padding inclusive of the border); no engine rendered this pattern in this corpus.
