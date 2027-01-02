# Icon records from sketch to release

Start with the [sketch](examples/pickup.svg). The open bed distinguishes a pickup from a van. Keep the short hood and sloping windshield. The bolt indicates electric power. Ask about any ambiguous cue before editing.

Keep one versioned [registry](registry.md) for approved drawings and their family policy. Pin the original sketch, editable art and components by revision. Store proposals, proofs and decisions together by review. Generate exports separately from approved revisions only. An existing project can map its own files to these records.

## Follow the records

The commands below run these steps together. Linked sources ship with the skill. Generated files appear in the review directory. Some inputs live in the module that reads them.

| Record | Source and result | Reader | Guide |
| --- | --- | --- | --- |
| Sketch | [pickup.svg](examples/pickup.svg) | [pickup.mjs](../scripts/pickup.mjs) | [Interpret the sketch](pickup.md) |
| Family | [transport.json](examples/transport.json) | [icon-rules.mjs](../scripts/icon-rules.mjs) | [Family decisions](family.md) |
| Constraints | [transport.json](examples/transport.json) under `iconography` | [icon-rules.mjs](../scripts/icon-rules.mjs) | [Resolve rules](icon-rules.md) |
| Taxonomy | [Concepts and neighbours](../scripts/icon-lookup.mjs) | [icon-lookup.mjs](../scripts/icon-lookup.mjs) | [Find references](icon-lookup.md) |
| Icon | [Pickup masters](../scripts/pickup-art.mjs) | [pickup-exchange.mjs](../scripts/pickup-exchange.mjs) | [Build the brief](pickup.md#authoring-exchange) |
| Geometry | [Editable parts](../scripts/pickup-art.mjs) | [icon-geometry.mjs](../scripts/icon-geometry.mjs) | [Paths](icon-geometry.md), [curve studies](icon-curves.md) |
| Components | [Wheel pins](../scripts/icon-parts.mjs), `wheel-impact.json` | [icon-parts.mjs](../scripts/icon-parts.mjs) | [Reuse parts](pickup.md#construct-and-place-parts) |
| Brief and reply | [Pickup reply](examples/pickup-reply.json), `brief.json`, `review.json` | [icon-exchange.mjs](../scripts/icon-exchange.mjs) | [Review the cab](pickup.md#authoring-exchange) |
| Composition | [Badge policy](../scripts/icon-modifiers.mjs), `placements.json` | [icon-modifiers.mjs](../scripts/icon-modifiers.mjs) | [Place modifiers](pickup.md#construct-and-place-parts) |
| Variations | [Capabilities](../scripts/icon-axes.mjs), `axis-study.json` | [icon-axes.mjs](../scripts/icon-axes.mjs) | [Check variants](icon-axes.md) |
| Measurements | [Resolved paths](../scripts/pickup-art.mjs), `measurements.json` | [icon-geometry.mjs](../scripts/icon-geometry.mjs) | [Measure ink](icon-geometry.md) |
| Proofs | [Pickup trial](../scripts/pickup.mjs), `catalogue.json` to `overlay.html` | [proof.mjs](../scripts/proof.mjs) | [Compare drawings](proof.md) |
| Drift | [Trial measurements](../scripts/pickup.mjs), `drift.json` | [icon-drift.mjs](../scripts/icon-drift.mjs) | [Investigate changes](icon-drift.md) |
| Provenance | [Rule evidence](examples/transport.json), `brief.json` slot traces | [icon-rules.mjs](../scripts/icon-rules.mjs) | [Explain a drawing](icon-rules.md#explain-a-drawing) |
| Releases | [Registry snapshots](../scripts/icon-lifecycle.mjs), `migration-study.json` | [icon-lifecycle.mjs](../scripts/icon-lifecycle.mjs) | [Review, delivery and adoption](icon-lifecycle.md) |

## Replay the sketch

Run from the skill directory with Node.js 22 or newer in one shell.

```sh
work=$(mktemp -d)
node scripts/pickup.mjs "$work/review"
node scripts/proof.mjs --overlay "$work/review/catalogue.json" before-16 after-16 > "$work/review/overlay.html"
echo "$work/review"
```

Compare both sizes on both grounds in `proof.html` at 100%. Check the overlay. Only the cab post moves. The bolt gap grows from 0.5 to 2 source units. Keep the window in `rejected/`. Read the per-size decisions in `review.json`. Both candidates still need recognition and consumer checks.

Rebuild the brief from local sources. Copy its `format` into the reply, including when upgrading an old reply. The fixed study uses `"exchange": "pickup"` in its local family and `"format": "pickup"` in the reply. For your own paths use the [authoring record](examples/field-signs.json) and [reply](examples/field-reply.json) with `"format": "paths"`, family and icon. Follow the [author command](author.md) for that route. Preserve both revisions, all applied rule IDs and the ordered open checks.

## Verify the release

Inspect the simulated move from release 2 to 3. The first attempt includes a rejected mask. The corrected snapshot keeps the pickup ID, adds the name electric-pickup and verifies both consumers.

```sh
node --input-type=module - "$work/review" <<'JS'
import {readFileSync} from 'node:fs'
import {migrationExample} from './scripts/icon-lifecycle.mjs'
const read = name => readFileSync(process.argv[2] + '/' + name, 'utf8')
const {blocked, clean} = JSON.parse(read('migration-study.json'))
console.table(blocked.diagnostics)
if (blocked.ok || !clean.ok) throw Error('Inspect the migration')
const release = migrationExample(read('after-32.svg')).clean
console.log(release.version, release.drawings[0].name)
console.table(release.drawings[0].files.map(({path, decision}) => ({path, decision})))
JS
```

Expect version 3 with simulated approval for `pickup.svg` and `pickup.mask`. Nothing is published. For real delivery, record the reviewer, approved SVG digest, source, licence and contributors. Compare actual files and consumers against that baseline with [compareRelease](icon-lifecycle.md#read-the-report). Complete the [production checks](registry.md#production-checks) before shipping.
