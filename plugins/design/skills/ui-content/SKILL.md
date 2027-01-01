---
name: ui-content
description: Print values and labels in a UI so they read and line up (tabular figures, true minus, units, fixed widths); NOT type sizes (ui-geometry). Write or review headings, labels, instructions and recovery messages. Use before building a readout, meter, table column or axis. NOT for colours (ui-colors), paint (ui-materials), announcements (ui-interaction-dev) or long-form copy.
---

# UI content

The words and characters a UI shows: how a value prints, what a control is called and how a step is written. Read only
the guide for the job in hand.

| Job | Read |
|---|---|
| Print a number, unit, size, time or count, or keep a readout from changing width | [Values](references/values.md) |
| Name a control, heading or state, or tell two actions apart | [Labels](references/labels.md) |
| Write steps, help, an agent's reply or a recovery message, or run a full review | [Instructions](references/instructions.md) |

A readout needs both its number and its name: read Values, then Labels.

## When rules conflict

The order is: accuracy and safety, accessibility, the product's own terms and casing, the project's voice, then this
skill's defaults. A project with no written voice uses the defaults as they are.

A project may keep its voice in a `voice.manifest.json`, at its top or in the product's folder. Then:

1. For a label, read what the file says for the surface `interface`; for a step, a reply or a message, `instructions`.
   Rules for other surfaces, such as `article` or `title`, never apply here.
2. `scripts/words.mjs` finds the file by itself, or takes it as `--voice <file>`. It uses the project's terms, casing and
   rules in place of its own defaults, and prints what only a reader can judge. A broken file exits 2: fix it first.
3. A voice cannot make a claim true, remove a warning, or allow a label that does not say what it does.
   A product name in it with the word click is flagged too, unless you pass the name with `--term`.

## Quick edit

For one label or one message, answer three questions, then return the new words and anything still unverified:

1. From these words alone, can the reader predict what happens or what to enter?
2. Do the words match what the product does in this state?
3. Does each thing have the same name here as everywhere else?

For a release or a whole flow, use the [full review](references/instructions.md#full-review).

## Checks

Use Node.js 22 or newer for the bundled scripts.

- `node scripts/words.mjs label|instruction "<text>"` checks one text for the faults a script can find. Exit 1 means a fault.
- `node scripts/check.mjs` checks this skill, and needs nothing installed.
- `node scripts/check-examples-browser.mjs [draft|dimensions] [<project>]` runs the examples in a real page. It is optional
  and needs a project with Playwright and its Chromium: name it, run from inside it, or put its `node_modules` in
  `NODE_PATH`. Without Playwright it exits 2, never a pass.

## Boundaries

This skill decides the words and characters shown, and the width a value takes. It does not decide:

- type sizes, line heights and the box around the text (`ui-geometry`)
- ink colour (`ui-colors`) and paint (`ui-materials`)
- keyboard and focus behaviour, announcements and date entry (`ui-interaction-dev`)
- a brand's voice, or long-form copy

Those skills are optional. Without them the text is still complete, and the areas above are left unchecked: say so.
