# Review patterns

Four component families for review artifacts: `evidence-comparison`, `interval-timeline`, `allocation` and `kbd`. Their records live in the [component contract](style/components/contract.json); this guide owns their anatomy, native baseline, script boundary, fallback and evidence scope. Their classes ship in [wireframe.css](../assets/wireframe.css). No recipe file or runtime helper ships for them: compose the markup below in the artifact and keep behavior in the artifact controller.

Use one outer task card with `reading-flow__root` for nested prose. The patterns own their internal flow and add no card margins of their own.

## evidence-comparison

Anatomy: `div.comparison__root > div.comparison__grid`, with one child per record. Each child names its record in a heading, then lists values with their state and provenance as text (a `badge__root` may carry the state; it does not replace the text). For multiline records use `table.table__root[data-align=start]` inside each column so row headers and values share the top rail.

```html
<div class="comparison__root">
  <div class="comparison__grid">
    <section>
      <h3>Record A: ledger export, 2 November</h3>
      <table class="table__root" data-align="start">
        <tbody>
          <tr><th scope="row">State</th><td><span class="badge__root">Matched</span> Matched, from the ledger export</td></tr>
          <tr><th scope="row">Amount</th><td>1,240.00 EUR, from invoice 4471 line 3</td></tr>
        </tbody>
      </table>
    </section>
    <section>
      <h3>Record B: bank statement, 3 November</h3>
      <table class="table__root" data-align="start">
        <tbody>
          <tr><th scope="row">State</th><td><span class="badge__root">Disputed</span> Disputed, from the bank statement</td></tr>
          <tr><th scope="row">Amount</th><td>1,204.00 EUR, from statement entry 88</td></tr>
        </tbody>
      </table>
    </section>
  </div>
</div>
```

Native: ordinary headings, lists or tables. `comparison__root` is an inline-size container; below 48rem the grid stacks the two columns into one, and every value stays visible.

JavaScript: none ships. The application owns record selection, evidence states and any escaping of record text it inserts.

Fallback: without script the two records render as static columns, stacked in a narrow region.

Evidence: `scripts/check-review-patterns.mjs` renders the fence above with `wireframe.css` at 390 px and 1100 px in headless Chromium, and through Playwright in Chromium, Firefox and WebKit (`scripts/check-design-browser.sh`): no overflow, the records side by side at 1100 px and stacked at 390 px, each badge no wider than its content.

## interval-timeline

Anatomy: a list or group (`intervals__root`, unstyled) of native `button.interval__option` elements. Each button holds its time label and uncertainty as text, then `span.interval__track[aria-hidden=true] > span.interval__fill`. The fill's inline start and size come from the interval's numeric start and span over the domain, set as inline `inset-inline-start` and `inline-size` percentages, independent of label or control width. Mark an uncertain interval with `data-uncertain=true` (dashed fill) and the selected one with `aria-pressed=true`.

```html
<div class="intervals__root" role="group" aria-label="Sensor readings, 08:00 to 24:00">
  <button type="button" class="interval__option" data-interval-id="r1" aria-pressed="true">
    <span>08:00 to 10:30, measured</span>
    <span class="interval__track" aria-hidden="true"><span class="interval__fill" style="inset-inline-start:0%;inline-size:15.625%"></span></span>
  </button>
  <button type="button" class="interval__option" data-interval-id="r2" data-uncertain="true" aria-pressed="false">
    <span>12:00 to 16:00, estimated within 30 minutes</span>
    <span class="interval__track" aria-hidden="true"><span class="interval__fill" style="inset-inline-start:25%;inline-size:25%"></span></span>
  </button>
  <button type="button" class="interval__option" data-interval-id="r3" aria-pressed="false">
    <span>18:00 to 24:00, measured</span>
    <span class="interval__track" aria-hidden="true"><span class="interval__fill" style="inset-inline-start:62.5%;inline-size:37.5%"></span></span>
  </button>
</div>
```

Native: buttons give focus, activation and pressed state; the track is decorative and the text carries the meaning.

JavaScript: none ships. The application handles activation (for example through a `data-interval-id` on each button), keeps selection and focus in its own state and sets `aria-pressed`. Never infer a missing reading or a safety decision from the drawing.

Fallback: without script the intervals remain a readable list of labelled buttons with static tracks; selection does not change.

Evidence: `scripts/check-review-patterns.mjs` renders the fence above with `wireframe.css` at 390 px and 1100 px in headless Chromium, and through Playwright in Chromium, Firefox and WebKit (`scripts/check-design-browser.sh`): no overflow, each fill placed and sized by its inline percentages of the track, the uncertain fill dashed and the pressed border in `--ui-ink`.

## allocation

Anatomy: `fieldset.allocation__root` (unstyled) with a `legend` naming the total, one labelled whole-number input per part (compose `field__root` from the fields family) and a total feedback line in `role=status` text.

```html
<fieldset class="allocation__root">
  <legend>Allocate 12 review hours</legend>
  <div class="field__root"><label for="allocation-design">Design</label><input id="allocation-design" type="number" min="0" step="1" value="5"></div>
  <div class="field__root"><label for="allocation-build">Build</label><input id="allocation-build" type="number" min="0" step="1" value="4"></div>
  <div class="field__root"><label for="allocation-test">Test</label><input id="allocation-test" type="number" min="0" step="1" value="3"></div>
  <p role="status">12 of 12 hours allocated.</p>
</fieldset>
```

Native: fieldset and legend group the parts; `input[type=number][min=0][step=1]` with associated labels gives each part its name and numeric entry.

JavaScript: none ships. The application validates on attempt and again at commit: a nonnegative safe integer total, every part a nonnegative integer (no blank, negative, fractional or overflow value) and an exact sum. It does not mutate drafts while validating, owns when errors appear and gates commit, and binds the decision to the source revision.

Fallback: without script the fieldset still submits its parts; the total is not checked until the application validates.

Evidence: `scripts/check-review-patterns.mjs` renders the fence above with `wireframe.css` at 390 px and 1100 px in headless Chromium, and through Playwright in Chromium, Firefox and WebKit (`scripts/check-design-browser.sh`): no overflow, each part a grid `field__root` with its input below its label. `allocation__root` has no styles of its own.

## kbd

Anatomy: native `kbd.kbd__root` for a key or a whole chord. One cap may show plus-separated keys, such as `⌘+K`, with an expanded accessible name. `span.kbd-group__root` wraps several caps and wraps between caps, never inside a chord.

```html
<p>Open the command menu with <kbd class="kbd__root">⌘+K</kbd> (Command K).</p>
<span class="kbd-group__root"><kbd class="kbd__root">Shift</kbd><kbd class="kbd__root">⌘+⌥+P</kbd><kbd class="kbd__root">Esc</kbd></span>
```

Native: passive content. No tabindex, action binding or button role; for an interactive chip or button use the actions family.

JavaScript: none. A kbd cap displays an input hint and registers no shortcut.

Fallback: plain `kbd` text in the monospace font when the stylesheet does not load.

Evidence: `scripts/check-review-patterns.mjs` renders the fence above with `wireframe.css` at 390 px and 1100 px in headless Chromium, and through Playwright in Chromium, Firefox and WebKit (`scripts/check-design-browser.sh`): no overflow, each cap one line `--g-icon` high and at least square in the monospace font (badge sizing: minimum square 2n, type n+4, zero block padding and d/2 inline padding inclusive of the border), and the group a wrapping flex row.
