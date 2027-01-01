# Find neighbours for a drawing brief

Use the [local catalogue](../scripts/icon-lookup.mjs) as an index beside a family registry. Its four base drawings are approved references in this exercise. The electric variant still needs review. Resolve the family revision and slot first. Here the charging sign borrows its silhouette from a resting pickup, so explicitly request the resting base vehicles.

## Keep the three questions separate

From the skill directory, inspect the 16 px subset. Repeat with 32 for the larger slot.

```sh
node --input-type=module -e "import {referencesFor} from './scripts/icon-lookup.mjs'; console.log(referencesFor('r1', 16))"
node --test tests/icon-lookup.test.mjs
```

| Question | Evidence | Use in the brief |
| --- | --- | --- |
| What does “ute” mean in Australian English? | The en-AU synonym links to concept `open-truck` and drawing `pickup`. | Preserve the open bed behind the cab. |
| Who uses wheel revision 1? | `bicycle`, `bus`, `pickup` and `van` share the ring construction. | Compare the bicycle’s larger radius and the bus’s running gear. Keep the pickup’s own wheel placement. |
| What might someone mistake for a pickup? | The pickup concept names `closed-van` as a possible confusion. Its drawing is `van`. | Reject a contour that closes the space above the bed like the van’s cargo roof. |

Copy the relevant IDs, reasons and permitted source paths into the [drawing brief](brief.template.md). Recognition remains unverified until people see the drawing without the name and answer. A confusion link proposes a comparison only.

## Index a family

For each concept keep a stable ID, name, locale-keyed synonyms, retired terms, category, use case, related concept IDs, identity cue and explicit confusion links. Relatedness alone says nothing about recognition. A drawing links its own stable ID to one concept and carries family, revision, style, approved use sizes, state, approval, component pins and source provenance. Retain API aliases in the consumer registry and accessible control names on the owning controls. Neither becomes a search synonym.

Call `lookup(catalogue, context, query)` with the resolved family, revision, style, size and state. A drawing must match all five and be approved before ranking. Pass a trusted local registry. Paths appear only when the drawing permits disclosure with `sharePath` and the context requests it with `sharePaths`. For a restricted brief omit the latter and use shareable source IDs. The fixture helper opts in for bundled sources.

- `term` matches a whole name, then a synonym in the exact `locale`, category or use case, in that order. Normalise Unicode, trim and lowercase. “Cargo vehicle” leaves both pickup and van in play. Ask whether the cargo area is open. Retired “utility truck” returns nothing.
- `part` matches a component ID and revision together. `confusableWith` takes the intended concept ID and follows only its explicit outgoing confusion links.
- Break ties by drawing ID. An unsupported slot, unknown term or missing approved neighbour leaves that group empty. Record the missing evidence in the brief. Never silently substitute another style, state or revision.
