---
name: svg-figure-authoring
description: Make an SVG figure from a short JSON file or a small module, with a computed layout and automatic checks (diagram, flow chart with lanes, exact geometric drawing). Use for "draw this process", "a diagram for the docs", "show how this curve is built". NOT for a map of a whole system (context:system-atlas), icons (ui-iconographer), component showcases (ui-showcase-bento) or charts of data.
---

# SVG figure authoring

Describe the figure in a source file. The command lays it out, writes one standalone SVG for light and dark, and reports problems. It needs only Node.js 22 or newer. Never place boxes and arrows by hand or edit the SVG. Correct the source.

## Choose the source

| The figure shows | Write | Start from |
|---|---|---|
| Parts and how they connect, in places you choose | a JSON spec, `"kind": "diagram"` | [weather-station.json](assets/examples/weather-station.json) |
| Steps in an order, decisions, who does what | a JSON spec, `"kind": "flowchart"` | [library-loan.json](assets/examples/library-loan.json) |
| Exact geometry: curves, tangents, computed points | a module with `build({ g, s })` | [point-on-a-curve.mjs](assets/examples/point-on-a-curve.mjs) |

Prefer a data spec. A module runs code, so use only trusted modules.

## Make one

1. Write the takeaway in `desc`. For a process, name each step, who does it and where each branch goes. Supply this text alongside the SVG or as alt text when embedding it as an image.
2. In your project create `figures/`. For a flowchart copy `assets/examples/library-loan.json` there as `loan.json`. Edit the title, description, lanes and nodes. Connect node IDs with `from` and `to` in `edges`. Split figures over about twelve boxes.
3. From the project root, set the shell variable `skill` to the absolute folder containing this file. Render with Node:

   ```sh
   node "$skill/scripts/figure.mjs" render --spec figures/loan.json -o figures/loan.svg
   ```

   For a module replace the entire `--spec figures/loan.json` pair with `--module figures/curve.mjs` and change the output to `figures/curve.svg`. Exit 0 means clean, 1 means findings with output, 2 means no output.
4. Correct the source until there is no finding. Accept one with an `allow` entry only when the figure is right as it is: [checks](references/authoring-guide.md#checks).
5. Open the SVG in a browser and look at it, in light and in dark. The checks see overlaps and loose ends, not whether the figure explains anything. Label widths are estimates.

## Keep figures in a project

Keep only figure sources in this folder. Both commands read every top-level `.json` and `.mjs`. `build` writes the SVG beside each source. `check` writes nothing and fails on findings or stale or missing SVGs:

```sh
node "$skill/scripts/figure.mjs" build --figures figures
node "$skill/scripts/figure.mjs" check --figures figures
```

For custom styles, add `--style figures/style.json` to all three commands after creating the [style file](references/authoring-guide.md#style). Otherwise it counts as a figure. Keep output outside the skill folder.

## Read on for

- [Specs](references/authoring-guide.md#specs): every key of both kinds, sides, lanes, ranks.
- [Modules](references/authoring-guide.md#modules): the drawing kit `s` and the geometry `g`.
- [Style](references/authoring-guide.md#style): the style file and its classes.
- [Checks](references/authoring-guide.md#checks): the rules, and how to accept one finding.
- [Limits](references/authoring-guide.md#limits): what the layout and the checks do not do.
