# Trying a page under difficult conditions

`scripts/conditions.mjs` opens a page as it is, then narrow, in a narrow container, with large text, with long labels and in a low window. It names what breaks and the smallest case that breaks it. It repairs nothing.

```sh
node <this skill>/scripts/conditions.mjs http://localhost:5173/
```

An address or an HTML file is enough; several are tried in turn. Run it from a project that has Playwright installed, or name one with `--playwright <folder>`. `--wait <ms>` waits longer after loading (500 by default) for a page that fills itself, and `--json` prints data. A page takes about ten seconds, because every condition loads it afresh.

Exit 0: every page was tried and has no fault. Exit 1: a fault, a page that was not checked, or a size the page did not take. Exit 2: it could not run, with the reason.

## Conditions

The normal page is 1280 × 800. One thing changes at a time.

| Condition | Values | What changes | What is read back |
|---|---|---|---|
| `narrow-window` | 768, 480, 320 px | The window's width | The window's width |
| `narrow-container` | 640, 320 px | The width of `main`, or of `body` without one; the window stays wide | The container's width |
| `large-text` | 150, 200 % | The font size of every element, from what it was. A length in px stays, also a line height | The size of every text on the page |
| `long-labels` | 200 % | The words of buttons, links, labels, legends and table headings, repeated to that length | The number of characters |
| `low-window` | 480, 320 px | The window's height | The window's height |

Every line prints the width, the height and the text size that were read back from the page. Text size is the one most characters have. When a value differs from the one asked for, the line says so, nothing under that condition is judged, and the run fails.

### Which window widths are tried?

The three widths above are the starting list. Before narrowing the window, the command reads the document's style sheets once, including imports, nested rules and adopted sheets. For a media query such as `(width < 600px)` it also tries 601, 600 and 599px. That catches a 700px navigation bar that shrinks below 600px and fits at all three usual widths. A fractional boundary gets the nearest whole pixel on each side.

It reads `min-width`, `max-width`, `width` and ranges such as `(35em <= width < 40rem)` in px, em or rem. Both font units use Chromium's initial 16px, even if the page sets a different root size. Automatic widths stay between 320 and 1280px inclusive. The normal size already covers 1280px. A query contributes widths even if another condition, such as print, keeps it from applying.

The command keeps up to 32 distinct widths below normal, taking the three defaults first, then the project's additions, then media queries. Within each group wider widths come first. It tries the selection from wide to narrow. Including the extra steps to locate faults, it reads at most 64 widths below normal. The page's `not looked` lines name skipped widths and sheets the browser would not let it read. If a boundary is still uncertain, the report gives the failing and passing widths it actually read. To check omitted widths, use `off` and `add` together as below. Turning off `narrow-window` also turns off discovery.

The scan can miss calculated lengths, other units, container queries, changes driven by script, and rules loaded later. A fault can still lie between two readings. Add widths for these cases or for devices narrower than 320px.

## Findings

| Finding | When |
|---|---|
| sideways scrolling | The window, or the container under `narrow-container`, scrolls sideways or is overrun by 1px or more. The outermost elements that stick out are named. An inner area that scrolls by itself is no fault |
| clipped text | A line loses more than 1px of its length or a quarter of its text size in height, and no scrolling shows it. An ellipsis counts, and is mentioned. So does text that the normal page showed and that is now cut away whole |
| overlapping controls | Two controls, each with its own label, cover each other by more than 1px both ways. Not a button set in its field, nor a fixed or sticky bar over the page |
| control out of reach | The normal page could bring the middle of the control into the window, and now no scrolling does |
| touch areas that meet | A target under 24px has another within the 24px circle around its middle, or two enlarged areas cross ([WCAG 2.2, 2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)). Links in a sentence are exempt, and larger parts may be joined |

When a tried value shows a fault, the command reads more sizes on its milder side. Every fault that any read shows is followed that way, until the sizes read with it and without it are one pixel or one percent apart or the width limit is reached, also a fault that is gone again at the tried value. Every condition first reads its own start, so both sides of the line were read with the same rule: `fails from 599px, fine at 600px`. A container that is overrun at its own width is listed as `fails at the normal size`. The size named is the mildest one that was read with the fault. A fault of the normal page is listed once, under `normal`.

```text
FAULTS file:///.../sideways.html
  tried      narrow-window 480px | 480 × 800, text 16px | 1 fault
  fault      narrow-window | 599 × 800, text 16px | sideways scrolling: #banner sticks out 1px | fails from 599px, fine at 600px
```

## A page that is not the one you asked for

These are printed as `NOT CHECKED`, never as fine: a page that does not open or answers 400 or more, an empty page, and a login. A login is a visible password field, a move to an address with a word such as `login`, `sign-in` or `sso`, an answer 401 or 403, or a title or main heading that starts with "Log in" or "Sign in". A login that has neither a password field nor one of these words is not recognised, in English or in any other language: a page with "Welcome back", an email field and a button counts as the page you asked for. Look at a page behind a login yourself before you trust `FINE`. The command does not log in.

## The project's own list

Put `ui-geometry.conditions.json` in the folder the command runs in, or name a file with `--project <file.json>`. Every key is optional, and an unknown one is refused.

```json
{
  "pages": ["http://localhost:5173/", "http://localhost:5173/orders"],
  "container": "#content",
  "off": ["low-window", "narrow-window"],
  "add": { "narrow-window": [600, 360], "large-text": [130] },
  "exceptions": [
    { "element": "#seating-plan", "condition": "narrow-container", "reason": "A plan is read by panning" }
  ]
}
```

- `pages` are tried when the command names none.
- `container` is a selector for one element.
- `off` removes our values for a condition, and `add` adds the project's own. With both, only the project's values are tried, as for `narrow-window` here.
- An exception names one element, one condition (or `normal`) and a reason. It covers every finding on that element under that condition. The finding stays in the output with its reason and no longer fails the run. A selector that names several elements is not used, and an exception that nothing needed is listed.

Before the first run, look for what the project already has: a list of routes, breakpoints, a check of its own. Take the addresses and the values from there into this file, keep the project's check running, and say which of the two found a fault.

## What it does not look at

The end of the output lists it: colours, closed menus and dialogs, what an inner scroll area or a fixed bar covers, two conditions at once, a fault that shows only at sizes between two that were read, other browsers than Chromium, a login without a password field and a login word, frames and shadow roots, conditions that are off or had nothing to change, and pages of the project file that were not tried. Repeat that list in your report. Open a dialog by its own address, or say that it was not tried.

## Checks

`node --test scripts/conditions.test.mjs` checks the rules, the narrowing and the command without a browser. `node scripts/check-conditions-browser.mjs --playwright <project>` opens the pages in `scripts/fixtures/conditions/`, each with one planted fault and one with none, and checks what is read in a page, in about a minute.
