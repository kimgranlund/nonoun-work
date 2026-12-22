# Identity and meaning

## Separate naming, grouping and inference

| Need | Representation | Example |
|---|---|---|
| Stable identity | Opaque or namespaced ID with a documented lifecycle | `audio.delay.time` stays fixed when a display name changes |
| Lexical meaning | Surface form, language, sense, scope, concept ID | “Time” can mean delay interval, transport position or wall clock |
| Classification | Parent membership and orthogonal facets | An effect belongs to delay. Time has a unit, range and automation capability |
| Relation | Subject, typed predicate and object | A delay module exposes a time parameter |
| Evidence | Source revision, locator, assertion and observation scope | The installed module descriptor defines the legal range |

Use exact IDs for references. Scope IDs by namespace and version when combining collections. Avoid using a filename, translation, vector similarity or array position as identity. Track splits, merges and retirement without silently reusing an ID.

## Resolve a phrase

1. Preserve the original text. Match a known explicit ID first. Keep exact casing for opaque IDs. For natural language document normalization, locale, segmentation, inflection, abbreviations and punctuation. Preserve meaningful signs and units such as “−6 dB”, “C♯” and “ms”.
2. Retrieve **all** candidate senses. Apply only justified filters such as active host, selected object, language, expected kind, role and visibility. Log the evidence responsible for an elimination. A ranking score can order the remaining choices.
3. One supported sense can proceed to validation. For multiple plausible choices ask the smallest distinguishing question, for example “Do you want a local proof or a public release?” For none return unknown with a supported route. An obsolete name may suggest a replacement after checking scope and compatibility.
4. Keep the requested object, operation, constraints, modifiers and exclusions distinct. “Export a compact preview without publishing” names an output, a presentation preference and an exclusion. The exclusion rules out publication even if export is its most common alias.

## Define relation contracts

Declare subject and object kinds, direction, minimum and maximum links per scope, whether cycles are permitted, inverse name if useful, and exactly which inferences consumers may make. Mark authored facts separately from derived assertions. Generate inverse indexes when useful.

- A category tree needs one parent except roots. A polyhierarchy can admit several parents. Both need cycle checks if ancestor traversal assumes termination.
- A related-to link can be cyclic. A depends-on link does not imply ownership, permission or automatic execution. Specifying a reverse lookup does not make the underlying predicate symmetric.
- For a mapping distinguish exact, close, broader, narrower, related, incompatible and unknown. Specify direction, effective version, unit conversion and rounding. Never chain approximate matches into equivalence.
- Specify closed-world validation boundaries. An omitted grant cannot authorize an action. An absent graph statement may simply be unknown. Treat explicit denial and missing evidence separately.

Use [SKOS](https://www.w3.org/TR/skos-reference/) for controlled concepts, labels and mapping semantics. Use [JSON-LD](https://www.w3.org/TR/json-ld11/) for linked identifiers when interoperating across graphs. [OWL](https://www.w3.org/TR/owl2-primer/) describes logical entailment and [SHACL](https://www.w3.org/TR/shacl/) validates graph shapes. A small typed edge list plus application checks is often sufficient. Choose the representation whose semantics the consumer can actually enforce.

## Test

Include an alias collision, a scoped homonym, a retired term, a name translated into two locales, a misleading near-neighbour, a cycle where forbidden and a legal cycle. Verify both the resolved ID and rejected alternatives. With changing definitions, rerun cases against old and new consumers.
