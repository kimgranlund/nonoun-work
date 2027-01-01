# Read-only resource catalogues

Use this route for an existing producer with its own typed records, such as a component library, knowledge base or dataset catalogue. A producer can publish a single JSON projection for `agent-contracts`. The maintained source stays in the producer. Keep callable tools on the separate [action and host route](example.md).

## Resource catalogue v1

See [the schema](../assets/contracts.schema.json), definition `catalog`. The top-level object has `format: 1` and `profile: "resource-catalog"`.

| Field | Producer responsibility |
|---|---|
| `model` | Supply a format-1 revision, categories with optional parents and typed predicates. Both ends of each predicate are resources. Preserve the source revision as opaque text, including numeric-leading commit IDs. |
| `lexicon` | Project one format-1 English term per stable ID, with label, aliases and retired names. Reserve the `id:` prefix for exact IDs. |
| `records` | Supply format-1 manifests of kind `resource`. Each must have a `reference`. Omit operations, executable code and authority claims. |
| `evidence` | List any additional JSON files needed to pin the publication, each with `file` and `sha256`. Use an empty array if none apply. |

A reference contains a unique sibling JSON filename, lowercase SHA-256 digest of the exact file bytes and a producer-defined `stage`. Optional `design`, `surface` and `delivery` preserve approval, host and delivery evidence. Put further details in the referenced record. Use plain JSON filenames without directory segments, no symlinks and at most 1 MiB per file. An ID must match the schema and cannot be `registry`. Keep the release atomic.

`active` means a record is available for lookup. A proposed item, simulation and released product can each have an active description. Preserve those distinctions in the reference. A deprecated record stops resolution with its own state. A producer that declares the stage `deprecated` must also mark the record deprecated. Read-only records can point to deprecated resources and links report the target status. Existing action directories still reject active dependencies on deprecated targets.

## Compile and consume

From a trusted working copy of this skill with dependencies installed as in [the walkthrough](example.md), point `catalog` at the producer's JSON projection. Set `bundle` to a new directory outside the release and `term` to a label from its lexicon.

```sh
node scripts/cli.mjs build "$catalog" "$bundle"
node scripts/cli.mjs check "$catalog" "$bundle"
node scripts/cli.mjs resolve "$bundle" "$term"
```

Build and check validate the schema, graph and exact referenced bytes. The generated registry includes taxonomy entries. Resolution returns a root-to-leaf `classification`, the selected record and its reference. Locate the detailed file beside the **input catalogue**, even when the bundle is elsewhere. Recheck its digest before using mutable content. The reader uses a trusted index and selected record at lookup time. Regenerate after editing the source product. Run check against a trusted snapshot to catch stale inputs. A digest does not establish permission, authenticity or semantic agreement with the producer.

Planning a resolved resource always stops at `non-action` before reading host facts or arguments. An unknown or ambiguous term stops even earlier. For actual invocation obtain a separately declared action, check live authority, validate arguments and observe the outcome.

## Design-system producer

When the task involves interface components, use `design:ui-design-system` for the component inventory, taxonomy, templates, design tokens and product evidence. Its guide generator provides the projection named by `manifest.json` → `contracts`. Pass that file to the commands above. Follow `composes` and `used-by` for design relationships. Use the sheet for geometry, tokens, states and gaps. A control labelled “Publish” only describes a UI affordance.

The producer can run independently. To exercise the pair, run its `scripts/exercise-contracts.mjs` with the path of this trusted skill directory as the argument. Keep cross-plugin installation paths out of the catalogue.
