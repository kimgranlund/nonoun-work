# Checking a length against its neighbour

A length can be right by itself and wrong beside the part next to it. `scripts/neighbours.mjs` checks named pairs of parts on the page as it is shown, then narrow, in a narrow container, with large text, with long labels and in a low window ([conditions.md](conditions.md)). It repairs nothing and checks no single value.

```sh
node <this skill>/scripts/neighbours.mjs http://localhost:5173/
```

It takes `--playwright <folder>`, `--wait <ms>`, `--json` and `--project <file.json>` as `conditions.mjs` does, and reads the same project file: its pages, its container and the conditions it turns off or adds. Its exceptions do not count here.

## Relations

| Relation | Tolerance | Holds when |
|---|---|---|
| `corner` | 0.25 px | One inside the other: the inner corner is the outer corner less the distance between them, at every corner that lies within the outer curve. Beside each other: the second is not rounder than the first. Name the outer part, or the one that opens the other, first |
| `left-edge` | 0.5 px | Both start at the same place. `"read": "text"` compares the words, `"read": "box"` the boxes |
| `right-edge` | 0.5 px | Both end at the same place, read the same way |
| `baseline` | 0.5 px | The first line of text in each stands on the same line |
| `same-height` | 0.5 px | Both boxes are equally high |
| `min-distance` | 0.1 px | The boxes are at least `min` px apart, edge to edge |
| `min-size` | 0.1 px | Both boxes are at least `min` px wide and high |

A corner is read as it is drawn: 999px on a field of 32px counts as 16px. A distance runs from the outside of one box to the outside of the other, so a border is part of it.

## The pairs file

Put `ui-geometry.neighbours.json` in the folder the command runs in, or name a file with `--pairs <file.json>`. An unknown key or relation is refused.

```json
{
  "tolerance": { "left-edge": 1 },
  "pairs": [
    { "relation": "corner", "parts": ["#shop", "#shop-list"] },
    { "relation": "left-edge", "parts": ["#title", "#intro"], "read": "text" },
    { "relation": "min-distance", "parts": ["#save", "#cancel"], "min": 8 },
    { "relation": "same-height", "parts": ["#save", "#cancel"], "tolerance": 2 }
  ]
}
```

Each part is a selector for one element; one that names several stops the page as `NOT CHECKED`. The tolerance of a pair wins over the one of the file, and that one over ours.

Before you write it, look for what the project already has: a list of components, a check of its own. Take the pairs and the tolerances from there, keep the project's check running, and say which of the two found a fault.

## Without a pairs file

The command proposes pairs, marks them `PROPOSED, NOT CHECKED` and ends with exit 1. It writes no file: it prints the lines to keep. It proposes a rounded part in a rounded part, a part and what it opens (`aria-controls`, `popovertarget`), and neighbours in one parent whose text starts, baselines or control heights are at most 4px apart. What is off now comes first. A proposal is a guess: ask which ones are meant before you save them.

## What it prints

```text
FAULTS file:///.../faults.html
  tried      narrow-window 480px | 480 × 800, text 16px | 0 hold, 8 faults, 1 not there
  fault      narrow-window | 900 × 800, text 16px | same-height #plan and #side: 40px and 44px high | tolerance 0.5px | fails from 900px, fine at 901px
  not there  same-height #plan and #side | #side is not shown | narrow-window 480px, narrow-window 320px
```

- A pair is `not there` when a part is missing, hidden or without text, or when no corner of the inner part lies within an outer corner. It is never counted as holding, and a page with one says `NOT ALL THERE`, not `FINE`.
- A fault of the normal page is listed once, under `normal`. Another one is followed to the mildest size that shows it.
- Exit 0: every pair held wherever it was there. Exit 1: a fault, a page that was not checked, a pair that was never there, or proposals only. Exit 2: it could not run, with the reason.

## What it does not look at

The end of the output lists it: pairs that are not named, the text inside a field, a part that is scaled or turned, a corner that the outer part cuts off, whether something covers a part, two conditions at once, sizes between two that were read, other browsers than Chromium, frames and shadow roots. Repeat that list in your report.

## Checks

`node --test scripts/neighbours.test.mjs` checks the relations and the command without a browser. `node scripts/check-conditions-browser.mjs --playwright <project>` opens the pages in `scripts/fixtures/neighbours/`: one with a planted fault per pair, one with none.
