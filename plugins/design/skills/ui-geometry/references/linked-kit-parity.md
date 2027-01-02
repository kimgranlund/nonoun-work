# Measure two kits against one ruler

Keep three sources separate. The Affine preset still targets the historical 0.45.0 fixture. [Published defaults](published-defaults.json) measure Affine 0.56.0 and Nowind 1.12.0 without opting in. [Candidate measurements](linked-candidates.json) exercise local builds from the linked spacing changes. Their package versions can still match npm. Only the source and digest distinguish those bytes. Refresh after release.

Use trusted, unpacked packages. This explicit mode loads Affine's element modules in an isolated browser context with network requests intercepted. Give it a folder containing `tokens/` and `kit/` and the separate Nowind core root. For the defaults, unpack the versions above with `npm pack --ignore-scripts` into the corresponding folders. For the candidates, build from clean checkouts first. Supply the full commit IDs for those builds when refreshing the record. Omit the commit flags for exploratory runs with uncommitted changes.

```sh
node scripts/kit-fixture.mjs --linked --released --affine "$RELEASE" --nowind "$RELEASE/nowind" --playwright "$PW" --write references/published-defaults.json
node scripts/kit-fixture.mjs --linked --affine "$AFFINE/dist/packages" --nowind "$NOWIND/packages/core" --affine-commit "$(git -C "$AFFINE" rev-parse HEAD)" --nowind-commit "$(git -C "$NOWIND" rev-parse HEAD)" --playwright "$PW" --write references/linked-candidates.json
node --test scripts/kit-parity.test.mjs
```

`PW` points to a project with Playwright installed. Choose `--engine chromium` (default), `firefox` or `webkit`. Omit `--write` to check without replacing evidence. Missing Playwright or browser binaries produce SKIPPED and exit 3. A missing mapping, new difference or newly fixed exception exits 1. The known exception list starts empty. Each package digest is SHA-256 over the JSON of sorted [relative path, file SHA-256] pairs for the package manifest and every CSS and JS file read, including the kit/ or tokens/ prefix for Affine.

The 13 product cases use the shared numbers. Content adds 2px to the chosen text size and brand adds 4px, each checked at 14, 16 and 18px bases. For these comparisons Nowind fluid scaling is off. Each role resolves through a CSS length probe. Nowind's unitless lines multiply the local text size. The other eight measurements use the button and field border box, the space inside each border and the distance between the icon box and its adjacent part. Affine uses ui-button and ui-input. Nowind uses a native button and the field recipe in the full bundle with its utility-styled input. Compare unrounded values within 0.02 CSS px. Measure from the SVG box itself in both kits. In a legacy Affine end cell this includes the space inside the cell.
