# Palette presets (`scripts/preset.mjs`)

A fixed brand set that isn't an evenly spaced hue spectrum runs through `preset.mjs`, as a palette preset: one source palette per seed color, each seed kept exact, merged into one output in the generator's shape (`palettes.css` with `--color-<id>-base-050…950` and the Primes, `palettes.json`, `sources.json`, `preview.html`).

```sh
node /absolute/path/to/ui-colors/scripts/preset.mjs --list
node /absolute/path/to/ui-colors/scripts/preset.mjs --preset field-operator [--request extra.json] --out NEW_OUTPUT_DIRECTORY
```

`field-operator` is eight colors after Teenage Engineering's field and operator palettes (field blue, orange, brown, grey; op red, blue, green, yellow); its defaults are full Base and Prime chroma with hue balance off, so the ramps keep the brand colors' punch. `extra.json` may override the generator keys that apply per palette (output, target, base, prime, toneMin, toneMax, step, falloff, hueBalance, primeBrightnessSteps, primeSpacing). Palette presets live in `scripts/presets.json`; add one by adding an entry. A palette preset is not the system's request preset (`preset: "minimal"`). The twelve-hue spectrum stays `generate.cjs`'s own `preset: "project"`. A source ramp peaks its chroma at mid-tone, so a light brand color (a yellow) appears exactly as its seed but not as a ramp stop; for a usable ramp that contains it exactly, anchor it in the color system instead.
