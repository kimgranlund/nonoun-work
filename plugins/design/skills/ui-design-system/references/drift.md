# Compare what the guide and the product show

`scripts/drift.mjs` opens the same control in the guide and in the running product, puts both into the same state, and compares what the browser shows. It also lists copies in the guide that could be loaded from the product. It changes neither.

Contents: [Start with a few pairs](#start-with-a-few-pairs) · [Keep a list](#keep-a-list) · [Use the list you have](#use-the-list-you-have) · [States and themes](#states-and-themes) · [Read the report](#read-the-report) · [Accept a difference](#accept-a-difference) · [Copies](#copies) · [What it does not see](#what-it-does-not-see)

Look first at what the project has. A visual test or script of its own that already compares the two stays in charge: run it, and use this command for the states, themes and widths it leaves out.

## Start with a few pairs

Run it in the project. `<skill>` is the folder of this skill. Playwright 1.49 or later and its browser come from the project; name another folder with `--playwright`.

```sh
node <skill>/scripts/drift.mjs --pair 'guide.html .save => http://localhost:5173/settings .app-save'
```

A pair is an address, a space and a selector for the guide, then ` => ` and the same for the product. Up to five `--pair` work without a file. An address is a URL, or a file relative to the current folder. Pairs are compared at rest, hovered, focused and pressed, in light and dark, 1280 px wide. Change that with `--states rest,hover`, `--themes light` or `--viewports 1280,600`.

`--engine firefox` or `webkit` uses another browser. `--timeout 10000` waits longer for a slow page. `--json` prints data.

## Keep a list

```sh
node <skill>/scripts/drift.mjs design/drift.json
```

```json
{
  "guide": "guide.html",
  "product": "http://localhost:5173/",
  "viewports": [1280, 600],
  "controls": [
    {
      "name": "Save button",
      "guide": { "selector": ".save" },
      "product": { "at": "settings", "selector": ".app-save" }
    }
  ]
}
```

- `guide` and `product` hold what all controls share: an address, or an object with `at`, `states`, `themes`, `do` and `shows`. A control adds to it, and its `at` is resolved against the shared one. Files are relative to the list.
- `states`, `themes` and `viewports` can stand in the list or in one control.
- A selector is one of Playwright's. It must find exactly one visible element.
- Add a width on each side of every breakpoint. A parent that squeezes a control only below 640 px is invisible at 1280.
- `do` holds steps that run before every state, such as opening a dialog: `{ "click": "#more" }`, `{ "hover": "#more" }`, `{ "fill": "#name", "text": "Ada" }` or `{ "press": "Enter" }`. `shows` is a selector that is visible afterwards.

## Use the list you have

If the project already lists its components, do not write a second list. Describe one entry of it under `from`:

```json
{
  "guide": "guide.html",
  "product": "product.html",
  "from": {
    "file": "parts.json",
    "items": "parts",
    "control": {
      "name": "{title}",
      "states": "{modes}",
      "guide": { "selector": "#{id}" },
      "product": { "selector": ".app-{id}" }
    }
  }
}
```

`file` is JSON, or a JavaScript module, which is run. `items` is the path to the list in it. `{path}` takes a value of the entry, also a nested one such as `{docs.selector}`. If the list is an object, `{key}` is the name of the entry. An entry without the value for an address or a selector is reported as not opened. [The fixture](../assets/drift/drift.json) reads one control this way.

## States and themes

`rest`, `hover`, `focus` and `pressed` are built in. `pressed` holds the pointer down and never lets go, so the control's action does not run. `focus` is focus as from the keyboard, with its ring. A control that moves away from the pointer is reported as not opened. Every other state needs a way to open it, and a side can also replace a built-in one:

```json
{
  "guide": {
    "selector": "#chip",
    "states": { "default": "rest", "chosen": { "selector": "#chip-chosen" } }
  },
  "product": {
    "selector": ".app-chip",
    "states": {
      "default": "rest",
      "chosen": { "do": [{ "click": ".app-chip" }], "shows": ".app-chip.is-chosen" }
    }
  }
}
```

- A name of a built-in state renames it.
- `selector` alone is a specimen that shows the state all the time.
- `do` needs `shows`. Without proof that the state opened, a menu that stayed closed would count as compared.

`light` and `dark` set the color scheme that the browser reports. If a side switches its theme with an attribute or class on the root element, say so: `"themes": { "dark": { "set": { "data-theme": "dark" } } }`. A `class` is added to those that are there. Any other theme needs such an entry, with `"colorScheme": "dark"` if it is a dark one. A `--pair` cannot say this. If the report asks whether the theme was switched, compare with `--themes light` or write a list.

## Read the report

| Line | Meaning |
|---|---|
| `DIFFERS` | One property in one state, theme and width, with both values |
| `accepted` | A difference somebody accepted, with the reason |
| `OUTDATED` | An accepted difference that no longer applies: it is gone, or one of its values changed |
| `not opened` | A state or a whole pair that was not compared, and why |
| `note` | Two states, or two themes, that look the same. Decide whether that is meant |
| `COPY`, `left out` | See [Copies](#copies) |

| Exit | Meaning |
|---|---|
| 0 | Every state opened, and nothing differs that is not accepted |
| 1 | `DIFFERS`, `OUTDATED` or `not opened` |
| 2 | A wrong argument or list, no Playwright, no browser, or a crash. Take nothing from it |

It compares the values the browser computed, so the same token name with another result is a difference. It reads text color, background, border, outline, shadow, opacity, filters, fill and stroke, type, padding, width and height, the text, and the role and name. `::before` and `::after` are read too. One color in two notations, such as hex and `oklch()`, is no difference.

## Accept a difference

```json
{
  "accepted": [
    {
      "control": "Save button",
      "state": "pressed",
      "theme": "dark",
      "viewport": 1280,
      "property": "background-color",
      "guide": "rgb(219, 234, 254)",
      "product": "rgb(147, 197, 253)",
      "reason": "agreed on Monday"
    }
  ]
}
```

Every field is required. An entry covers one property in one state, theme and width, and only while both values stay as they are. `--json` prints each difference in this form: copy it and add the reason. Ask the person who owns the design before accepting one. An agent does not accept a difference to turn the result green.

## Copies

Name the source files under `copies`, and the command lists what is written in both:

```json
{
  "copies": {
    "guide": ["guide.html"],
    "product": ["product.html", "product.css"],
    "records": [{ "text": "The first release had no draft at all.", "reason": "tells how release 1 was" }]
  }
}
```

- **Texts** of three words or more, between tags, in quotes, or in a Markdown line. Class names and comments are not counted.
- **Values**: custom properties with the same name and value, and colors.
- **Formulas**: `calc()`, `clamp()`, `min()`, `max()`, `color-mix()` and calls of `Math`.

Each line names the first place on both sides. For each one, ask whether the guide can load it from the product. A copy does not change the exit code, because some are right. If one records how things were, leave it out with a `text` or a `file` (relative to the list) and a reason. The report still counts it.

## What it does not see

- Whether anything happens when a control is used. It only looks; [`press.mjs`](press.md) uses them.
- Controls, states, themes and widths that the list does not name. The report ends with the ones it looked at.
- The elements inside a control. The report counts them. Give an icon or a label its own entry if its paint matters.
- What lies behind or over a control, a gradient or shadow that is written differently but looks the same, and which font of a list was drawn.
- Two colors outside sRGB in different notations, when they become the same color inside it.
- A copy that has already changed on one side, a short label, and a length without a name. The comparison finds the first one if a named control shows it.
- A page behind a sign-in, unless the steps sign in, and a control in an `iframe`: open that page by its own address.
- A change that comes late. A control that reads the same twice, 50 ms apart, counts as at rest.
- A mistake that the guide and the product share, except two states that look the same.

A green result is a matched comparison of the listed states. [Say what was measured](conformance.md#say-what-was-measured) covers how to report it.

## Check a spacing relationship

Run `node scripts/drift.mjs assets/drift/spacing.json --playwright <project>` from the skill folder. Independent expected values come from the linked profile. Compare a 32px and a 40px button and the same toolbar at standard and roomy spacing. Change the product's large button to a fixed 8px column gap to see the fault.

- Give each part a distinct control name such as “Add / icon to label”. Set `traceGap: true` on that control to compare the computed column gap. Measure the row separately. Use the anatomy check for actual icon edges when a cell includes whitespace.
- In a side's theme, `rendered` accepts the same list of selector, computed property and value as a journey. Pick an independent sign of the finished theme, such as the toolbar gap while checking the icon gap. The browser waits for two matching frames. A timeout means the state did not open.
- The product report includes the winning declaration when readable. The optional trace temporarily changes one declaration at a time in an isolated browser context and restores it immediately. Inaccessible sheets or transitions can leave the source unavailable.
- An intentional text-step gap belongs in `accepted` with the exact part, state, theme, viewport, property, guide and product values and a reason. A corrected control makes the exception stale.
