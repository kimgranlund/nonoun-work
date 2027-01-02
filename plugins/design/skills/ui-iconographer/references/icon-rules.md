# Resolve drawing rules

Start with the [family record](family.md). Add `iconography` only for decisions you can state precisely. The [transport study](examples/transport.json) is provisional. Its approvals apply within the exercise. The pickup has a 2-unit round stroke and a 3-unit wheel radius on a 32-unit square. Another family can use a different grid or omit every rule.

## Map an existing record

Keep schema 1, its revision, prose, unknown extensions, native masters and decisions. Without the extension, the resolver returns no typed values. Continue to follow the original family guidance. A project with its own format can construct this view in memory. To expose just the box of the [teaching family](noise-icons/family.example.json), use the following mapping after confirming it with the owner.

```js
const mapped = {...family, iconography: {
  version: 1, source: 'family.example.json', author: family.source.owner,
  tokens: {native: {unit: 'source', value: family.defaults.box}},
  rules: {
    box: {
      field: 'box', ref: 'native', scope: {}, status: 'approved',
      enforcement: 'required', evidence: 'defaults.box', reason: 'Preserve the teaching grid.'
    }
  }
}}
```

This keeps the 256-unit box. Map exceptions for other masters separately. Leave unknown measurements unset. Continue feeding the original drawing catalogue to [proof](proof.md).

## Specify a constraint

The [JSON Schema](icon-constraints.schema.json) checks structure. Its `$defs.field` lists fields and types. The [resolver](../scripts/icon-rules.mjs) follows named token references such as `{"ref":"native"}` and checks each final value against the destination field. Use `validate(family)` for path diagnostics including cycles, dangling names, wrong units, malformed ranges and invalid parents.

| Fields | Token values |
|---|---|
| `box`, `origin`, `liveArea` | Width and height, x and y, or x, y, width and height in native `source` units |
| `grid`, `subgrid`, `keylinesX`, `keylinesY` | Positive steps or lists of axis positions in `source` units |
| `stroke`, `strokeScale`, `terminalExtension` | Width, list of available widths or projection past the endpoint in `source` units |
| `cornerRadius`, `circleRadius`, `wheelRadius`, `minGap`, `minAperture`, `overshoot` | Nonnegative distances in `source` units, with signed offsets allowed for overshoot |
| `angles` | List of permitted straight runs from horizontal in `deg` |
| `cap`, `join`, `symmetry`, `continuity` | One `keyword` from the field's vocabulary |
| `exportPrecision` | Nonnegative integer in `decimals` |

Give each rule a target token, scope, status, reason, evidence and enforcement. A rule can override the file and author recorded on the extension. Use `required` for a hard condition, `advisory` for guidance or `review` for human judgement. To describe allowed variation, supply an inclusive `range` pair or a list of distinct `choices`. Each target component must qualify. Optional nonnegative numeric `tolerance` gives absolute measurement error in the token's unit. For example, `"range":[2,3], "tolerance":0.05` accepts nominal radii from 2 through 3 and records uncertainty separately.

Validation checks declarations. A drawing check must still measure the relevant parts, account for painted caps and compare in the same units. Review recognition, optical fit and curve intent at actual size. Apply continuity only where intended. Preserve deliberate corners.

## Explain a drawing

Run from the skill folder with Node 22 or newer.

```sh
node --input-type=module <<'JS'
import {readFileSync} from 'node:fs'
import {validate, resolve, compare} from './scripts/icon-rules.mjs'
const family = JSON.parse(readFileSync('references/examples/transport.json'))
const slots = [16,32].map(size => ({icon:'pickup', state:'charging', size}))
console.log(validate(family))
const result = resolve(family, slots[0])
console.table(result.trace.filter(row => row.field === 'minAperture'))
const next = structuredClone(family)
next.revision = 'r2'
next.iconography.tokens.aperture.value = 1.25
console.dir(compare(family, next, slots), {depth:null})
JS
```

Every scope key must match. Supply style, category, role, icon, size in CSS px, master and state as needed. The optional `categories` map supplies the category by icon. Highest matching level wins in this order from low to high.

1. Family defaults in an empty scope
2. Style
3. Category
4. Role
5. Icon
6. Size or optical master at equal rank
7. State
8. Documented exception for an icon

Only `approved` rules compete. The trace retains `proposed`, `observation`, `keep` and `rejected` candidates as ignored. It shows the source, revision, rule and token paths, evidence, reason and outcome. Cite the applied rule IDs in a reply. Equal winners may agree. A disagreement leaves the field unresolved and returns the paths and reference row. Resolve diagnostics before drawing. Keep [per-size review decisions](family.md#review-by-size) separate.

At 16 px, `smallWheelOpening` raises the road minimum from 1 to 1.5 source units. Its parent `wheelOpening` loses by precedence. The comparison reports only the 32 px drawing when the parent changes to 1.25. Pass every relevant drawing, state and size to `compare`. It reports changes to effective constraints and flags requests it cannot compare. Evidence edits alone do not change a value.

Give each exception an approved parent for the same field, owner, review trigger and proof. A missing parent yields `parent`. An incompatible scope, field or approval yields `stale`. Revisit changed evidence and review triggers manually. `recurring(family)` proposes review when multiple icons have approved exceptions to one parent. It never changes policy.

## Set pickup placement rules

For the [pickup study](pickup.md#place-a-modifier), copy the exported `policy` in [icon-modifiers.mjs](../scripts/icon-modifiers.mjs). The fixture supports one slot (`limit: 1`), a fixed base (`displacement: 0`), a 45 degree slash (`slashAngle: 45`) and `paint: ['base', 'modifier']`. A different setting fails with the rule name.

To add a family badge, supply both a numeric priority and a drawing under the same ID. Use a letter first, then letters, digits, underscores or hyphens. Draw the centreline within four units of (0, 0) to allow for the two-unit round stroke. Use path data in the [vector reader's vocabulary](icon-geometry.md). For example, a family can define a minus sign in memory.

```js
const rules = {
  ...policy,
  priority: {...policy.priority, minus: 2},
  marks: {...policy.marks, minus: 'M-3 0H3'}
}
```

Use `anchors.start` and `anchors.end` for the two centres and `protected` for disks given as [x, y, outer radius]. Keep the wheel disks. The windshield check uses the cab of the selected master. Set `diameter` in native units for the larger badge. The smaller one loses one unit. The mask adds `gap` outside the nominal badge or slash stroke. Put forbidden pairs in `prohibited`.
