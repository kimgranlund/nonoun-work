# Checking sizes against the project's own rule

Many projects already compute their lengths: a unit, and a formula for a height, a padding or a line height. `scripts/rule.mjs` reads that rule as data, computes every size in use again and names the ones that do not follow. It changes no value and proposes no new system; for that, use `fit.mjs` ([fit.md](fit.md)).

A size can follow the rule and still be too small to read or to press. The check says nothing about that. Test the least size with `min-size` in [neighbours.md](neighbours.md), and large text in [conditions.md](conditions.md).

```sh
node <this skill>/scripts/rule.mjs lengths.json
```

It takes `--rule <file.json>` and `--json`.

## Before you start

Look for what the project already has: a written rule, a tokens file, a list of sizes, a check of its own. Write its rule down as it is, take its sizes from its own list, keep its check running, and say which of the two found a fault. Ask when the text of the rule and its code disagree; do not choose.

## The rule

Put `ui-geometry.rule.json` in the folder the command runs in, or name a file with `--rule`.

```json
{
  "unit": "n / 2 - 3",
  "round": { "to": 1, "way": "nearest" },
  "roles": {
    "height": "8 * u",
    "card-depth": "4 * u",
    "radius": { "formula": "max(2, 1.25 * u)", "round": "none" },
    "line-height": { "formula": "1.5 * n", "round": { "to": 4, "way": "up" } }
  },
  "accepted": [
    { "id": "chip.height", "px": 26, "reason": "fits the 28px table row, agreed in issue 12" }
  ]
}
```

- `n` is the font size a size belongs to, in px, and `u` is the unit at that `n`. The formula of `unit` may use `n` only. A fixed unit is a number: `"4"`.
- A formula has numbers, `n`, `u`, `+ - * / ( )`, `min( , )` and `max( , )`. Anything else is refused with exit 2 and the place in the text. A formula is never run as code.
- `round` is part of the rule and must be there: `"none"`, or a step `to` in px and a `way`, `nearest` (a half goes up), `up` or `down`. A role can round in its own way. The unit is not rounded unless it has its own `round`: `{ "formula": "n / 2 - 3", "round": { "to": 1, "way": "nearest" } }`.
- The names of the roles are the project's own. Two rules for one kind of length are two roles, such as `line-height` and `line-height.compact`.
- `accepted` names a size that may differ, with its px and a reason. When the size changes, the entry no longer counts.

## The sizes

The file has the shape of `lengths.json` in [fit.md](fit.md): an `id`, a `role`, `px`, and `n` on the file or on the size. For a line height, `n` is the font size of that text. Collect it with `scripts/collect.js` or write it from the project's own list. Give a size without a known role no `role`, and its place in the code as `id`: it is then listed as a size that no rule covers. The check knows only the sizes in this file, so search the styles for lengths that have no name and add them.

## What it prints

For the rule above and six sizes:

```text
NOT ALL FOLLOW lengths.json by ui-geometry.rule.json
  follows    button.height | 32px | height at n 14, u 4: 8 * u, rounded to the nearest multiple of 1px
  follows    button.radius | 5px | radius at n 14, u 4: max(2, 1.25 * u), not rounded
  follows    title.line-height | 32px | line-height at n 20, u 7: 1.5 * n, rounded up to a multiple of 4px
  differs    body.line-height | 21px, the rule gives 24px (21px before rounding) | line-height at n 14, u 4: 1.5 * n, rounded up to a multiple of 4px
  accepted   chip.height | 26px, the rule gives 32px | reason: fits the 28px table row, agreed in issue 12
  no rule    src/card.css:12 padding | 13px, it has no role
  not used   role "card-depth": no size in the list has it, so its formula was not checked
not looked at: whether a size is large enough to read or to press: a size can follow the rule and still be too small; whether the rule itself is a good one; sizes that are not in the list of sizes; a size next to its neighbour (neighbours.mjs); the page when it is narrow, low or has large text (conditions.mjs)
6 sizes: 3 follow, 1 differ, 1 accepted, 1 without a rule
```

- A size follows when it is within 0.03px of the computed one: browsers place lengths on steps of 1/64px, and the collector keeps two decimals.
- Exit 0: every size follows or is accepted. Exit 1: a size differs or has no rule, or there is only a proposal. Exit 2: it could not run, with the reason.
- `not looked at` also repeats what the collector left out or did not find. Repeat that line in your report.

## Without a rule

The command proposes a rule from the sizes, marks it `PROPOSED, NOT CHECKED`, says how many sizes each formula explains, and ends with exit 1. It writes no file. For the same six sizes:

```text
PROPOSED, NOT CHECKED lengths.json, no rule file (ui-geometry.rule.json) in /work/acme
  proposal   unit u: 2px
  proposal   height: 16 * u, not rounded | explains 1 of 2 sizes
  proposal   radius: 2.5 * u, not rounded | explains 1 of 1 size
  proposal   line-height: 10.5 * u, not rounded | explains 1 of 2 sizes
  no rule    chip.height | 26px | the proposal gives 32px
  no rule    title.line-height | 32px | the proposal gives 21px
  no rule    src/card.css:12 padding | 13px | it has no role
  to use it, ask which formulas are meant and keep those in ui-geometry.rule.json:
{
  "unit": "2",
  "round": "none",
  "roles": {
    "height": "16 * u",
    "radius": "2.5 * u",
    "line-height": "10.5 * u"
  }
}
not looked at: whether a size is large enough to read or to press: a size can follow the rule and still be too small; whether the rule itself is a good one; sizes that are not in the list of sizes; a size next to its neighbour (neighbours.mjs); the page when it is narrow, low or has large text (conditions.mjs)
the proposal explains 3 of 6 sizes: nothing was checked and nothing was written
```

It takes the unit from `fit.mjs`. Per role it tries a multiple of `u`, one fixed size, a multiple of `n` and a line in `n`, and keeps the simplest one that explains the most sizes. A formula that explains 1 of 1 size says little: give sizes at two or more font sizes. A proposal describes what is there, faults included, so ask which formulas are meant before you save it.

## Checks

`node --test scripts/rule.test.mjs` checks the formulas, the rounding, the four lists, the proposal and the command, and that the two outputs above are what the command prints.
