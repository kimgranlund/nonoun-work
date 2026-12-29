---
name: svg-figure-authoring
description: Make an SVG figure from a short JSON file or a small module, with a computed layout and automatic checks (diagram, flow chart with lanes, exact geometric drawing). Use for "draw this process", "a diagram for the docs", "show how this curve is built". NOT for a map of a whole system (context:system-atlas), icons (ui-iconographer), component showcases (ui-showcase-bento) or charts of data.
---

# SVG figure authoring

You describe what a figure says; the command computes where everything goes, writes one standalone SVG for light and dark, and reports what is wrong with it. Node.js 22 or later is all it needs: no packages, no network. Never place boxes and arrows of a diagram by hand in SVG, and never correct the SVG afterwards: change the source.

## Choose the source

| The figure shows | Write | Start from |
|---|---|---|
| Parts and how they connect, in places you choose | a JSON spec, `"kind": "diagram"` | [weather-station.json](assets/examples/weather-station.json) |
| Steps in an order, decisions, who does what | a JSON spec, `"kind": "flowchart"` | [library-loan.json](assets/examples/library-loan.json) |
| Exact geometry: curves, tangents, computed points | a module with `build({ g, s })` | [point-on-a-curve.mjs](assets/examples/point-on-a-curve.mjs) |

Prefer a spec. A spec is only data, so one from somebody else is safe to render. A module is code: run only modules you trust.

Something else fits better when the figure is a map of a whole repository or agent system (`context:system-atlas`), an icon (`ui-iconographer`), a sheet of interface components (`ui-showcase-bento`), or a chart of measured values (a charting tool).

## Make one

1. Write down the one sentence a reader should conclude. It becomes `desc`, which a screen reader reads.
2. Copy the nearest example into the project and change it. Keep a figure under about twelve boxes; split a larger one.
3. Render it. `<skill>` is the folder of this file:

   ```sh
   node <skill>/scripts/figure.mjs render --spec figures/loan.json -o figures/loan.svg
   ```

   For a module, write `--module figures/curve.mjs` in place of `--spec`. Each problem comes with its fix. Exit code 0 means none, 1 means the SVG was written and has findings, 2 means nothing was written.
4. Correct the source until there is no finding. Accept one with an `allow` entry only when the figure is right as it is: [checks](references/authoring-guide.md#checks).
5. Open the SVG in a browser and look at it, in light and in dark. The checks see overlaps and loose ends, not whether the figure explains anything. Label widths are estimates.

## Keep figures in a project

Put the sources of a project into one folder and use the whole folder at once. `build` writes each `.svg` beside its source; `check` writes nothing and fails when an `.svg` no longer matches, so it fits a test run:

```sh
node <skill>/scripts/figure.mjs build --figures figures --style figures/style.json
node <skill>/scripts/figure.mjs check --figures figures --style figures/style.json
```

`--style` lays the project's font, colours and classes over the default ones. The skill's own folder stays as it is: the command refuses to write there.

## Read on for

- [Specs](references/authoring-guide.md#specs): every key of both kinds, sides, lanes, ranks.
- [Modules](references/authoring-guide.md#modules): the drawing kit `s` and the geometry `g`.
- [Style](references/authoring-guide.md#style): the style file and its classes.
- [Checks](references/authoring-guide.md#checks): the rules, and how to accept one finding.
- [Limits](references/authoring-guide.md#limits): what the layout and the checks do not do.
