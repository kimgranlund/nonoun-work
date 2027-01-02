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

Open the proof at actual size. Compare the entrance and poles with the original and check whether the crescent reads as night. Inspect the standalone SVGs in the consuming UI. See `review.json` for each decision and `measurements.json` for [geometry](icon-geometry.md) at 1x and 2x. Treat measurements as estimates. Check clearance, recognition and consumer fit yourself before selecting a drawing.

## Check the smallest opening

Read `before.minGap` and `after.minGap` in each review row. For the 18 px proposal the narrowest opening is between the pole tip and the crescent. Moving the first curve handle from (11, 2) to (12, 2) increases that gap from about 0.81 to 1.25 source units. The required minimum stays at 1.

For each slot, list the openings to measure in `probes`. For example, the small master includes this horizontal probe.

```json
{"id":"pole-tip","parts":["poles","crescent"],"from":[12,4.8],"to":[15,4.8]}
```

Give each probe a unique ID. Place its endpoints on the two named parts in order, on one row or column in source coordinates. Check both drawings. Omit intentional joins. The minimum covers only the declared openings. Inspect the surrounding ink at actual size too.

The applied `minGap` rule uses the vector measurement in source units with its tolerance. Raster gaps vary with device density. A merged opening measures zero. If any measured gap breaks the rule, the review reports the smallest valid measurement as `broken` and explains any missed probes. Otherwise missing probes, a missed part or multiple spaces on a probe give `unmeasured` with a reason. A changed drawing must keep a required minimum before you can accept it. A `kept` gap still leaves recognition and consumer checks open.

## Prepare another family

Start with [drawing rules](icon-rules.md) and an `authoring` record at version 1. Supply one icon and intent, a clarification question, visible cues, a failure to watch for, and the style, role and state used for rule selection. Include recognition and consumer checks in `pending`.

- Give each slot a distinct size and master name. Map each visible part to a path starting with M or m. Use an origin of [0, 0], a square box and a shared stroke, cap and join per slot. A supplied grid must fit within 128 steps on the longest side.
- List parts to keep in `locked` across every slot. Each allowed `replace` edit maps a named value to replacement paths keyed by master. Omitted masters stay unchanged.
- Choose comparison drawings for this intent. Give each reference an ID, revision, status, reason and list of paths.
- Change the family revision when rules or references change. Change the authoring revision when the drawing or allowed choices change. Keep these sources local and trusted.
