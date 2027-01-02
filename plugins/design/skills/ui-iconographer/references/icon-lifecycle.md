# Preview an icon release

Keep the [registry](registry.md) as the source of truth. Map two snapshots to [compareRelease](../scripts/icon-lifecycle.mjs) before regenerating files. This function reads records in memory. It never writes assets or publishes a release.

## Try a migration

From the skill folder, pass an original pickup SVG to the example below. The exercise simulates contributors, reviews, checks and delivery. Its approval records are illustrative.

```sh
node --input-type=module - ./pickup.svg <<'JS'
import {readFileSync} from 'node:fs'
import {releaseTrial} from './scripts/icon-lifecycle.mjs'
const {blocked, clean} = releaseTrial(readFileSync(process.argv[2], 'utf8'))
console.table(blocked.diagnostics)
console.table(clean.changes)
console.log(clean.ok)
JS
```

The stable ID stays `pickup` as its public name changes to `electric-pickup`. Release 3 keeps `pickup` as an alias. The blocked trial drops the earlier `truck` alias before release 4, leaves one picker on release 2, misses an exception review and ships a changed mask from a rejected proposal. The clean trial restores the alias, closes the exception and verifies both consumers against the approved drawing. The rejected idea stays in the report.

## Supply registry snapshots

Use `migrationExample(svg)` to inspect complete `before`, `blocked` and `clean` records. Supply all collections, using empty arrays or maps when appropriate. Versions here are positive integer release numbers. Map project versions to ordered numbers consistently.

| Record | What to supply |
|---|---|
| Release | `version`, [family](icon-rules.md), separate `familyDecision`, triggered `events`, `policy`, `aliases`, `drawings` and `usages` |
| Drawing | Immutable `id`, public `name`, `introduced`, source `revision`, `source`, `licence`, `contributions`, approved `svg`, meaning, sizes, states, direction, pinned dependencies, tokens, affected APIs, mappings, files, exceptions, review and trials |
| Mapping | Optional `unicode` integer code point and `ligature` string in `mappings`. Use one snapshot per mapping namespace. |
| Retirement | Drawing `deprecation` names a replacement ID, reason and earliest removal release `remove`. Each alias records a name, replacement name, reason, APIs, introduction and removal. Keep the whole chain until migration. |
| Review | Proposal ID, decision, reviewer, reason, named proof baseline, approved revision, SHA-256 hex digest of the exact approved SVG and open checks. Include the [drawing entry](family.md#review-by-size) as `review.entry` for size verdicts. Keep declined alternatives in `trials`. Give each exception an owner and an expiry release or triggering event. |
| Usage | Stable consumer ID, icon ID, public name, renderer, adopted release and revision, verification, size in CSS px and state. Include the master, style, category and role when relevant. Record an accessible name or decorative use. Directional drawings require an RTL choice of `mirror`, `preserve` or `alternate`. |
| Delivery | For every actual file supply path, kind, content, source revision, proposal and decision. This example producer emits an exact SVG and a CSS mask value containing the URL-encoded SVG. Read delivered bytes independently. Keep the baseline digest from approval. |

## Read the report

Call `compareRelease(before, after, affected)`. Pass rows from the component dependency check as the optional third argument, with drawing `id`, `master` and `state`. For a full comparison include every consumer, including stale ones. A disappearing usage needs investigation. Keep the order of list fields stable.

The target policy maps each changed field to `compatible`, `review` or `breaking`, with a project-defined `default`. It covers name, aliases, geometry, meaning, sizes, states, direction, dependencies, tokens, files, mappings, APIs, deprecation, added or removed drawings and component impact. Geometry compares the complete source bytes conservatively. A serialization change can require inspection. Compare rules and their applied evidence in each affected consumer. A family approval cannot verify a consumer or approve a drawing.

`ok` means the checks found no blocking diagnostics. Review compatibility classifications separately, including any breaking changes. Validate source and licence evidence with their owners. Actual rendering, accessible behaviour and RTL fit still require product checks.
