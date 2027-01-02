# Edit one part of a family drawing

Run these commands from the skill directory with Node. The [field signs](examples/field-signs.json) example widens the crescent at 18 px and keeps the 24 px master intact.

```sh
output=$(mktemp -d)
node scripts/author.mjs references/examples/field-signs.json 'overnight camping' "$output/start"
```

Read `start/brief.json`. An intent must match the family's wording exactly. If you get a question, ask it and resolve the intent before drawing. Compare the cues and likely misreading with the supplied references. Only approved references at the current family revision appear.

## Try the proposed change

```sh
node scripts/author.mjs references/examples/field-signs.json 'overnight camping' "$output/review" references/examples/field-reply.json
node scripts/proof.mjs "$output/review/catalogue.json" > "$output/proof.html"
```

Use a new directory each time. The command rebuilds the brief from the local family. The [reply](examples/field-reply.json) names the family, icon, both revisions and one allowed operation, part and value. Cite every applied rule ID once, give the reason and keep the pending list in order. The reply cannot supply SVG or select an arbitrary path.

Open the proof at actual size. Compare the entrance and poles with the original and check whether the crescent reads as night. Inspect the standalone SVGs in the consuming UI. See `review.json` for each decision and `measurements.json` for [geometry](icon-geometry.md) at 1x and 2x. In one Chromium trial the 18 px candidate's estimated ink area exceeded browser coverage by about 6% at 1x. Treat measurements as estimates. Check clearance, recognition and consumer fit yourself before selecting a drawing.

## Prepare another family

Start with [drawing rules](icon-rules.md) and an `authoring` record at version 1. Supply one icon and intent, a clarification question, visible cues, a failure to watch for, and the style, role and state used for rule selection. Include recognition and consumer checks in `pending`.

- Give each slot a distinct size and master name. Map each visible part to a path starting with M or m. Use an origin of [0, 0], a square box and a shared stroke, cap and join per slot. A supplied grid must fit within 128 steps on the longest side.
- List parts to keep in `locked` across every slot. Each allowed `replace` edit maps a named value to replacement paths keyed by master. Omitted masters stay unchanged.
- Choose comparison drawings for this intent. Give each reference an ID, revision, status, reason and list of paths.
- Change the family revision when rules or references change. Change the authoring revision when the drawing or allowed choices change. Keep these sources local and trusted.
